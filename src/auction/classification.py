import logging

import pandas as pd

from .parsing import classify_comment

log = logging.getLogger(__name__)

CACHED_SOURCES = {"gemini", "manual"}
RESULT_COLUMNS = ["Is Bid", "Bid Amount", "Source"]


def merge_with_master(
    master: pd.DataFrame | None, today: pd.DataFrame, scraped_urls: set[str]
) -> pd.DataFrame:
    """
    Deduplication by comment_id, chooses newer text.
    A comment that is missing from a fully collected post is marked as "Deleted."
    If a post is not collected (due to an error or blocking), the status remains unchanged.
    A previously obtained classification is retained if the text has not changed.
    """
    today = today.assign(**{column: None for column in RESULT_COLUMNS}, Deleted=False)
    if master is None or master.empty:
        return today.drop_duplicates("comment_id", keep="last").reset_index(drop=True)

    master = master.reindex(columns=today.columns).drop_duplicates("comment_id", keep="last")
    old = master.set_index("comment_id")
    today = today.drop_duplicates("comment_id", keep="last").set_index("comment_id")

    common = today.index.intersection(old.index)
    unchanged = common[(today.loc[common, "Bid Text"] == old.loc[common, "Bid Text"]).to_numpy()]
    for column in RESULT_COLUMNS:
        today[column] = today[column].astype(object)
        today.loc[unchanged, column] = old.loc[unchanged, column].astype(object)

    kept = old.loc[old.index.difference(today.index, sort=False)].copy()
    was_deleted = kept["Deleted"].eq(True)
    newly_deleted = kept["Lot URL"].isin(scraped_urls) & ~was_deleted
    kept["Deleted"] = was_deleted | newly_deleted
    if newly_deleted.any():
        log.warning("New deleted comments: %s", newly_deleted.sum())
    return pd.concat([kept.astype(object), today.astype(object)]).reset_index()


def classify(df: pd.DataFrame, llm) -> pd.DataFrame:
    """Fills in Is Bid / Bid Amount / Source."""
    df = df.reset_index(drop=True).copy()
    for column in RESULT_COLUMNS:
        df[column] = df[column].astype(object)

    review = []
    for i, row in df.iterrows():
        if row["Source"] in CACHED_SOURCES and pd.notna(row["Is Bid"]):
            continue
        label, amount = classify_comment(row["Bid Text"])
        if label == "review":
            df.loc[i, RESULT_COLUMNS] = [None, None, None]
            review.append(i)
        else:
            df.loc[i, RESULT_COLUMNS] = [label == "bid", amount, "regex"]

    log.info("For Gemini to check: %s", len(review))
    if review:
        texts = [t if isinstance(t, str) else "" for t in df.loc[review, "Bid Text"]]
        for i, (is_bid, amount) in zip(review, llm.classify(texts), strict=True):
            source = None if is_bid is None else "gemini"
            df.loc[i, RESULT_COLUMNS] = [is_bid, amount, source]

    df["Bid Amount"] = pd.to_numeric(df["Bid Amount"], errors="coerce")
    return df
