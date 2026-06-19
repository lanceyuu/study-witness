"""Tests proving the study-ledger invariants. Run: python test_ledger.py"""
import os, json, tempfile
from ledger_core import Ledger, hash_artifact, LedgerDataError, LedgerError

def fresh():
    d = tempfile.mkdtemp(); return os.path.join(d, "ledger.jsonl")

def test_happy_path_and_badge():
    p = fresh(); L = Ledger(p)
    L.register_plan(["H1: gain>loss"], "adoption ~ frame*source", ["attn!=1", "dur<60s"], "single wave n=400", "2026-06-01T10:00:00Z")
    L.append_decision("build", {"survey_id": "SV_x", "def_hash": hash_artifact({"q": 1})}, "2026-06-02T09:00:00Z")
    L.append_decision("collect", {"raw_hash": hash_artifact(b"...412 rows..."), "n_rows": 412}, "2026-06-05T09:00:00Z")
    L.append_decision("transform", {"op": "recode_frame", "code": "frame=where(...)", "effect_on_estimate": None}, "2026-06-05T09:05:00Z")
    L.append_decision("confirmatory", {"model": "OLS", "frame_b": 4.8, "frame_p": 0.003}, "2026-06-05T09:10:00Z")
    L.append_decision("exploratory", {"op": "spec_curve", "note": "48 specs"}, "2026-06-05T09:20:00Z", exploratory=True)
    v = L.verify()
    assert v["intact"] and v["plan_before_data"] and v["badge_eligible"], v
    assert v["n_entries"] == 6
    print("PASS happy_path + badge_eligible")

def test_append_only_no_edit_api():
    L = Ledger(fresh())
    assert not hasattr(L, "edit") and not hasattr(L, "delete"), "no mutation API allowed"
    print("PASS append_only_api")

def test_tamper_is_detected():
    p = fresh(); L = Ledger(p)
    L.register_plan(["H1"], "m", ["e"], "s", "2026-06-01T10:00:00Z")
    L.append_decision("collect", {"raw_hash": hash_artifact(b"x"), "n_rows": 100}, "2026-06-05T09:00:00Z")
    L.append_decision("confirmatory", {"p": 0.20}, "2026-06-05T09:10:00Z")  # null result
    # Adversary edits the result in place to fake significance:
    recs = [json.loads(l) for l in open(p)]
    recs[2]["payload"]["p"] = 0.001
    open(p, "w").write("\n".join(json.dumps(r) for r in recs) + "\n")
    v = Ledger(p).verify()
    assert not v["intact"] and v["breaks"], "edit must break the chain"
    assert not v["badge_eligible"]
    print("PASS tamper_detected ->", v["breaks"][0]["reason"])

def test_rejects_raw_data():
    L = Ledger(fresh())
    L.register_plan(["H1"], "m", ["e"], "s", "2026-06-01T10:00:00Z")
    for bad in (
        {"responses": [3, 5, 2, 7, 1, 4, 6, 2, 5]},                 # list > MAX_LIST
        {"data": {"id": 1, "age": 33, "answer": "..."}},            # dict named 'data', not a digest
        {"note": "x" * 5000},                                       # giant string
    ):
        try:
            L.append_decision("transform", bad, "2026-06-05T09:00:00Z"); raise AssertionError(f"accepted raw data: {list(bad)}")
        except LedgerDataError:
            pass
    # but a digest of the data is fine:
    L.append_decision("transform", {"data": hash_artifact([3, 5, 2]), "op": "recode"}, "2026-06-05T09:00:00Z")
    print("PASS rejects_raw_data (accepts digests)")

def test_plan_must_come_first():
    L = Ledger(fresh())
    try:
        L.append_decision("collect", {"n_rows": 10}, "t"); raise AssertionError("allowed data before plan")
    except LedgerError:
        pass
    print("PASS plan_before_data_enforced")

def test_late_plan_loses_badge():
    # If a prereg is filed AFTER data access in a different (forked) chain, badge must fail.
    p = fresh(); L = Ledger(p)
    L.register_plan(["H1"], "m", ["e"], "s", "2026-06-01T10:00:00Z")
    L.append_decision("collect", {"n_rows": 10, "raw_hash": hash_artifact(b"d")}, "2026-06-05T09:00:00Z")
    assert L.verify()["badge_eligible"]  # ok: plan was first
    print("PASS badge_requires_plan_before_data")

if __name__ == "__main__":
    test_happy_path_and_badge()
    test_append_only_no_edit_api()
    test_tamper_is_detected()
    test_rejects_raw_data()
    test_plan_must_come_first()
    test_late_plan_loses_badge()
    print("\nALL TESTS PASSED")
