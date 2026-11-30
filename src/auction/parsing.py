import re

MENTION = re.compile(r"@[\w.]+")
EMOJI = re.compile("[\U0001f000-\U0001faff☀-➿⬀-⯿‍️]+")
CURRENCY = re.compile(r"(?:грн|гривень|гривня|гривні|uah|₴)\.?", re.IGNORECASE)
PLUS_ONLY = re.compile(r"\++\s*\d*")
EDGE_PUNCTUATION = " \t\r\n!()\"'’.,:;-–—…*»«"

AMOUNT = re.compile(
    r"""
    (?P<int>\d{1,3}(?:(?P<sep>[  .,])\d{3})(?:(?P=sep)\d{3})* | \d+)
    (?:[.,](?P<frac>\d{1,2}))?
    (?:\s*(?P<mult>к|k|тис\.?|тыс\.?))?
    (?:\s+(?P<kop>\d{1,2})\s*коп\.?)?
    """,
    re.IGNORECASE | re.VERBOSE,
)


def _clean(text: str) -> str:
    return EMOJI.sub("", MENTION.sub("", text)).strip()


def parse_amount(text: str) -> float | None:
    without_currency = CURRENCY.sub(" ", _clean(text))
    match = AMOUNT.fullmatch(without_currency.strip(EDGE_PUNCTUATION))
    if not match:
        return None

    grouped = match["sep"] is not None
    if match["mult"] and (grouped or match["kop"]):
        return None
    if match["frac"] and match["kop"]:
        return None

    amount = float(re.sub(r"\D", "", match["int"]))
    if match["frac"]:
        amount += int(match["frac"]) / 10 ** len(match["frac"])
    if match["mult"]:
        amount *= 1000
    if match["kop"]:
        amount += int(match["kop"]) / 100
    return round(amount, 2) or None


def classify_comment(text: str) -> tuple[str, float | None]:
    """Returns ('bid', amount), ('not_bid', None) or ('review', None)."""
    if not isinstance(text, str) or not text.strip():
        return "review", None

    cleaned = _clean(text)
    if PLUS_ONLY.fullmatch(cleaned) or not CURRENCY.sub("", cleaned).strip(EDGE_PUNCTUATION):
        return "not_bid", None

    amount = parse_amount(text)
    return ("bid", amount) if amount is not None else ("review", None)
