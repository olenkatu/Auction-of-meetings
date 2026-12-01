import logging
from datetime import datetime

import pandas as pd

from . import sheets, storage
from .classification import classify, merge_with_master
from .config import KYIV_TZ, Settings
from .gemini import GeminiClassifier
from .instagram import InstagramClient, scrape
from .rules import apply_rules
from .stats import compute_stats

log = logging.getLogger(__name__)


def run(settings: Settings) -> dict:
    today = datetime.now(KYIV_TZ).strftime("%Y-%m-%d")
    log.info("Run %s, lots since %s", today, settings.lot_start_date.date())
    deadline = (
        settings.deadline.strftime("%Y-%m-%d %H:%M") if settings.deadline else "not specified"
    )
    log.info("Deadline: %s, min step: %g hrn", deadline, settings.min_step)

    llm = GeminiClassifier(
        settings.gemini_api_key, settings.gemini_model, settings.gemini_batch_size
    )
    client = InstagramClient(settings.ig_access_token, settings.api_version)

    scraped, scraped_urls = scrape(client, settings)
    storage.save_excel(
        settings.data_dir / "daily_snapshots" / f"snapshot_{today}.xlsx", {"Comments": scraped}
    )

    master = storage.read_master(settings.master_file)
    classified = classify(merge_with_master(master, scraped, scraped_urls), llm)
    storage.save_excel(settings.master_file, {"Comments": classified})

    bids = apply_rules(classified, settings.min_step, settings.deadline)
    winners, summary = compute_stats(classified, bids)
    stats_path = storage.save_excel(
        settings.data_dir / "daily_stats" / f"stats_{today}.xlsx",
        {
            "Lot Winners": winners,
            "Summary": pd.DataFrame([summary]),
            "Bids": bids,
            "Needs Review": classified[
                classified["Is Bid"].isna() & ~classified["Deleted"].eq(True)
            ],
        },
    )

    if settings.google_sheet_key:
        sheets.upload(
            settings.google_sheet_key,
            settings.google_credentials_file,
            {
                "All Comments": classified,
                "Lot Winners": winners,
                "Bids": bids,
                "Summary": pd.DataFrame([summary]),
            },
        )

    log.info("Lots with bids: %s", summary["total_lots"])
    log.info("Total sum of winning bets: %.2f грн", summary["sum_of_winners"])
    log.info("Median of winning bids: %.2f грн", summary["median_of_winners"])
    log.info("Unclassified comments: %s", summary["unclassified_comments"])
    log.info("Statistics: %s", stats_path)
    return summary
