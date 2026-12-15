# Provider Credentials and Trust Boundaries

The skill must work in a keys-free mode. Model routing, local inspection,
mock-provider tests, and dry runs must not require a hosted-provider secret.

## Credential rules

- Never put API keys in the repository, handoff, prompt, model context, logs,
  screenshots, or commit messages.
- Prefer an operating-system keychain, secret manager, or environment variable
  supplied by the host runtime.
- Store only a provider name, credential profile name, and redacted probe result
  in the routing record.
- Do not silently use a credential found in the environment. The user must
  explicitly enable that provider profile.
- Do not create, rotate, raise, or delete keys without an explicit user action.

## Trust sequence

1. Show the provider, model, data destination, estimated cost, and fallback.
2. Run a read-only credential/capability probe when supported.
3. Ask for consent before sending project content or making a billable call.
4. Apply the user's task budget and provider policy.
5. Record the provider, model, consent decision, and redacted outcome.

If the host cannot prove where a secret or prompt will go, stop and report the
boundary instead of claiming the provider is safe.
