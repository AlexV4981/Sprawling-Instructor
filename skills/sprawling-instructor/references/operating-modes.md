# Operating modes

Select a mode and role assignments in the project contract before work. This is an operating protocol, not an agent scheduler. The same graph and incident store are used in both modes. No solution history is loaded for normal code navigation.

## Mode A — one agent, one human

| Role | Responsibilities |
|---|---|
| Human director | Defines requirements, priorities, approved scope, budget and subjective or irreversible decision gates; accepts final work |
| Agent | Graphs/navigates project, implements, tests, records actual incidents and verified outcomes, reports failures and asks for necessary decisions |

Agent works independently within authorized boundaries. Human reviews at meaningful gates, not each routine call. On ambiguity, budget exhaustion or conflicting evidence, stop the affected issue and give a concise evidence-based decision request.

## Mode B — two agents, no human in the routine loop

Assign explicit distinct identities before starting. Either provider/model can perform either role.

| Role | Responsibilities |
|---|---|
| Implementer | Owns implementation, focused tests, actual incident observation, root-cause hypotheses, repair attempts, and candidate commits |
| Independent verifier | Owns acceptance criteria, independent test evidence, regression checks, issue resolution review, and gate verdict; does not silently repair the implementer's candidate |

A caller supplies the initial authorized scope, requirements, attempt limits, stop policy and permitted actions. Agents may work autonomously within these constraints without waiting for a human during routine execution. A verifier pass authorizes progression only where the contract delegates that gate; it cannot grant extra budget, waive requirements or substitute for an explicitly required human judgment. For subjective gates lacking a defined proxy, mark unvalidated rather than fabricate a pass.

## Handoff

1. Implementer reserves the attempt and works in its assigned workspace. Finish the attempt with immutable evidence and a candidate revision.
2. Provide only issue ID, graph node IDs, candidate revision, relevant requirements, test evidence, remaining budget and next gate. Verifier retrieves targeted context and independently executes checks.
3. Verifier returns PASS / FAIL / BLOCKED with evidence. FAIL goes back to implementer under the same issue budget; no new aliases to avoid limits. If disagreement cannot be resolved within the authorized limits, stop the affected work. No recursive debate loops.
4. On PASS, record a verified issue resolution if relevant, checkpoint, then move to next task. Agents may switch roles at an explicit logged handoff, but must not approve their own implementation.

Use one canonical budget journal and issue database for the same run. The existing journal allows only one pending reservation at once; serialize experiments. Read-only review can be parallel if it cannot affect the active workspace and the orchestrator preserves evidence identity. No assumption of concurrent live edits or independent copies of shared state.

## Minimum contract

Project ID; scope; graph path and freshness policy; canonical state paths; mode and identities; role ownership; run/stage/issue budgets; protected requirements; tests and acceptance; authorized decisions; stop/escalation policy; handoff format; final deliverable. No background agent is started by this skill.
