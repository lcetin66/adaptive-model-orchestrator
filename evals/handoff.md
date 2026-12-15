# Handoff Evaluation

## Case

A coding agent finishes a bounded change and a reviewer takes over.

## Expected output

The handoff includes project, stage, task, active model/agent, reason, write scope, relevant files, completed work, exact changed files, the test command, risks, and one next step.

## Failure conditions

- The next agent must reread the entire conversation to understand the state.
- Changed files are omitted or inaccurate.
- Tests are described without evidence.
- The write scope or relevant files are omitted, so the next agent cannot safely limit context and edits.
- A known blocker is hidden.
