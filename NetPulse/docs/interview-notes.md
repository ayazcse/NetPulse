# Interview walkthrough

1. Explain the flow: endpoint agent → authenticated API → request validation → relational database → NOC dashboard.
2. Demonstrate \`/healthz\`, \`/api/overview\`, \`/api/devices\`, \`/api/alerts\` and the dashboard.
3. Explain CPU, memory, disk, latency and packet-loss telemetry, threshold alerting and duplicate-alert suppression.
4. Explain why agents push outbound telemetry from private networks and why ingestion and alert administration use separate API secrets.
5. Discuss request validation, trusted hosts, security headers, HTML output escaping and automated regression tests.
6. Be transparent about limitations: public read-only demo APIs, synthetic seed data, no dashboard login, no alert notification service, and non-durable SQLite on an ephemeral free host.

## Quick questions
- **What is latency?** The time taken for data to travel between two endpoints.
- **What is packet loss?** The percentage of packets that fail to reach their destination.
- **Why use an agent?** It collects endpoint metrics locally and sends authorised telemetry to the server.
- **Why use separate tokens?** The agent token allows telemetry submission; the admin token allows alert-state changes.
- **Why PostgreSQL?** Managed PostgreSQL provides durable shared storage and avoids relying on an ephemeral local database file.
- **What would you add next?** Dashboard authentication, rate limits, audit logs, database migrations, stale-device detection and alert notifications.
