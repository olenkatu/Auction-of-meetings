import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

KYIV_TZ = ZoneInfo("Europe/Kyiv")


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    ig_account_id: str
    ig_access_token: str
    gemini_api_key: str
    gemini_model: str
    gemini_batch_size: int
    api_version: str
    lot_start_date: datetime
    ignored_username: str
    min_step: float
    deadline: datetime | None
    data_dir: Path
    google_sheet_key: str
    google_credentials_file: str

    @property
    def master_file(self) -> Path:
        return self.data_dir / "auction_bids_master.xlsx"


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ConfigError(f"Not found {name}")
    return value


def parse_deadline(value: str) -> datetime | None:
    value = value.strip()
    if not value:
        return None
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d %H:%M")
    except ValueError:
        raise ConfigError("AUCTION_DEADLINE has to be yyyy-mm-dd hh:mm") from None
    return parsed.replace(second=59, tzinfo=KYIV_TZ)


def load_settings() -> Settings:
    load_dotenv(Path.cwd() / ".env")
    start = datetime.strptime(os.getenv("LOT_START_DATE", "2026-10-01"), "%Y-%m-%d")
    return Settings(
        ig_account_id=_required("IG_BUSINESS_ACCOUNT_ID"),
        ig_access_token=_required("IG_ACCESS_TOKEN"),
        gemini_api_key=_required("GEMINI_API_KEY"),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        gemini_batch_size=int(os.getenv("GEMINI_BATCH_SIZE", "20")),
        api_version=os.getenv("IG_API_VERSION", "v21.0"),
        lot_start_date=start.replace(tzinfo=KYIV_TZ),
        ignored_username=os.getenv("IGNORED_USERNAME", "ucu_auction_of_meetings"),
        min_step=float(os.getenv("MIN_BID_STEP", "10")),
        deadline=parse_deadline(os.getenv("AUCTION_DEADLINE", "")),
        data_dir=Path(os.getenv("DATA_DIR", "data")),
        google_sheet_key=os.getenv("GOOGLE_SHEET_KEY", ""),
        google_credentials_file=os.getenv("GOOGLE_CREDENTIALS_FILE", "service_account.json"),
    )
