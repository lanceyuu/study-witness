# study-witness

A minimal, open reference implementation of **witnessed analysis**: an in-loop AI
agent records each analytic decision of a born-digital study to an append-only,
hash-chained **study ledger**, so the process can be verified and badged — while
**only the decision log crosses the wire, never raw or participant data.**

It accompanies the Policy Forum *"Can an agentic witness save the integrity of
social science?"* and is meant for review/reproduction, not production.

## The three roles (don't trust the model)
```
  RESEARCHER'S AGENT            JOURNAL-HOSTED LEDGER             JOURNAL / FUNDER
  (untrusted SENSOR)            (ROOT OF TRUST)                  (GATEKEEPER)
  Claude skill: witnessed- ──>  MCP server: study-ledger  ──>    verified-provenance
  analysis  (logs, refuses      append-only, hash-chained,       badge = process
  to relabel, sends digests)    log-only/no-data, verifiable     witnessed end-to-end
```
Trust comes from the append-only ledger + the journal gate — **never** from the
agent behaving. This is the Certificate Transparency pattern transplanted to
research integrity.

## See it in 30 seconds
```bash
python demo_witness.py
```
The witness declines to drop cases to chase significance (logging a *disclosed
exploratory deviation* instead), then a post-hoc edit to a saved result breaks
the chain and voids the badge. Full real output: [DEMO.md](DEMO.md).

## Contents
| File | Role |
|---|---|
| `ledger_core.py` | dependency-free append-only, tamper-evident, log-only ledger (the trust root) |
| `test_ledger.py` | tests proving append-only, tamper-evidence, raw-data rejection, badge logic |
| `mcp_server.py` | MCP server exposing the ledger (the platform / journal side) |
| `skills/witnessed-analysis/SKILL.md` | the researcher-side Claude skill (the sensor's instructions) |

## Quickstart
```bash
# 1. Verify the trust root works (no dependencies):
python test_ledger.py            # -> ALL TESTS PASSED

# 2. Inspect or verify any ledger:
python ledger_core.py verify ledgers/<id>.jsonl

# 3. Run the platform MCP server (needs the MCP SDK):
pip install "mcp[cli]"
python mcp_server.py             # register in the agent's MCP config as "study-ledger"

# 4. Give the researcher's agent the skill:
#    drop skills/witnessed-analysis/ into the agent's skills directory.
```

## Guarantees / non-guarantees
**Guarantees:** order of operations, plan-before-data, confirmatory vs. exploratory,
reproducibility from logged code + digests, and tamper-evidence (any post-hoc edit
breaks `verify_chain`).
**Does NOT guarantee:** validity, truth, or detection of work done off-system or of
priors imported from a prior peek. The badge certifies *witnessed process*, not the
result. See the paper's "perimeter of the claim."

## Production gap (not in this reference build)
Authentication; server-side trusted timestamping (replacing client `ts`); external
anchoring of the head hash to a public transparency log; per-submission isolation;
embargo/reveal workflow; and a monitored, multi-vendor steward governing the open spec.

MIT License (see `LICENSE`).
