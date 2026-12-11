# Security and Risk Reference

Use a stronger model and independent verification for:

- Authentication, authorization, and session handling
- Secrets, credentials, and personal data
- Payments or financial calculations
- Database migrations, deletion, or irreversible transformations
- Production deployment and infrastructure changes

Do not expose secrets to local or hosted models unnecessarily. Redact credentials from handoffs, logs, screenshots, and evaluation fixtures. A cheaper model may assist with bounded, non-sensitive checks, but the primary agent owns the final decision.
