---
name: adaptive-model-orchestrator
version: 1.3.0
description: Dynamically selects the model and execution speed that best fit each task, balancing quality, context, cost, latency, and available local models. Applies to planning, research, design, coding, testing, review, and delivery, including safe model and agent handoffs.
---

# Adaptive Model Orchestrator

## Purpose

Do not automatically choose the strongest model for every project stage. Choose the fastest and lowest-cost model that can complete the task. Prefer a capable local model; move to a stronger local or hosted model when quality, context, security, or error risk requires it.

The core purpose is to select the right model and execution speed for each task while preserving quality and reducing unnecessary token usage, time, and cost. Model selection is not fixed: reassess it safely as the task, risk, and available resources change.

Remain provider-neutral. Apply the same decision logic in Codex, Claude, Gemini, Copilot, OpenRouter, Ollama, and similar environments.

## Loading the skill into an AI system

This skill is not trained into the model. The agent, IDE, or CLI that runs the model loads `SKILL.md` as instructions.

Install it with a Skills CLI when supported:

```bash
npx skills add https://github.com/lcetin66/adaptive-model-orchestrator
```

For Codex, place the folder at `~/.codex/skills/adaptive-model-orchestrator/`. For Claude, Gemini, Copilot, Cursor, or another agent, place `SKILL.md` in its skills, rules, instructions, or agent-configuration location. If folders are not supported, paste the file contents into the project instructions or the custom agent's system/instructions field.

When changing models, load the same `SKILL.md` again and pass the current task through the handoff format below. Retraining the model is not required.

## 1. Discover the environment

Before starting, discover only resources actually available:

1. List local models and runtimes such as Ollama, LM Studio, llama.cpp, local APIs, or IDE agents.
2. Learn available hosted models and quota, cost, or access constraints when possible.
3. Classify available agents and skills by task type.
4. Identify the project language, framework, context size, security level, and delivery expectations.

Never invent model availability. If a model or agent cannot be accessed, mark it unavailable and continue with the next suitable option.

Use `scripts/environment_inventory.py` to present the discovered local models,
their observed purposes, hardware-fit recommendations, and the approval-gated
routing plan. If the user selects `cloud-only`, do not route to local models;
apply the same task-role, capability, cost, quota, and verification rules to
the user-approved hosted providers.

Use `scripts/model_capabilities.py --registry-file .amo/model-capabilities.json`
to scan local models into capability categories. Add `--verify-workspace` for
coding work that may use local execution. Route from the registry rather than
asking the user to know model names; an unverified coder remains `patch-coder`
or `planning/review`, never `workspace-coder`.

For detailed provider checks, read [references/local-models.md](references/local-models.md). For provider-specific installation or loading, read [references/provider-adapters.md](references/provider-adapters.md).
For provider credentials and trust boundaries, read [references/provider-credentials.md](references/provider-credentials.md). For quota and user consent, read [references/quota-and-consent.md](references/quota-and-consent.md).
For local hardware/model fit and insufficient-capacity reporting, read [references/capacity-and-failure.md](references/capacity-and-failure.md). For localized agent identity, read [references/localized-identity.md](references/localized-identity.md).
For compact relevant handoffs, read [references/context-budgeting.md](references/context-budgeting.md) and use the context budget helper when available.

## 2. Classify the task

Label each new task as one of:

- **Discovery:** repository inspection, requirements, search, or summarization.
- **Planning:** architecture, decomposition, roadmap, or decision comparison.
- **Orchestration:** agent delegation, dependencies, and status tracking.
- **Design:** UX/UI, hierarchy, animation, or accessibility.
- **Coding:** feature work, refactoring, or integration.
- **Debugging:** logs, traces, root cause analysis, or focused fixes.
- **Testing:** unit, integration, browser, regression, or worst-case tests.
- **Review:** quality, security, performance, accessibility, or final checks.
- **Delivery:** documentation, commits, pull requests, deployment, and handoff.

## 3. Select the model

Decide in this order:

1. Use a **fast local model** for small, local, low-risk tasks with limited context.
2. Use a **local coding model** for focused implementation and tests when its context is sufficient.
3. Select the relevant tool or specialist agent for search, graphs, visual evaluation, or specialized skills.
4. Use a **stronger model** for large context, complex architecture, ambiguous bugs, multi-file changes, or high accuracy requirements.
5. Use strong review and independent verification for security, authentication, payments, data loss, production deployment, or irreversible actions.
6. Do not default to a more expensive model unless the user explicitly chooses it or the task justifies it.

Evaluate more than parameter count:

`fit + context capacity + tool access + accuracy need - latency - cost`

Prefer a local model when it passes the task’s sufficiency threshold. Do not force a task onto an insufficient local model; escalate safely.

Use the decision table in [references/model-routing.md](references/model-routing.md) when more than one capable model is available. Use [references/task-complexity.md](references/task-complexity.md) when the task’s risk or context size is unclear.

## 4. Recommended workflow

At project start, use a fast local model for discovery and the first plan, validate architecture with a stronger model or primary agent, delegate small independent coding tasks locally, and use a separate reviewer for UI, accessibility, and final quality.

During development, split work into small measurable deliverables, give each local agent one file, feature, or review responsibility, avoid concurrent edits to the same file, and verify agent output with tests and diffs.

Before changing models, create a short handoff with the goal, completed work, changed files, known issues, tests, and one next step. Give the next model only that summary and the required context; continue from the current state instead of restarting.

For multi-agent work, use the role boundaries in [agents/orchestrator.md](agents/orchestrator.md) and [agents/model-router.md](agents/model-router.md). Do not assign overlapping write scopes.

## 5. Use local agents

Prefer local models for repository exploration, small well-defined changes, tests, lint and formatting, documentation drafts, repetitive transformations, and first-pass UI, performance, or accessibility scans.

Do not use a local model alone when requirements are ambiguous and costly, architecture spans many files, code is security-critical, production data or credentials are involved, or the result cannot be verified.

If a local agent is unavailable, briefly report the error and delegate to the next suitable model. Never assume availability or secretly download a model.

For a local-agent handoff, read [references/handoff-protocol.md](references/handoff-protocol.md). For review and approval boundaries, read [agents/reviewer.md](agents/reviewer.md).

For coding tasks, require the [execution contract](references/execution-contract.md)
and verify the reported result with [scripts/verify_patch.py](scripts/verify_patch.py)
before treating the task as completed. A plan-only response is `no-op`, not
`completed`.

Use `scripts/capability_probe.py` for a read-only Ollama endpoint/model probe.
The probe must not infer filesystem or terminal access from model availability;
without a separately verified workspace runner, route the model as `proposal`.
Use `scripts/capacity_report.py` before recommending a local model and
`scripts/thread_lifecycle.py` to close every terminal agent result.

Use `scripts/local_agent_runner.py` for local tool loops. It supports native
Ollama chat and the OpenAI-compatible local protocol used by llama.cpp,
LM Studio, vLLM, LocalAI, and similar servers. Keep `proposal` as the default;
enable `workspace-agent` only with an explicit root, write scope, and primary
test command.

In v1.1.2, workspace agents receive a stricter tool-use contract. The runner
detects a missing first tool call early, adapts context and timeout defaults to
the observed model family, records safe tool-call summaries, and can optionally
validate a unified patch returned as text with `--text-patch-fallback`. That
fallback is opt-in and still requires write-scope validation, `git apply --check`,
an observable diff, and a passing primary test.

In v1.1.3, JSON-like tool syntax returned as ordinary text is classified as
`malformed-tool-call` and routed to fallback without executing anything.
Timeouts are capped by model family even when a caller requests a larger value,
and context input is bounded alongside the selected context window.

In v1.1.4, timeout and connection failures also produce usage reports with an
explicit failure status. Run `scripts/workspace_self_test.py` when a provider
must be verified for real `read_file`, `apply_patch`, and `run_test` access.
Capability listing alone never grants workspace-agent status; a failed
self-test remains `workspaceAgentVerified: false`.

In v1.1.5, provider transport differences stay behind the adapter layer.
Ollama, OpenAI-compatible servers, and LM Studio have independent message
transformations, and provider failures use stable error classes. The workspace
self-test uses a temporary generic fixture and does not depend on a project or
model name.

The OpenAI-compatible loop treats repeated identical patch calls as
idempotent, preserves a verified diff when the tool-round limit is reached, and
closes the loop only after the primary test gate. A provider adapter must not
silently reapply a successful patch.

In v1.1.6, the common loop is verified with real OpenAI-compatible Jan
traffic: authenticated `/v1` endpoint normalization, JSON-string tool
arguments, strict `read_file → apply_patch → run_test` self-tests, and rejected
patch recovery fixtures.

In v1.1.7, provider adapters and model-output formats are separate layers.
The shared registry normalizes native calls, Qwen `<tool_call>` XML text, and
JSON text into the same safe tool-call object. Use `--model-format qwen-xml` or
`--model-format json-text` only when the model emits that format; unrecognized
text is never executed as a tool. The normal scope, patch, test, and primary
review gates still apply.

In v1.1.8, malformed or missing model-format output is returned as a
structured failed/unverified result. Workspace self-tests never expose a
parser traceback and never mark a model as a workspace agent unless the
required tool chain actually succeeds.

In v1.1.9, the shared patch normalizer accepts plain unified diffs and diffs
wrapped in Markdown fences or surrounding prose. Patch normalization runs
before scope checks and `git apply --check`; a valid text diff may continue
through the same apply-and-test gate without a provider-specific adapter.

In v1.2.0, model output normalization is registry-driven and automatic by
default. Native calls, OpenAI-compatible JSON, Qwen XML, plain/fenced unified
diffs, and JSON patch values are detected and normalized into the shared tool
loop. A model that cannot produce tool calls can use `patch-text`; capability
is still proven only by `read_file → apply_patch → run_test`, and each model's
patch, apply, test, and workspace verification status is recorded separately.

In v1.3.0, local models are classified and stored in a capability registry.
Routing can select workspace-coder, patch-coder, planning/review, embedding,
or general-chat models from evidence instead of manual model names.

At task end, generate a small usage report when the host exposes provider
usage metadata. Pass `--report-file`, `--role`, and `--task-label` to a runner.
The report groups every delegated model by provider and role, records input,
output, and total tokens, and calculates cost only when both token usage and
configured per-million-token prices are known. Local token savings are marked
as an estimate: AMO cannot observe the counterfactual cloud request.

## 6. Control tokens and cost

- Narrow large files to relevant sections before sending them to a model.
- Reuse change summaries instead of repeatedly loading the same file.
- Do not use deep research or a powerful model for simple questions.
- Separate planning, implementation, and review when practical.
- Reduce long output to a file or concise summary.
- When quota or limits approach, move to a cheaper capable local model without skipping security or delivery checks.
- Change models only for a measurable reason: context, error rate, latency, quota, cost, or task risk.

## 7. Quality gates

Run a short appropriate check at each stage:

- **Coding:** syntax, lint, and relevant tests.
- **UI:** real screen, responsive layout, accessibility, and overflow.
- **Database:** migration/schema and rollback safety.
- **Security:** input, authorization, secrets, and secure connections.
- **Delivery:** diff, test result, changed files, and run instructions.

The primary agent owns these checks even when a local agent reports completion.

For coding work, the primary agent must compare the execution contract with the
actual working-tree diff. A coding result is `completed` only when the expected
write scope contains a real change and the relevant test or diff check passes.

Never spend against an unknown quota or use an unapproved external provider.
When a provider, model, quota, or local-capacity probe is unavailable, report
the concrete reason and ask whether to stop, use a local fallback, or continue
with an explicitly approved alternative.

Use `scripts/quota_probe.mjs` only when the user has explicitly configured an
approved provider credential. A missing credential or unsupported provider must
remain `unknown`; it must not trigger a billable request.

When retry or fallback escalates a task, record the trigger with
`scripts/escalation_events.py`. Store only routing evidence such as source and
target model, trigger, decision, and retry count; never store prompts, file
contents, or credentials.

Use the relevant scenarios in `evals/` to verify model routing, local-agent delegation, and handoffs. A routing decision is incomplete until the selected model, reason, fallback, and evidence are recorded.

## 8. Handoff format

For long tasks, preserve this format at every model or agent transition:

```text
PROJECT:
STAGE:
TASK:
ACTIVE MODEL/AGENT:
REASON:
WRITE_SCOPE:
RELEVANT_FILES:
COMPLETED:
CHANGED_FILES:
TEST_COMMAND:
RISKS/BLOCKERS:
NEXT STEP:
```

## 9. Stop and report

Do not let model selection block progress. If the same access error occurs twice, switch to an alternative. If no suitable model or agent exists, report only the concrete blocker, attempted options, and the decision required from the user.

Do not report every model change. Mention transitions only when they materially affect quality, time, cost, or capability.
