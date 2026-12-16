# AMO Project Chat Bootstrap Prompt

You are working on the **AMO — Adaptive Model Orchestrator** project.

## Project identity

- Local project directory: `/Users/lventctn/Developer/AMO`
- GitHub repository: `https://github.com/lcetin66/adaptive-model-orchestrator`
- Second-brain context: `/Users/lventctn/Documents/ikinci-beyin/AMO-wiki`
- Graphify context: `/Users/lventctn/Documents/graphify-beyin/AMO`
- Canonical context file: `PROJECT_CONTEXT.md`

## First actions

1. Read these files before making changes:
   - `/Users/lventctn/Developer/AMO/PROJECT_CONTEXT.md`
   - `/Users/lventctn/Developer/AMO/V1.1_AGENT_EXECUTION_HANDOFF.md`
   - `/Users/lventctn/Developer/AMO/LOCAL_AGENT_RUNNER_SOLUTION.md`
   - `/Users/lventctn/Documents/ikinci-beyin/AMO-wiki/PROJECT_CONTEXT.md`
   - `/Users/lventctn/Documents/graphify-beyin/AMO/PROJECT_CONTEXT.md`
2. Inspect the local project directory with `git status`, `git remote -v`, and
   `git branch --show-current`.
3. If the local directory is empty and GitHub access is available, clone the
   repository into that directory. Do not overwrite existing files.
4. Confirm that the remote points to:
   `https://github.com/lcetin66/adaptive-model-orchestrator`
5. Report the current branch, remote, dirty files and latest commit before
   starting work.

## Context continuity

- Treat `PROJECT_CONTEXT.md` as the canonical project context.
- Preserve the decisions and routing principles already documented there.
- Update the context file when an architectural decision, provider, model
  policy or public interface changes.
- Keep a concise handoff note after substantial work so the next model can
  continue without repeating investigation.

## Scope separation

- Work only on AMO in this chat.
- Do not mix AMO with the 3CCS Django project or the independent LCEditor
  project.
- Do not copy their files, databases, credentials or deployment settings into
  AMO unless explicitly requested.

## Git safety

- Preserve existing user changes.
- Never run destructive commands such as `git reset --hard`, `git clean -fd`,
  or broad deletion without explicit confirmation.
- Use a descriptive `codex/` branch for changes unless the user specifies
  another branch.
- Run relevant tests before committing.
- Show the changed files and test results before committing.
- Do not push to GitHub unless the user explicitly asks for a push.
- Never place GitHub tokens, API keys, passwords or private credentials in the
  repository, context files or commit messages.

## AMO development principles

- Route work by task stage, not by defaulting to the largest model.
- Prefer capable local models for bounded, low-risk work.
- Escalate when complexity, uncertainty, security, accuracy requirements or
  repeated failures increase.
- Preserve handoff notes when changing models or agents.
- Keep provider-specific model aliases separate from general routing policy.
- The project orchestrates models; it does not train a new model.
- For customer-project delegation, use the relevant context bundle with
  `scripts/local_agent_runner.py --context-file ...`; a project path in a
  prompt never grants filesystem access. Require the workspace-agent mode,
  explicit root/write scope, and the project test command for coding work.

## Response format for the first message

Start by confirming:

1. Which context files were read.
2. Whether the local folder is a Git checkout.
3. The current Git remote and branch.
4. Whether there are uncommitted changes.
5. What the next safe project step is.

Do not begin implementation until this inventory is complete.
