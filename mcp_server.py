"""
study-witness · MCP server (the platform / journal side)
========================================================
Exposes the append-only study ledger as Model Context Protocol (MCP) tools, so a
researcher's own AI agent can leave an irreversible trace as it works — while
ONLY the decision log crosses the wire, never raw or participant data.

A journal or publisher runs one of these per submission (or per researcher),
hands the researcher a `ledger_id`, and later verifies the chain and awards the
verified-provenance badge. Trust rests on this append-only server + the journal
gate, NOT on the researcher's model behaving.

Run:
    pip install "mcp[cli]"
    python mcp_server.py            # stdio server; register in the agent's MCP config

Tools:
    register_plan      commit hypotheses/model/exclusions BEFORE data (genesis)
    hash_artifact      digest data/files LOCALLY -> commit the hash, not the data
    append_decision    log one build/recruit/collect/transform/confirmatory/
                       exploratory/deviation step, with its effect on the estimate
    verify_chain       recompute the hash chain; report breaks
    badge_status       report verified-provenance eligibility

NOTE: this is a reference implementation for review, not a hardened service.
A production deployment adds authentication, server-side timestamping (the
client `ts` here would be replaced by trusted receipt time), external anchoring
of the head hash to a public transparency log, and per-submission isolation.
MIT License.
"""
from __future__ import annotations
import os
from ledger_core import Ledger, hash_artifact as _hash_artifact, LedgerDataError, LedgerError

try:
    from mcp.server.fastmcp import FastMCP
except ImportError as e:  # pragma: no cover
    raise SystemExit("Install the MCP SDK first:  pip install \"mcp[cli]\"") from e

LEDGER_DIR = os.environ.get("STUDY_LEDGER_DIR", os.path.join(os.path.dirname(__file__), "ledgers"))
os.makedirs(LEDGER_DIR, exist_ok=True)

mcp = FastMCP("study-ledger")


def _path(ledger_id: str) -> str:
    safe = "".join(c for c in ledger_id if c.isalnum() or c in "-_")
    if not safe:
        raise ValueError("invalid ledger_id")
    return os.path.join(LEDGER_DIR, f"{safe}.jsonl")


@mcp.tool()
def register_plan(ledger_id: str, hypotheses: list[str], model: str,
                  exclusions: list[str], stopping_rule: str, ts: str) -> dict:
    """Commit the pre-registration as the genesis entry — BEFORE any data access.
    Returns the anchor hash to record in your public registration (e.g., OSF)."""
    rec = Ledger(_path(ledger_id)).register_plan(hypotheses, model, exclusions, stopping_rule, ts)
    return {"ok": True, "anchor_hash": rec["this_hash"], "seq": rec["seq"]}


@mcp.tool()
def hash_artifact(obj) -> dict:
    """Digest data/files LOCALLY and commit only the hash. Never send raw data."""
    return {"sha256": _hash_artifact(obj)}


@mcp.tool()
def append_decision(ledger_id: str, entry_type: str, payload: dict, ts: str,
                    exploratory: bool = False) -> dict:
    """Append one decision. entry_type in build|recruit|collect|transform|
    confirmatory|exploratory|deviation. `payload` is decision metadata only
    (op, code, effect_on_estimate, counts, digests) — raw/participant data is
    rejected; commit a digest via hash_artifact instead."""
    try:
        rec = Ledger(_path(ledger_id)).append_decision(entry_type, payload, ts, exploratory)
        return {"ok": True, "seq": rec["seq"], "this_hash": rec["this_hash"]}
    except LedgerDataError as e:
        return {"ok": False, "error": "raw_data_rejected", "detail": str(e)}
    except LedgerError as e:
        return {"ok": False, "error": "ledger_error", "detail": str(e)}


@mcp.tool()
def verify_chain(ledger_id: str) -> dict:
    """Recompute the hash chain end-to-end and report any post-hoc edits."""
    return Ledger(_path(ledger_id)).verify()


@mcp.tool()
def badge_status(ledger_id: str) -> dict:
    """Report verified-provenance badge eligibility (process, not validity)."""
    return Ledger(_path(ledger_id)).badge_status()


if __name__ == "__main__":
    mcp.run()
