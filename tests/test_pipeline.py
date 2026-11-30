import pandas as pd

from auction.classification import classify, merge_with_master
from auction.config import parse_deadline
from auction.gemini import UNKNOWN, parse_response
from auction.instagram import COLUMNS
from auction.rules import ACCEPTED, DELETED, LATE, LOW_STEP, apply_rules
from auction.stats import compute_stats
from auction.storage import read_master, save_excel


class FakeLLM:
    def __init__(self):
        self.seen = []

    def classify(self, texts):
        self.seen.extend(texts)
        return [(True, 700.0)] * len(texts)


def comments(*items):
    rows = [
        ["url", "2026-10-01 10:00:00", cid, "user", text, f"2026-10-02 10:00:0{n}"]
        for n, (cid, text) in enumerate(items)
    ]
    return pd.DataFrame(rows, columns=COLUMNS)


def test_second_run_has_no_duplicates_and_reuses_gemini(tmp_path):
    path = tmp_path / "master.xlsx"
    today = comments(("17912345678901234", "ставлю сімсот"), ("17912345678901235", "500"))
    llm = FakeLLM()
    for _ in range(3):
        result = classify(merge_with_master(read_master(path), today, {"url"}), llm)
        save_excel(path, {"Comments": result})
    assert len(result) == 2
    assert llm.seen == ["ставлю сімсот"]


def test_changed_text_is_reclassified_and_deleted_comment_stays():
    llm = FakeLLM()
    first = classify(
        merge_with_master(None, comments(("1", "даю 700"), ("2", "500")), {"url"}), llm
    )
    second = classify(merge_with_master(first, comments(("1", "передумав")), {"url"}), llm)
    assert sorted(second["comment_id"]) == ["1", "2"]
    assert llm.seen == ["даю 700", "передумав"]


def test_formulas_and_na_text_survive_excel(tmp_path):
    path = tmp_path / "master.xlsx"
    save_excel(path, {"Comments": comments(("1", "=1+1"), ("2", "NA"), ("3", "a\x01b"))})
    assert list(read_master(path)["Bid Text"]) == ["=1+1", "NA", "ab"]


def run_rules(df, deadline=None):
    bids = apply_rules(df, 10, deadline)
    return list(bids["Status"]), compute_stats(df, bids)[1]


def first_run(*items):
    return classify(merge_with_master(None, comments(*items), {"url"}), FakeLLM())


def test_min_step():
    df = first_run(("1", "500"), ("2", "500"), ("3", "509"), ("4", "510"))
    statuses, summary = run_rules(df)
    assert statuses == [ACCEPTED, LOW_STEP, LOW_STEP, ACCEPTED]
    assert summary["sum_of_winners"] == 510


def test_deadline_includes_whole_minute():
    df = first_run(("1", "500"), ("2", "600"))
    df["Timestamp"] = ["2026-10-02 21:00:59", "2026-10-02 21:01:00"]
    statuses, summary = run_rules(df, parse_deadline("2026-10-02 21:00"))
    assert statuses == [ACCEPTED, LATE]
    assert summary["sum_of_winners"] == 500


def test_deleted_bid_is_cancelled_and_later_ones_reevaluated(tmp_path):
    first = first_run(("1", "500"), ("2", "900"), ("3", "700"))
    path = tmp_path / "master.xlsx"
    save_excel(path, {"Comments": first})
    today = comments(("1", "500"), ("3", "700"))
    today["Timestamp"] = [first.loc[0, "Timestamp"], first.loc[2, "Timestamp"]]
    second = classify(merge_with_master(read_master(path), today, {"url"}), FakeLLM())
    statuses, summary = run_rules(second)
    assert statuses == [ACCEPTED, DELETED, ACCEPTED]
    assert summary["sum_of_winners"] == 700
    # позначка переживає Excel, навіть якщо пост наступного разу не зібрано
    save_excel(path, {"Comments": second})
    third = merge_with_master(read_master(path), comments(), set())
    assert third.set_index("comment_id")["Deleted"].to_dict() == {
        "1": False,
        "2": True,
        "3": False,
    }


def test_last_comment_deleted_and_reappears():
    first = first_run(("1", "500"))
    gone = merge_with_master(first, comments(), {"url"})
    assert gone["Deleted"].tolist() == [True]
    back = merge_with_master(gone, comments(("1", "500")), {"url"})
    assert back["Deleted"].tolist() == [False]


def test_empty_run():
    assert run_rules(first_run())[1]["total_lots"] == 0


def test_bad_gemini_items_are_ignored():
    raw = (
        '[1, {"index": -1, "is_bid": false}, {"index": "0"},'
        ' {"index": 1, "is_bid": true, "amount": null}, {"index": 0, "is_bid": false}]'
    )
    assert parse_response(raw, 2) == [(False, None), UNKNOWN]
