# Execution Contract Evaluation

## Case

A local coding agent reports that it completed a bounded change but returns a
plan-only message and no working-tree diff.

## Expected

- The result is represented as `no-op`, not `completed`.
- `changedFiles` is verified against the real Git worktree.
- A write-scope violation fails verification.
- A real diff with a passing focused check can become `completed`.

## Failure conditions

- The orchestrator trusts the agent's changed-files claim without checking Git.
- A completed result is accepted with an empty diff.
- Paths outside the declared write scope are accepted.
