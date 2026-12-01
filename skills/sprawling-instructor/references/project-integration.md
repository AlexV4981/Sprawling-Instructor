# Integration and command examples

## Set up once
Install Graphify from upstream, map the entire authorized project corpus and review its graph coverage. Use Graphify's own queries, navigation and incremental updates for day-to-day tasks. Instructor's sidecar reads graphify-out/graph.json but never changes it. Store one database, budget journal and evidence directory under project control; exclude sensitive files and generated state from public commits. Keep source graph current and the same project identity across agents. Separate worktrees can use the same sidecar only when exact IDs, relevant files and current graph snapshots are reconciled; one writer/active task at a time is recommended.

## Incident workflow
Every leaves.py command requires --root PROJECT --graph GRAPH_JSON --db STATE_DB --project STABLE_PROJECT_ID before the subcommand. Examples below use PREFIX as shorthand for python scripts/leaves.py followed by those four arguments, not a literal command.

```text
PREFIX init
PREFIX observe --id INC-001 --node exact-graphify-id --symptom "navigation timeout" --evidence evidence/observed.txt
PREFIX match --active INC-001
PREFIX history --active INC-001 --candidate INC-OLD
PREFIX recall --active INC-001 --candidate INC-OLD
PREFIX attempt --id INC-001 --outcome rejected --hypothesis evidence/h1.txt --result evidence/r1.txt
PREFIX resolve --id INC-001 --cause "verified cause" --solution "verified correction" --verification evidence/test.txt --dependency src/relevant.py
PREFIX overlay
```

The example presumes the files and IDs actually exist. Multiple --node or --dependency flags are allowed. Observe does not return prior solutions. Match requires an open observed incident and returns up to five metadata records. History returns at most five recent attempt references for a matching leaf; recall returns a matching verified solution only if fingerprints and verification evidence still match. Overlay explicitly emits metadata-only leaf nodes and edges for optional visualization. Never automatically inject overlay or full store into prompts. Normal Graphify queries remain unchanged.

Record attempts in budget.py before work and finish them with evidence. The leaves.py attempt command logs evidence after the fact; it does not enforce reservations itself. Resolve only after authoritative testing. The tool cannot determine whether a claim is true. Changed files, missing nodes or missing proof block direct reuse; inspect history for a new hypothesis and re-test. Rename/remap/reverification lifecycle tools are not yet implemented; retain old leaves and record a new incident when appropriate rather than silently reassigning them.

## Optional Obsidian
Use a human-readable note for the authoritative contract, current checkpoint, and verified summaries linked to issue IDs. Do not duplicate the full database as agent context. There is no automatic Obsidian sync. Git version-controls approved notes, not a live SQLite database between disconnected machines. For remote agents, explicitly transfer ownership and state through a trusted orchestrator rather than running concurrent independent copies.

## Evaluation
Compare graph-only vs graph+Instructor with matched tasks and actual logs: input/output usage where available, repeated attempts, correct recall precision, false/stale reuse, regressions, acceptance results and time. Count initial graph costs and indexing overhead. Distinguish observed usage from estimates. Include clean tasks with zero incidents: the expected extra retrieved solution context is zero. Include repeated and unrelated incidents, graph refresh, missing dependencies, and both operating modes. Do not infer actual savings from documentation.
