import logging

import pandas as pd

log = logging.getLogger(__name__)


def upload(sheet_key: str, credentials_file: str, tables: dict[str, pd.DataFrame]) -> bool:
    try:
        import gspread
    except ImportError:
        log.error("For Google Sheets install: pip install -e '.[sheets]'")
        return False

    try:
        spreadsheet = gspread.service_account(filename=credentials_file).open_by_key(sheet_key)
        for name, df in tables.items():
            try:
                worksheet = spreadsheet.worksheet(name)
                worksheet.clear()
            except gspread.WorksheetNotFound:
                worksheet = spreadsheet.add_worksheet(
                    title=name, rows=len(df) + 10, cols=len(df.columns) + 2
                )
            clean = df.astype(object).where(df.notna(), "").astype(str)
            worksheet.resize(rows=len(df) + 10, cols=len(df.columns) + 2)
            worksheet.update(
                values=[clean.columns.tolist(), *clean.values.tolist()],
                value_input_option="RAW",
            )
    except Exception as error:
        log.error("Couldn't update Google Sheets: %r", error)
        return False
    log.info("Google Sheets updated")
    return True
