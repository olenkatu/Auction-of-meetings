import pandas as pd

from .rules import ACCEPTED

WINNER_COLUMNS = {
    "Lot URL": "Lot URL",
    "Username": "Winner Username",
    "Bid Amount": "Winning Bid",
    "Bid Text": "Winning Bid Text",
    "Timestamp": "Timestamp (Kyiv)",
}


def compute_stats(df: pd.DataFrame, bids: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    accepted = bids[bids["Status"] == ACCEPTED]
    winners = (
        accepted.sort_values("Bid Amount", ascending=False)
        .drop_duplicates("Lot URL")
        .rename(columns=WINNER_COLUMNS)[list(WINNER_COLUMNS.values())]
        .reset_index(drop=True)
    )
    empty = winners.empty
    summary = {
        "total_lots": len(winners),
        "sum_of_winners": 0.0 if empty else float(winners["Winning Bid"].sum()),
        "median_of_winners": 0.0 if empty else float(winners["Winning Bid"].median()),
        "unclassified_comments": int((df["Is Bid"].isna() & ~df["Deleted"].eq(True)).sum()),
    }
    return winners, summary
