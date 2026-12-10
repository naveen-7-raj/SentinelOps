# Security Policy

## Supported Versions
- `main` branch (`0.1.0-rc1` — pre-release).

## Reporting a Vulnerability
Please open a GitHub issue without including secrets, tokens, or private data, or contact the repository owner directly via GitHub.

## Security Limitations
- Designed for **local, single-user** execution (`127.0.0.1`).
- No built-in API authentication, TLS, or rate-limiting.
- All remediation actions are **simulated** and require explicit human approval (`requires_human_approval=True`); no OS commands are executed.
