# V2 causal investigation journal

Requires Python 3.11+ (standard library only). The generic journal is separate from the Graphify SQLite leaf store. Use the same stable lowercase incident ID in both where possible; retain an explicit cross-reference otherwise. Graphify is the source navigator; leaves.py is the recall index; investigation.py is the canonical attempt journal for new runs. No automatic synchronization or V1 migration is provided.

## Setup

From the skill folder, create a private project-controlled state directory and run:

```sh
python scripts/investigation.py /state/investigations.jsonl init --run 20 --stage 8 --issue 4
```

The numbers are illustrative, not authorization. Commands below take the journal path before the subcommand. Mutation commands take a JSON payload file and --root /project. All evidence paths are relative to that root and must refer to nonempty existing files. Keep evidence immutable.

## Payloads

Issue: {"id":"navigation-bug","stage":"prototype","symptom":"Agent cannot navigate","acceptance":"Navigation integration tests pass","baseline":"candidate-1","protected":["Combat movement"],"evidence":"evidence/observed.txt"}

Hypothesis: {"id":"navigation-bug","hypothesis":"bad-navmesh","family":"navigation","claim":"Navigation mesh is disconnected","falsifier":"Path query succeeds between the affected positions"}

Reserve: {"id_issue":"navigation-bug","stage":"prototype","hypothesis":"bad-navmesh","method":"path-query","expected":"No valid path","rollback":"candidate-1","kind":"diagnosis","evidence":"evidence/plan.txt"}

Finish: {"attempt":3,"outcome":"diagnosis","causal_status":"confirmed","evidence":"evidence/path-result.txt","conclusion":"No valid path"}

Use the actual reservation event sequence number returned by reserve, not the example number. Reserve an implementation only after causal confirmation; finish it with outcome retained, partial, rejected, inconclusive, harness-failure or environment-failure. A retained result requires acceptance_met and protected_pass true and a verification file; these assertions must come from actual independent checks. The journal cannot judge their truth.

Extension: {"scope":"issue","target":"navigation-bug","amount":2,"actor":"human","statement":"Approved two further attempts","authorization":"decision-1"}

Resolve: {"id":"navigation-bug","status":"resolved","applicability":"Disconnected navmesh regions","limitations":"Verify runtime agent settings independently"}

A resolved issue emits a candidate knowledge record, not a verified reusable solution. Use leaves.py resolve only after independent verification and graph refresh as needed.

```sh
python scripts/investigation.py /state/investigations.jsonl issue issue.json --root /project
python scripts/investigation.py /state/investigations.jsonl hypothesis hypothesis.json --root /project
python scripts/investigation.py /state/investigations.jsonl reserve reservation.json --root /project
python scripts/investigation.py /state/investigations.jsonl finish result.json --root /project
python scripts/investigation.py /state/investigations.jsonl status
python scripts/investigation.py /state/investigations.jsonl resume /state/active.json --max-bytes 12000
python scripts/investigation.py /state/investigations.jsonl knowledge
```

## Limits

Serial cooperative use only; a stale lock after process failure must be investigated before manual cleanup. Hash chains require an external trusted anchor to detect deliberate rewriting. Evidence identity does not prove correctness, actor strings are not authenticated, and paraphrased causal claims may evade exact duplicate checks. Do not expose private project evidence. The original V1 scripts remain available for existing runs.
