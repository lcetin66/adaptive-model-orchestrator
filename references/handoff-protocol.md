# Handoff Protocol

Use this format whenever the active model or agent changes:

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

## Rules

- Keep the summary short enough to reload cheaply.
- List exact changed files, not only directories.
- State the write scope before implementation and keep it disjoint from other agents.
- Include only relevant files; do not resend the entire conversation by default.
- Separate verified facts from assumptions.
- Include the exact test command or state that no test was run.
- Include the next single action.
- Never make the next agent reconstruct completed work from the entire chat if the summary is sufficient.
