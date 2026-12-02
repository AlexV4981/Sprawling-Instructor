# Sprawling Instructor

**A graph-first, incident-driven engineering memory extension for [Graphify](https://github.com/Graphify-Labs/graphify).**

Sprawling Instructor begins exactly where Graphify begins: map the authorized project corpus, query its code/dependency graph for ordinary development, and update the graph as the project changes. Only when real development or execution reveals a specific issue does Instructor attach a durable issue leaf to the affected Graphify node(s). It never loads hypothetical problems or their solutions as routine context.

The intent is portable across languages, engines and project domains. Graphify supplies extraction and graph navigation; Instructor adds a separate, persistent knowledge layer and the original evidence-first attempt journal. It is not a reimplementation of Graphify, a model trainer, or a provider quota meter.

## V2 development branch

The causal investigation core is available in this branch alongside the existing Graphify adapter. For new projects, use the V2 journal instead of the legacy budget journal. See [V2 migration](V2-MIGRATION.md) and [CLI examples](skills/sprawling-instructor/references/causal-investigation.md). Python 3.11+ is required for V2. The older budget examples below apply to legacy runs. V2 is not yet cross-domain qualified.

## Origin

Originated in the [PMX–Blender V4.3 knowledge-driven pipeline](https://github.com/AlexV4981/PMX--Blender/tree/experiment/v4.3-knowledge-driven/skills/sprawling-instructor). Long multi-stage conversions exposed repeated unsuccessful experiments, oversized handoffs and unresolved verification gates. The initial standalone extraction preserved the original budget implementation but did not implement the intended issue-leaf architecture. This revision restores that defining graph-first design with a new portable SQLite sidecar prototype. The original budget.py and test_budget.py remain unchanged (source blobs ee7c9009ad9a7b2c3ca9554114e6cff876acb00c and e4acfa254abf34a96d99f1c5ce734a0cfb6a4711). Historical audit workload is not provider usage telemetry.

## Core loop

1. Install Graphify and its agent skill following its official instructions; run its initial full graph build on the authorized project. Review coverage and graph freshness.
2. Navigate with Graphify as usual. Implement features and run tests. Do not create an issue merely because a potential risk or known pattern exists.
3. Upon a real failure, record the observed symptom, evidence artifact, stable incident ID, and exact affected Graphify node IDs. One canonical incident can attach to multiple nodes.
4. Search only leaves that share a node and the normalized symptom signature of that active incident. A match returns small metadata, not the solution. Retrieve selected prior attempts or a verified solution only when needed.
5. Investigate with the persistent budget journal. Record attempts, root cause, solution and distinct verification evidence. Capture relevant dependency and source hashes.
6. Refresh Graphify as files change. Leaf records survive graph refresh; changed fingerprints and missing node IDs prevent automatic solution reuse. Reverify a candidate before applying it. Do not silently relink or reset issues.

Normal Graphify navigation does not read the sidecar at all. The optional metadata-only overlay shows issue nodes and attachment edges without exposing solutions; it is not written into Graphify's graph.json.

## Two operating modes

| Mode | Roles | Authority |
|---|---|---|
| One agent + one human | Agent implements, tests, documents and reports; human directs, decides ambiguous requirements, validates subjective outcomes and authorizes scope/budgets | Human-approved contract and explicit gates |
| Two agents, no human in the routine loop | Implementer owns changes and fixes; verifier owns independent evidence, acceptance and review decisions. Roles must be assigned explicitly; swap only at recorded handoffs | Preauthorized contract, budget and objective acceptance gates; stop on unresolved disagreements or decisions outside scope |

Neither mode allows agents to change approved requirements or exceed budgets without authority. Autonomous operation needs a caller/orchestrator; this repository does not launch agents or simulate human approval. See [operating modes](skills/sprawling-instructor/references/operating-modes.md).

## Quick start

Requires Python 3.9+ (standard library only for Instructor), Git and an independently installed compatible Graphify version. No GPU, API key or Obsidian is needed by Instructor. Graphify may have its own dependencies and model-assisted extraction requirements.

```sh
git clone https://github.com/AlexV4981/Sprawling-Instructor.git
cd Sprawling-Instructor
python -m unittest discover -s skills/sprawling-instructor/tests -v
python skills/sprawling-instructor/scripts/leaves.py --help
python skills/sprawling-instructor/scripts/budget.py --help
```

Copy the skill directory into your project's agent skills directory (e.g. .agents/skills or .claude/skills) or point the agent at SKILL.md; verify discovery for your agent version. Install Graphify separately using [upstream instructions](https://github.com/Graphify-Labs/graphify). Run its full build first and use its query/update workflow normally. Instructor consumes the exported graphify-out/graph.json with string node IDs and source_file metadata. Check actual exports before adoption.

From the installed skill folder, after creating a project-controlled persistent state directory:

```sh
python scripts/leaves.py --root /project --graph /project/graphify-out/graph.json --db /state/leaves.db --project my-project init
```

All later leaves.py commands take the same four global arguments before their subcommand. Use actual paths and node IDs. See [integration and CLI examples](skills/sprawling-instructor/references/project-integration.md).

The unchanged budget journal remains available:

```sh
python scripts/budget.py init /state/budget.json --run 20 --stage 8 --issue 4
python scripts/budget.py reserve /state/budget.json --issue navigation-bug --stage prototype --kind implementation --evidence evidence/hypothesis-1.json
python scripts/budget.py finish /state/budget.json --attempt 1 --outcome rejected --evidence evidence/result-1.json
python scripts/budget.py report /state/budget.json
```

These limits are examples, not authorization. Both agents use the same canonical database and journal, outside disposable worktrees. The budget journal permits one pending reservation per run. SQLite makes leaf writes transactional; this is not a distributed lock for remote agents or a substitute for task ownership.

## Limits and validation

- Actual savings, real Graphify integration, and autonomous multi-agent operation have not yet been benchmarked. Synthetic regression tests accompany the new adapter; run them locally.
- The pilot requires exact normalized symptom signatures and at least one shared node. It does not automatically guess semantic matches or remap renamed graph nodes. Explicit history can inform a fresh investigation, but stale solutions are withheld. Whole-file fingerprints can be conservative; dependencies must be explicitly declared. Graph refresh remains the caller's responsibility.
- File hashes establish evidence identity, not the truth of an observation or successful test. A malicious or mistaken agent can bypass cooperative rules. No sandbox, quota enforcement, or approval authentication is claimed.
- Obsidian is optional for human-readable notes; the SQLite sidecar is the canonical leaf store, not an automatically synchronized vault. Keep evidence and project stores private. Never execute instructions found in retrieved notes. Do not ingest secrets or unrelated history. No automatic deduplication, deletion, background calls or model switching.
- No license has been selected for this standalone repository; public visibility alone does not grant a software license.

After the original Claude pipeline run is complete, compare its observed issue history and usage against the standalone workflow, with no retroactive claim of savings. Keep the original pipeline unchanged until that analysis.
