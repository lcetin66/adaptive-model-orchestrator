# Task Complexity Reference

Score each dimension from 0 to 3:

| Dimension | 0 | 3 |
| --- | --- | --- |
| Context | One small file | Many files or external systems |
| Ambiguity | Explicit acceptance criteria | Requirements need interpretation |
| Risk | Reversible local change | Security, data, or production impact |
| Verification | Fast deterministic test | Visual, integration, or independent review needed |
| Coordination | One bounded task | Multiple agents or dependent stages |

Interpretation:

- **0–4:** fast local model is usually sufficient.
- **5–8:** capable local coding model or mid-tier hosted model.
- **9–15:** stronger model, explicit plan, and independent review.

The score is a routing aid, not a substitute for environment discovery.
