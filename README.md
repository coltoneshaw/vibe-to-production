# Vibe coded to production

Companion repo for the "From vibe coded to production" segment of the Vibe Coding and Agentic Development workshop (Charleston, December 9, 2026).

- `AGENTS.md`: a production standard for your coding agent. Codex reads `AGENTS.md`, Claude Code reads `CLAUDE.md`, Gemini CLI reads `GEMINI.md`. Copy it into your repo and edit the bracketed parts.
- `demo-day` branch: the dashboard as first built in 20 minutes (SQLite, hardcoded login, key in code, runs as root).
- `production` branch: the same dashboard after giving the agent `AGENTS.md` (Postgres via env, secrets injected, migrations, health probes, JSON logs, non-root image).
- `deploy/`: the Kubernetes manifests and the Palette add-on profile (Terraform) used in the demo.

All ship names and readiness figures are synthetic.
