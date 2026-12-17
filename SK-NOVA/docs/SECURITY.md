# Security notes
- Passwords use salted PBKDF2-HMAC-SHA256.
- Session tokens and API keys are stored as SHA-256 digests; API keys are shown once.
- Set `AUTH_REQUIRED=true` before exposing chat to external API users.
- `.env`, model weights and private datasets are excluded from Git.
- Rate limits, email verification, password reset, MFA, billing and audit logs are not yet implemented.
- Use HTTPS, managed secrets, backups and a security review before public launch.
- Use only datasets with documented permission/licensing. Do not train on private chats without explicit informed consent.
