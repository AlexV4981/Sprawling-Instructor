# Sprawling Instructor

**Evidence-first execution guidance for long-running AI-assisted projects.**

Sprawling Instructor is a portable agent skill and a small, dependency-free Python attempt journal. It helps coding agents conserve context, avoid repeated speculative fixes, preserve project requirements, and stop investigations when authorized work budgets are exhausted. It is intended for Codex, Claude Code, and other agents that can read instructions and run a local CLI.

## Origin

This skill originated in the [PMX–Blender V4.3 knowledge-driven pipeline](https://github.com/AlexV4981/PMX--Blender/tree/experiment/v4.3-knowledge-driven/skills/sprawling-instructor), where long multi-stage asset conversion work exposed repeated unsuccessful experiments, oversized handoffs, and unresolved verification gates. The original production audit measured engineering workload, not provider usage. This standalone edition extracts the reusable execution protocol and preserves the original attempt-journal implementation and tests.

It is **not** Graphify, a graph-building engine, an autonomous orchestrator, a model trainer, or a quota meter. It can work with a read-only project graph or an ordinary source index, but does not require either. It does not replace human approvals or project-specific tests.

## What it does

- Tracks human-authorized run, stage and issue attempt limits in a persistent JSON journal.
- Charges attempts before work, even across sessions and handoffs.
- Requires a distinct evidence-backed hypothesis and result reference for each attempt.
- Requires renewed diagnosis after two non-improving implementations; blocks further work after three non-improvements or an unsuccessful renewed diagnosis.
- Separates measured usage from estimates and reports coverage, outcomes and remaining attempts.
- Checks concise instruction and resume-file size budgets.
- Guides agents toward focused retrieval, deterministic verification and evidence-based handoffs.

## Quick start

Requires Python 3.9+ (standard library only), Git if cloning. No API key, GPU, Obsidian, or external service is required.

```sh
git clone https://github.com/AlexV4981/Sprawling-Instructor.git
cd Sprawling-Instructor
python -m unittest discover -s skills/sprawling-instructor/tests -v
python skills/sprawling-instructor/scripts/budget.py --help
```

Copy `skills/sprawling-instructor/` into the target project's `.agents/skills/` for Codex or `.claude/skills/` for Claude Code, or point an agent directly at its SKILL.md. Verify discovery in your installed agent version. For both agents, keep **one canonical journal outside their separate worktrees** and pass its same absolute path to each. One active reservation per journal is enforced; use sequential task ownership. Do not reset the journal to evade limits.

From the installed skill directory, after creating a project-controlled state directory, use:

```sh
python scripts/budget.py init /path/to/state/budget.json --run 20 --stage 8 --issue 4
python scripts/budget.py reserve /path/to/state/budget.json --issue navigation-bug --stage prototype --kind implementation --evidence evidence/hypothesis-1.json
python scripts/budget.py finish /path/to/state/budget.json --attempt 1 --outcome rejected --evidence evidence/result-1.json
python scripts/budget.py report /path/to/state/budget.json
```

These numbers and paths are illustrative, not defaults or permission to spend usage. Get explicit human approval for limits first. Evidence files should exist and be immutable (prefer content hash plus path); the journal checks unique reference strings, not their contents.

## Optional project memory

Use plain Markdown, Git, or an Obsidian vault. Keep the approved specification authoritative, record verified solutions and dependency fingerprints, and retrieve only the notes relevant to the current task. See [project integration](skills/sprawling-instructor/references/project-integration.md). Graphify, Context Mode, QMD and other retrieval tools may complement this skill; none are installed or bundled.

## Boundaries and validation

This is a cooperative, opt-in guardrail. It cannot intercept arbitrary execution, authenticate human approvals, validate evidence bytes, enforce provider quotas, or guarantee fewer tokens. The journal has no extension command. Lock files can remain after interruption; inspect the active writer and pending reservation before any manual lock recovery, and never discard counters. Do not use separate worktree-local journals for the same run.

The original unit tests are included unchanged. Run them in your environment. Actual usage savings and cross-project effectiveness remain unmeasured. The original optional artifact deduplication subgate is intentionally excluded from this portable core; no filesystem deduplication or deletion is performed.

## Provenance

Source branch: `experiment/v4.3-knowledge-driven`, path `skills/sprawling-instructor/`. Original Git blob SHA for budget.py: `ee7c9009ad9a7b2c3ca9554114e6cff876acb00c`; original test_budget.py: `e4acfa254abf34a96d99f1c5ce734a0cfb6a4711`. The generalized instructions are adapted for arbitrary software and research projects. This repository is independent of the source pipeline.

No new software license has been selected for this standalone publication; do not infer a license from public visibility.
