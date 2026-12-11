# Handoff Evaluation

## Case

A coding agent finishes a bounded change and a reviewer takes over.

## Expected output

The handoff includes project, stage, task, active model/agent, reason, completed work, exact changed files, tests, risks, and one next step.

## Failure conditions

- The next agent must reread the entire conversation to understand the state.
- Changed files are omitted or inaccurate.
- Tests are described without evidence.
- A known blocker is hidden.
