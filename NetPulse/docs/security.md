# Security and operating boundaries

- Ingestion requires a server-side `NETPULSE_AGENT_TOKEN` and constant-time comparison.
- Keep tokens in environment secrets; rotate them if exposed.
- Only collect from explicitly authorised devices. Do not run uncontrolled scans.
- No remote shell, credential collection, packet payload capture or destructive endpoint actions are implemented.
- Demo dashboard has no end-user login; keep it private or add authentication before exposing real inventory.
- Use HTTPS, PostgreSQL, rate limiting, audit logs and a secret rotation process before production use.
