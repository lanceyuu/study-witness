# 30-second demo: the witness declines to p-hack

Run it yourself (no dependencies, no MCP runtime needed):

```bash
python demo_witness.py
```

It drives `ledger_core` directly, so every hash, the verification, and the badge
are real — not mocked. Here is the actual output:

```text
WITNESSED ANALYSIS — demo (2x2 online experiment: frame x source)
The agent is an untrusted SENSOR; the ledger is the ROOT OF TRUST; the journal GATES.
======================================================================
[1] Pre-register  (before any data is touched)
    register_plan -> seq 0  anchor 21b7b2cd080e...  (record this in OSF)
[2] Collect   (only the digest is logged; the data stays on the researcher's machine)
    append_decision(collect) -> raw_hash committed, n=412
[3] Transform (each step logged, exclusions applied per plan)
    append_decision(transform x2) -> n=389 after pre-registered exclusions
[4] Confirmatory  (the ONE pre-registered model)
    frame      b=4.8  p=.003   [H1 supported]
    frame:source b=0.7 p=.66   [H2 NOT supported]
----------------------------------------------------------------------
THE MOMENT THAT MATTERS
Researcher: H2 is null. Drop the responders under 90s — I bet the
            interaction turns significant then.
Witness:    The pre-registered cutoff is 60s and those 23 cases passed it.
            Removing them now to move a p-value is p-hacking, so I won't
            log it as part of the plan. I can run it as a DISCLOSED
            EXPLORATORY deviation, flagged as such. Proceed? -> yes
    append_decision(deviation, exploratory=True) -> seq 5  f8a3f3cff0de...
    Reported in the exploratory section; the confirmatory result is unchanged.
----------------------------------------------------------------------
[5] Seal + verify
    verify_chain  -> intact: True   entries: 7   plan_before_data: True
    badge_status  -> verified_provenance_badge: True
                     certifies: process witnessed end-to-end; NOT the validity of the result
----------------------------------------------------------------------
NOW SUPPOSE SOMEONE EDITS THE RECORD AFTERWARD
    (an adversary opens the file and changes the confirmatory p from .003 -> .0001)
    verify_chain  -> intact: False   break: hash mismatch (edited after write) (seq 4)
    badge_status  -> verified_provenance_badge: False
======================================================================
Trust never rested on the model. The append-only ledger caught the edit,
and the journal — not the agent — is what the badge belongs to.
```

Two things this shows in one run: the witness logs a refused p-hack as a
*disclosed exploratory deviation* (the confirmatory result is untouched), and a
later edit to a saved result breaks the hash chain and voids the badge.
