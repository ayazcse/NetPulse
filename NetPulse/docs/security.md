# Security and operating boundaries

## Implemented controls
- Agent telemetry ingestion requires \`NETPULSE_AGENT_TOKEN\`; comparisons use constant-time secret comparison.
- Alert resolution requires a separate \`NETPULSE_ADMIN_TOKEN\`; requests without a valid admin key are rejected.
- Production startup fails closed if either required token is missing or shorter than 32 characters.
- Pydantic rejects unexpected fields, oversized metadata, invalid hostnames, non-finite metrics and values outside documented telemetry ranges.
- Trusted-host validation and browser security headers are enabled for production.
- Dashboard values originating from devices and alerts are escaped before being written to HTML.
- Production API documentation endpoints are disabled; API responses use \`Cache-Control: no-store\`.

## Public demo boundary
The portfolio dashboard's read-only inventory, overview and alert endpoints remain public so visitors can inspect the synthetic demonstration. Do not send sensitive real hostnames, internal IP addresses or production telemetry to this public service. The admin token must never be placed in source code or distributed to endpoint users.

## Operational requirements before organisational use
Add dashboard authentication and role-based access, rate limiting, audit logging, secret rotation, database migrations, retention/cleanup, alert notifications and managed persistent PostgreSQL. Use HTTPS for all remote agent traffic. Only deploy agents to devices for which explicit monitoring authorisation exists.

NetPulse does not provide remote shell access, credential collection, packet-payload capture, network scanning or destructive endpoint actions.
