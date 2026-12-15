# Localized Agent Identity

Agent display names are presentation metadata, not security identities. They
must not obscure the provider, model, account, or execution status.

```json
{
  "locale": "tr-TR",
  "country": "TR",
  "namingStrategy": "localized-first",
  "fallbackLocale": "en-US",
  "role": "coder"
}
```

Keep name pools separate by role: coder, reviewer, tester, designer, and
researcher. Avoid duplicate active names, culturally inappropriate names,
names that imply a real person, and names that suggest sensitive identity.
Always show the technical identity alongside the display name.

```text
Display name: Ada
Role: reviewer
Provider/model: local / unavailable
Status: no-op
```
