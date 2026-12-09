# Production standard

This app may be used by real users on a real network. Follow these rules unless I explicitly say a task is a throwaway prototype. If a rule can't be met, stop and tell me why instead of working around it.

## Data
- Use a real database (PostgreSQL unless told otherwise). No SQLite, CSV, or JSON files as the system of record.
- Read the database connection from environment variables. Never hardcode hosts, users, or passwords.
- Put schema changes in versioned migrations.
- Never store data on the container's local disk; assume it disappears on restart.

## Identity and access
- No hardcoded users or default passwords.
- Authenticate through the organization's identity provider using OIDC or SAML [our IdP: ___]. Assume users sign in with CAC/PIV through that provider.
- Check authorization on the server for every request, not just in the UI.
- Log who did what, and when, for any action that changes data.

## Secrets
- Never put keys, tokens, passwords, or certificates in code, config files, or git.
- Read secrets from environment variables or mounted files injected at runtime.
- Add a `.env.example` with placeholder values, and make sure `.env` is in `.gitignore`.

## Dependencies and supply chain
- Use as few dependencies as possible. Before adding one, say why it's needed.
- Pin exact versions and commit the lockfile.
- Use a minimal, hardened base image [approved image source: ___].
- Run the container as a non-root user with a read-only root filesystem where possible.
- Don't download anything at runtime. Everything the app needs ships in the image.

## Operations
- Expose `/healthz` (liveness) and `/readyz` (readiness) endpoints.
- Write structured logs (JSON) to stdout. Never log secrets or personal data.
- Configure everything through environment variables and document each one in the README.
- Handle shutdown signals cleanly.
- Assume more than one copy of the app runs at a time: no in-memory sessions or local file state.

## Security
- Validate and sanitize every input. Use parameterized queries only.
- Serve over TLS and set standard security headers.
- Use only FIPS-approved crypto algorithms where the environment requires it [FIPS required: yes/no].
- Assume the app may run disconnected from the internet: no CDN fonts or scripts, and no calls to external APIs unless I approve them.

## Testing and delivery
- Write tests for the core logic and run them before saying a task is done.
- Provide a Dockerfile and a deployment manifest or Helm chart.
- Keep the README current: what the app does, how to run it, every configuration value.

## When you finish a task
Summarize what you changed, anything from this standard you could not meet, and anything I need to decide.
