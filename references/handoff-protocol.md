# Handoff Protocol

Use this format whenever the active model or agent changes:

```text
PROJECT:
STAGE:
TASK:
ACTIVE MODEL/AGENT:
REASON:
COMPLETED:
CHANGED FILES:
TESTS:
RISKS/BLOCKERS:
NEXT STEP:
```

## Rules

- Keep the summary short enough to reload cheaply.
- List exact changed files, not only directories.
- Separate verified facts from assumptions.
- Include the next single action.
- Never make the next agent reconstruct completed work from the entire chat if the summary is sufficient.
