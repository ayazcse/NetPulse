# Interview walkthrough

1. Explain the flow: endpoint agent → authenticated API → relational database → dashboard.
2. Show `/api/overview`, `/api/devices`, `/api/alerts` and `/healthz`.
3. Explain CPU, memory and disk telemetry; threshold-based alert deduplication; and why agents push outbound data from private networks.
4. Discuss limitations: demo records are synthetic, no dashboard login, and cloud SQLite is not durable.

## Quick questions
- **What is latency?** The time taken for data to travel between two endpoints.
- **What is packet loss?** The percentage of packets that fail to reach their destination.
- **Why use an agent?** It collects endpoint metrics locally and sends only authorised telemetry to the server.
- **Why use an API token?** It prevents unauthenticated devices from submitting telemetry.
- **Why PostgreSQL in production?** It provides durable shared storage and better operational characteristics than ephemeral local SQLite.
