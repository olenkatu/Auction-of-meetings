import logging
import os
import sys
from datetime import datetime

import pandas as pd
from dotenv import load_dotenv

from auction import sheets


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    load_dotenv(".env")
    key = os.getenv("GOOGLE_SHEET_KEY", "")
    if not key:
        logging.error("GOOGLE_SHEET_KEY")
        return 1

    sample = pd.DataFrame(
        {
            "Перевірка": ["кирилиця", "формула як текст", "довгий id", "час запуску"],
            "Значення": [
                "Привіт 👋",
                "=1+1",
                "17912345678901234",
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ],
        }
    )
    credentials = os.getenv("GOOGLE_CREDENTIALS_FILE", "service_account.json")
    return 0 if sheets.upload(key, credentials, {"TEST": sample}) else 1


if __name__ == "__main__":
    sys.exit(main())
