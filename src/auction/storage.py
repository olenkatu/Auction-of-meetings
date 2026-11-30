import logging
import os
import time
from pathlib import Path

import pandas as pd
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

log = logging.getLogger(__name__)

TEXT_COLUMNS = ["Lot URL", "Post Date", "comment_id", "Username", "Bid Text", "Timestamp"]


def _to_bool(value):
    return {"true": True, "false": False, "1": True, "0": False, "1.0": True, "0.0": False}.get(
        str(value).strip().lower()
    )


def read_master(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    df = pd.read_excel(
        path,
        dtype={column: str for column in TEXT_COLUMNS},
        keep_default_na=False,
        na_values={"Is Bid": [""], "Bid Amount": [""], "Source": [""], "Deleted": [""]},
    )
    for column in ("Is Bid", "Deleted"):
        if column in df.columns:
            df[column] = df[column].astype(object).map(_to_bool).astype(object)
    return df


def _sanitize(value):
    return ILLEGAL_CHARACTERS_RE.sub("", value) if isinstance(value, str) else value


def _write(path: Path, sheets: dict[str, pd.DataFrame]) -> None:
    temporary = path.with_name(f".{path.stem}.tmp.xlsx")
    with pd.ExcelWriter(temporary, engine="openpyxl") as writer:
        for name, df in sheets.items():
            df.map(_sanitize).to_excel(writer, sheet_name=name, index=False)
            for row in writer.sheets[name].iter_rows():
                for cell in row:
                    if cell.data_type == "f":
                        cell.data_type = "s"
    os.replace(temporary, path) 


def save_excel(path: Path, sheets: dict[str, pd.DataFrame], retries: int = 5) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(1, retries + 1):
        try:
            _write(path, sheets)
            return path
        except PermissionError:
            log.warning("Close file '%s' (attempt %s/%s)", path, attempt, retries)
            if attempt < retries:
                time.sleep(15)
    fallback = path.with_name(f"{path.stem}_UNSAVED_RETRY.xlsx")
    _write(fallback, sheets)
    log.error("Saved as '%s'. Rename before next run", fallback)
    return fallback
