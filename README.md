# Auction of meeting bids tracking 

Daily collection of bids from Instagram auction comments, their classification, and statistics.

## How It Works

1. Collects comments and replies on posts starting from `LOT_START_DATE` (Kyiv time).
2. Merges this data with the master file using `comment_id`.
3. Parses unambiguous bids using regex; processes the rest via Gemini. Gemini results are cached
   as long as the comment text remains unchanged.
4. Applies auction rules to determine the winners, the final amount, and the median.

## Auction rules

- A deleted comment invalidates the bid.
- Each subsequent bid must exceed the previously accepted bid by at least
  `MIN_BID_STEP` (10 UAH). The first bid on a lot can be of any amount.
- Bids placed after the `AUCTION_DEADLINE` are not accepted (the specified minute is included).

Before a new auction, update `LOT_START_DATE` and `AUCTION_DEADLINE` in the `.env` file;
for specific master files, also update the `DATA_DIR`. Run the final process after the deadline.
The reason for the rejection of any bid can be found on the `Bids` sheet.

## Installation

Requires Python 3.10+, an Instagram Business account with a Graph API access token, and a Gemini API key.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .                 # With Google Sheets: pip install -e ".[sheets]"
cp .env.example .env             # Fill in your values
```

## Usage

Run once a day from the project root while the auction is active:

```bash
auction-pipeline                 # or: python -m auction
```

Outputs are saved to `data/`:

| File                       | Contents                                                            |
| -------------------------- | ------------------------------------------------------------------- |
| `auction_bids_master.xlsx` | All comments with classification labels                             |
| `daily_snapshots/`         | Raw data collected on a specific day                                |
| `daily_stats/`             | Winners, summary statistics, and comments flagged for manual review |

To manually override a classification, update `Is Bid` and `Bid Amount` in the master file and set `Source = manual`.

## Google Sheets Setup

1. Create a project in Google Cloud Console and enable the **Google Sheets API** and **Google Drive API**.
2. Create a service account, generate a JSON key, and save it as `service_account.json` in the project root.
3. Create a Google Sheet and share it (with **Editor** permissions) with the `client_email` from that JSON file.
4. Add the spreadsheet ID to `GOOGLE_SHEET_KEY` in `.env`.
5. Run `pip install -e ".[sheets]"`, then `python scripts/check_sheets.py`.

## Windows Task Scheduler

1. Test `scripts\run_daily.bat` manually (requires the `.venv` environment) and inspect `logs\run.log`.
2. Open **Task Scheduler → Create Task**. Under **Triggers**, select **Daily**. Under **Actions**, select **Start a program** and set **Program/script** to the full path of `run_daily.bat`.
3. Under **Settings**, enable **"Run task as soon as possible after a scheduled start is missed"**.
4. Click **Run** and verify that **Last Run Result** is `0x0` (success) and check the log file.

## Limitations

- Comment deletions are only detected on the next run. When a parent comment is deleted, its replies disappear as well.
- Gemini classification may occasionally make mistakes.
- A falsely parsed, overly high bid will block subsequent valid bids — always review the `Bids` sheet.

## Privacy

Comment texts that cannot be parsed via regex are sent to the Gemini API. The `data/` directory contains personal data and is excluded from Git.

## Project Structure

```text
src/auction/
├── config.py          # Configuration loaded from .env
├── instagram.py       # Instagram Graph API client
├── parsing.py         # Regex-based bid parsing
├── gemini.py          # Gemini API classification
├── rules.py           # Auction business rules
├── classification.py  # Master merge & incremental classification
├── stats.py           # Winners & daily summary stats
├── storage.py         # Excel I/O
├── sheets.py          # Google Sheets integration
└── pipeline.py        # Main pipeline orchestration
```

## Development

```bash
pip install -e ".[dev
```
