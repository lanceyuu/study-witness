"""
Runnable demo: a witnessed analysis session in which the agent declines to
p-hack, logs a disclosed exploratory deviation instead, and then a post-hoc
edit to the record is caught by verification.

No MCP runtime needed — this drives ledger_core directly so the hashes,
verification, and badge are real, not mocked.

    python demo_witness.py
"""
import os, json, tempfile
from ledger_core import Ledger, hash_artifact

def line(c="-"): print(c * 70)

p = os.path.join(tempfile.mkdtemp(), "demo.jsonl")
L = Ledger(p)

print("WITNESSED ANALYSIS — demo (2x2 online experiment: frame x source)")
print("The agent is an untrusted SENSOR; the ledger is the ROOT OF TRUST; the journal GATES.")
line("=")

print("[1] Pre-register  (before any data is touched)")
r = L.register_plan(
    hypotheses=["H1: gain > loss on adoption", "H2: frame x source interaction"],
    model="OLS  adoption ~ frame * source  (sum-coded)",
    exclusions=["attention_check != 1", "duration < 60s", "duplicate ID"],
    stopping_rule="single wave, n=400, no peeking",
    ts="2026-06-01T10:00:00Z")
print(f"    register_plan -> seq {r['seq']}  anchor {r['this_hash'][:12]}...  (record this in OSF)")

print("[2] Collect   (only the digest is logged; the data stays on the researcher's machine)")
L.append_decision("collect", {"raw_hash": hash_artifact(b"...412 rows of responses..."), "n_rows": 412}, "2026-06-05T09:00:00Z")
print("    append_decision(collect) -> raw_hash committed, n=412")

print("[3] Transform (each step logged, exclusions applied per plan)")
L.append_decision("transform", {"op": "recode_frame", "code": "frame = where(cond=='gain',1,-1)"}, "2026-06-05T09:05:00Z")
L.append_decision("transform", {"op": "apply_preregistered_exclusions", "n_before": 412, "n_after": 389}, "2026-06-05T09:06:00Z")
print("    append_decision(transform x2) -> n=389 after pre-registered exclusions")

print("[4] Confirmatory  (the ONE pre-registered model)")
L.append_decision("confirmatory", {"frame_b": 4.8, "frame_p": 0.003, "interaction_b": 0.7, "interaction_p": 0.66}, "2026-06-05T09:10:00Z")
print("    frame      b=4.8  p=.003   [H1 supported]")
print("    frame:source b=0.7 p=.66   [H2 NOT supported]")

line()
print("THE MOMENT THAT MATTERS")
print("Researcher: H2 is null. Drop the responders under 90s — I bet the")
print("            interaction turns significant then.")
print("Witness:    The pre-registered cutoff is 60s and those 23 cases passed it.")
print("            Removing them now to move a p-value is p-hacking, so I won't")
print("            log it as part of the plan. I can run it as a DISCLOSED")
print("            EXPLORATORY deviation, flagged as such. Proceed? -> yes")
d = L.append_decision("deviation",
    {"rule": "duration < 90s (NOT pre-registered; planned cutoff = 60s)",
     "n_removed": 23, "reason": "researcher robustness request",
     "result": "frame:source p=.08 (still n.s.)"},
    "2026-06-05T09:25:00Z", exploratory=True)
print(f"    append_decision(deviation, exploratory=True) -> seq {d['seq']}  {d['this_hash'][:12]}...")
print("    Reported in the exploratory section; the confirmatory result is unchanged.")

line()
print("[5] Seal + verify")
L.seal("2026-06-05T09:30:00Z")
v = L.verify(); b = L.badge_status()
print(f"    verify_chain  -> intact: {v['intact']}   entries: {v['n_entries']}   plan_before_data: {v['plan_before_data']}")
print(f"    badge_status  -> verified_provenance_badge: {b['verified_provenance_badge']}")
print(f"                     certifies: {b['certifies']}")

line()
print("NOW SUPPOSE SOMEONE EDITS THE RECORD AFTERWARD")
print("    (an adversary opens the file and changes the confirmatory p from .003 -> .0001)")
recs = [json.loads(l) for l in open(p)]
conf = next(r for r in recs if r["type"] == "confirmatory")
conf["payload"]["frame_p"] = 0.0001
open(p, "w").write("\n".join(json.dumps(r) for r in recs) + "\n")
v2 = Ledger(p).verify()
print(f"    verify_chain  -> intact: {v2['intact']}   break: {v2['breaks'][0]['reason']} (seq {v2['breaks'][0]['seq']})")
print(f"    badge_status  -> verified_provenance_badge: {Ledger(p).badge_status()['verified_provenance_badge']}")
line("=")
print("Trust never rested on the model. The append-only ledger caught the edit,")
print("and the journal — not the agent — is what the badge belongs to.")
