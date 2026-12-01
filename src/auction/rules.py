from datetime import datetime
import pandas as pd

ACCEPTED = "accepted"
DELETED = "deleted"
LATE = "after deadline"
LOW_STEP = "less than minimal step"
NO_TIME = "unknown time"


def apply_rules(df: pd.DataFrame, min_step: float, deadline: datetime | None) -> pd.DataFrame:
    """
    Returns all bids, including a 'Status' column, in chronological order for each lot.
    A bid is accepted if it exceeds the previously accepted bid by at least `min_step`.
    The first bid for a lot can be of any value. Statuses are recalculated from scratch each time;
    therefore, if a bid is deleted, subsequent bids are re-evaluated without it.
    """
    bids = df[df["Is Bid"].eq(True) & df["Bid Amount"].notna()].copy()
    bids["_time"] = pd.to_datetime(bids["Timestamp"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    bids = bids.sort_values(["Lot URL", "_time", "comment_id"])
    limit = deadline.replace(tzinfo=None) if deadline else None

    highest: dict[str, float] = {}
    statuses = []
    for _, bid in bids.iterrows():
        lot, amount = bid["Lot URL"], bid["Bid Amount"]
        if bid["Deleted"] == True:  # noqa: E712:  
            status = DELETED
        elif pd.isna(bid["_time"]):
            status = NO_TIME
        elif limit and bid["_time"] > limit:
            status = LATE
        elif lot in highest and round(amount - highest[lot], 2) < min_step:
            status = LOW_STEP
        else:
            status = ACCEPTED
            highest[lot] = amount
        statuses.append(status)

    return bids.assign(Status=statuses).drop(columns="_time").reset_index(drop=True)
