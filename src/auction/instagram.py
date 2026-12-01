import logging
import time
from datetime import datetime

import pandas as pd
import requests

from .config import KYIV_TZ, Settings

log = logging.getLogger(__name__)

MAX_RETRIES = 5
REQUEST_TIMEOUT = 30
COMMENT_FIELDS = "id,text,timestamp,username"
COLUMNS = ["Lot URL", "Post Date", "comment_id", "Username", "Bid Text", "Timestamp"]
RETRYABLE_CODES = {1, 2, 4, 17, 32, 613}


class InstagramError(Exception):
    pass


def parse_timestamp(value: str | None) -> datetime | None:
    """'2026-10-01T10:00:00+0000' -> datetime in Kyiv."""
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z").astimezone(KYIV_TZ)
    except ValueError:
        return None


def format_kyiv(value: str | None) -> str | None:
    parsed = parse_timestamp(value)
    return parsed.strftime("%Y-%m-%d %H:%M:%S") if parsed else value


class InstagramClient:
    def __init__(self, access_token: str, api_version: str):
        self.base_url = f"https://graph.facebook.com/{api_version}"
        self.session = requests.Session()
        self.session.headers["Authorization"] = f"Bearer {access_token}"

    def get(self, url: str, params: dict | None = None) -> dict:
        reason = ""
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                body = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT).json()
            except (requests.RequestException, ValueError) as error:
                reason = type(error).__name__
            else:
                if "error" not in body:
                    return body
                reason = body["error"].get("message", "невідома помилка")
                if body["error"].get("code") not in RETRYABLE_CODES:
                    break
            if attempt < MAX_RETRIES:
                log.warning("Помилка запиту (%s/%s): %s", attempt, MAX_RETRIES, reason)
                time.sleep(min(2**attempt, 60))
        raise InstagramError(f"Instagram API: {reason}")

    def paginate(self, url: str, params: dict | None = None):
        while url:
            body = self.get(url, params)
            yield from body.get("data", [])
            url = body.get("paging", {}).get("next")
            params = None

    def media(self, account_id: str):
        params = {"fields": "id,permalink,timestamp", "limit": 100}
        return self.paginate(f"{self.base_url}/{account_id}/media", params)

    def comments_with_replies(self, media_id: str):
        params = {"fields": COMMENT_FIELDS, "limit": 100}
        for comment in self.paginate(f"{self.base_url}/{media_id}/comments", params):
            yield comment
            yield from self.paginate(f"{self.base_url}/{comment['id']}/replies", params)


def scrape(client: InstagramClient, settings: Settings) -> tuple[pd.DataFrame, set[str]]:
    """
    Comments and replies under posts published since `lot_start_date`.

    Returns comments and the URLs of posts that were fully collected.

    If a specific post fails to be collected, the process continues; 
    existing data remains in the master dataset.
    If the list of posts cannot be retrieved, an `InstagramError` is raised.
    """
    rows = []
    failed = []
    scraped_urls = set()
    for post in client.media(settings.ig_account_id):
        posted = parse_timestamp(post.get("timestamp"))
        if posted is None or posted < settings.lot_start_date:
            continue

        url = post.get("permalink")
        try:
            comments = list(client.comments_with_replies(post["id"]))
        except InstagramError as error:
            log.error("Couldn't scrape %s: %s", url, error)
            failed.append(url)
            continue

        log.info("%s: %s comments and answers", url, len(comments))
        scraped_urls.add(url)
        rows.extend(
            {
                "Lot URL": url,
                "Post Date": format_kyiv(post.get("timestamp")),
                "comment_id": str(comment["id"]),
                "Username": comment.get("username"),
                "Bid Text": comment.get("text", ""),
                "Timestamp": format_kyiv(comment.get("timestamp")),
            }
            for comment in comments
            if comment.get("username") != settings.ignored_username
        )
        time.sleep(0.5)

    if failed:
        log.warning("data incomplete, not scraped posts: %s", len(failed))
    return pd.DataFrame(rows, columns=COLUMNS), scraped_urls
