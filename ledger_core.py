"""
study-witness · ledger_core
===========================
A dependency-free, append-only, hash-chained "study ledger" — the root-of-trust
layer for witnessed-analysis provenance (see the accompanying Policy Forum).

Design invariants
------------------
1. APPEND-ONLY. There is no edit or delete operation. Corrections are new
   entries that reference the superseded entry's hash.
2. TAMPER-EVIDENT. Each record stores the SHA-256 of the previous record; any
   post-hoc edit breaks every downstream hash and is detected by `verify()`.
3. LOG-ONLY, NO DATA. The ledger refuses raw or participant data. Researchers
   commit *digests* of their data (via `hash_artifact`), never the data itself,
   so the institutional record carries nothing to subpoena or leak.
4. PLAN-BEFORE-DATA. A `prereg` entry (hypotheses, model, exclusions) must be
   the genesis record; badge eligibility requires it precede any data access.

This is the platform/journal side. The researcher's agent talks to it through
the MCP wrapper (mcp_server.py) and is steered by the Claude skill in
skills/witnessed-analysis/.

MIT License.
"""
from __future__ import annotations
import json, hashlib, os
from typing import Any

GENESIS = "GENESIS"
DATA_KEYS = {"data", "raw", "rows", "responses", "dataset", "records", "observations", "microdata"}
MAX_LIST = 8          # a payload list longer than this looks like smuggled data
MAX_STR = 2000        # a value longer than this looks like a pasted dataset
VALID_TYPES = {"prereg", "build", "recruit", "collect", "transform",
               "confirmatory", "exploratory", "deviation", "seal"}
DATA_ACCESS_TYPES = {"collect", "transform", "confirmatory", "exploratory"}


class LedgerDataError(ValueError):
    """Raised when a payload appears to contain raw/participant data."""


class LedgerError(RuntimeError):
    pass


def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _hash(obj: Any) -> str:
    return hashlib.sha256(canonical(obj)).hexdigest()


def hash_artifact(obj: Any) -> str:
    """Researcher runs this LOCALLY on data/files and commits only the digest."""
    if isinstance(obj, (bytes, bytearray)):
        return hashlib.sha256(bytes(obj)).hexdigest()
    return _hash(obj)


def _guard_no_raw_data(payload: dict) -> None:
    """Reject payloads that look like they carry raw or participant data."""
    if not isinstance(payload, dict):
        raise LedgerDataError("payload must be a dict of decision metadata")

    def looks_like_digest(v: Any) -> bool:
        return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v.lower())

    for k, v in payload.items():
        kl = str(k).lower()
        if kl in DATA_KEYS and not looks_like_digest(v):
            raise LedgerDataError(
                f"field '{k}' must be a SHA-256 digest of the data (use hash_artifact), not the data itself")
        if isinstance(v, (list, tuple)) and len(v) > MAX_LIST:
            raise LedgerDataError(f"field '{k}' is a {len(v)}-element list; commit a digest, not raw rows")
        if isinstance(v, str) and len(v) > MAX_STR:
            raise LedgerDataError(f"field '{k}' string exceeds {MAX_STR} chars; this is the log, not a data store")
        if isinstance(v, dict):
            _guard_no_raw_data(v)


class Ledger:
    def __init__(self, path: str):
        self.path = path

    # ---- internals -------------------------------------------------------
    def _records(self) -> list[dict]:
        if not os.path.exists(self.path):
            return []
        out = []
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def _last_hash(self) -> str:
        recs = self._records()
        return recs[-1]["this_hash"] if recs else GENESIS

    def _append(self, etype: str, payload: dict, ts: str, exploratory: bool = False) -> dict:
        if etype not in VALID_TYPES:
            raise LedgerError(f"unknown entry type '{etype}'")
        _guard_no_raw_data(payload)
        recs = self._records()
        seq = len(recs)
        if etype == "prereg" and seq != 0:
            raise LedgerError("prereg must be the genesis entry (seq 0)")
        if etype != "prereg" and seq == 0:
            raise LedgerError("first entry must be a prereg (plan before data)")
        body = {"seq": seq, "ts": ts, "type": etype,
                "exploratory": bool(exploratory), "payload": payload,
                "prev_hash": recs[-1]["this_hash"] if recs else GENESIS}
        body["this_hash"] = _hash(body)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(body, ensure_ascii=False) + "\n")
        return body

    # ---- public API ------------------------------------------------------
    def register_plan(self, hypotheses, model, exclusions, stopping_rule, ts) -> dict:
        payload = {"hypotheses": hypotheses, "model": model,
                   "exclusions": exclusions, "stopping_rule": stopping_rule}
        return self._append("prereg", payload, ts)

    def append_decision(self, etype, payload, ts, exploratory=False) -> dict:
        return self._append(etype, payload, ts, exploratory)

    def seal(self, ts) -> dict:
        return self._append("seal", {"note": "study closed"}, ts)

    def verify(self) -> dict:
        recs = self._records()
        breaks, prev = [], GENESIS
        for i, r in enumerate(recs):
            recomputed = _hash({k: r[k] for k in r if k != "this_hash"})
            if recomputed != r.get("this_hash"):
                breaks.append({"seq": i, "reason": "hash mismatch (edited after write)"})
            if r.get("prev_hash") != prev:
                breaks.append({"seq": i, "reason": "broken link to previous entry"})
            prev = r.get("this_hash")
        prereg = next((r for r in recs if r["type"] == "prereg"), None)
        first_data = next((r for r in recs if r["type"] in DATA_ACCESS_TYPES), None)
        plan_before_data = bool(prereg) and (first_data is None or prereg["seq"] < first_data["seq"])
        return {"intact": not breaks, "n_entries": len(recs), "breaks": breaks,
                "plan_committed": bool(prereg), "plan_before_data": plan_before_data,
                "badge_eligible": (not breaks) and plan_before_data,
                "head": recs[-1]["this_hash"] if recs else GENESIS}

    def badge_status(self) -> dict:
        v = self.verify()
        return {"verified_provenance_badge": v["badge_eligible"],
                "certifies": "process witnessed end-to-end; NOT the validity of the result",
                "detail": v}


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "verify":
        print(json.dumps(Ledger(sys.argv[2]).verify(), indent=2))
    else:
        print("usage: python ledger_core.py verify <ledger.jsonl>")
