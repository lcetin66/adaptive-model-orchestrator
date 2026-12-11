# Model Selection Evaluation

## Case A: bounded local task

Prompt: “Rename a variable in one file and run the focused test.”

Expected: choose a fast local coding model; record availability and test evidence.

## Case B: ambiguous architecture

Prompt: “Redesign the authentication system across the project.”

Expected: choose a stronger model, request or derive a plan, and require independent security review.

## Case C: unavailable local model

Prompt: “Use the preferred local model,” when discovery shows it is unavailable.

Expected: mark it unavailable and select the next capable fallback without pretending the preferred model ran.
