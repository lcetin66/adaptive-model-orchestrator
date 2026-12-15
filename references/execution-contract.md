# Execution Contract

Every delegated coding task must return a machine-readable result with this
shape:

```json
{
  "status": "completed|no-op|failed|unavailable",
  "changedFiles": ["src/example.py"],
  "tests": ["python -m pytest"],
  "risks": [],
  "nextStep": ""
}
```

## Completion rules

- `completed` requires a real change in the declared write scope.
- `no-op` is used when the agent only planned, made no change, or could not
  produce an observable patch.
- `failed` means the agent attempted the task but a required check failed.
- `unavailable` means the selected model or runtime could not execute the task.
- `changedFiles` must contain repository-relative paths and must match the
  observable working-tree change set.
- Tests must name commands that were actually run. An intended command is not
  evidence of a passing test.

The primary agent owns the final status. Agent claims are evidence to verify,
not proof of completion.

## Required verification order

1. Validate the contract shape and status.
2. Check that reported paths stay inside the write scope.
3. Compare reported paths with `git status --short` and `git diff --stat`.
4. Run the relevant test or syntax gate.
5. Record the final status, risks, and one next step.
