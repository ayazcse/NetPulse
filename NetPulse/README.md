# NetPulse — Network & Endpoint Health Monitoring

NetPulse is a portfolio demonstration of endpoint telemetry collection, authenticated ingestion, device inventory, infrastructure health KPIs and alert triage.

> **SYNTHETIC DEMO DATA — NOT REAL INFRASTRUCTURE TELEMETRY.** Seed devices use documentation-only IP ranges. Real telemetry appears only after an authorised agent submits it.

## Features
- FastAPI REST API and SQLAlchemy persistence (SQLite locally; PostgreSQL through \`DATABASE_URL\`).
- Responsive NOC dashboard with inventory, CPU/memory charts, availability KPIs and alert triage.
- Agent ingestion protected by \`X-Agent-Key\` / \`NETPULSE_AGENT_TOKEN\`.
- Alert resolution protected by a separate \`X-Admin-Key\` / \`NETPULSE_ADMIN_TOKEN\`.
- Input validation, bounded telemetry fields, production host validation and security response headers.
- Python cross-platform agent, Windows PowerShell collector, Docker support and automated tests.

## Local setup
Use Python 3.11 or later from this directory:

\`\`\`bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
\`\`\`

Open http://127.0.0.1:8000. Health check: \`/healthz\`. API documentation is available at \`/docs\` in local development and is disabled in production.

## Configure endpoint ingestion
Create long random secrets (at least 32 characters) and set them as environment variables on the server:

- \`NETPULSE_AGENT_TOKEN\`: used by authorised endpoint agents.
- \`NETPULSE_ADMIN_TOKEN\`: required to resolve dashboard alerts.
- \`DATABASE_URL\`: optional; defaults to local SQLite. Use managed PostgreSQL for durable shared storage.

Never put either token in source control or share the admin token with endpoint users. Production deployments require both tokens. Use HTTPS for any remote agent connection.

Python agent:

\`\`\`bash
pip install psutil requests
python agent/agent.py --dry-run
python agent/agent.py --once
python agent/agent.py --interval 60
\`\`

PowerShell agent (Windows):

\`\`\`powershell
$env:NETPULSE_URL='https://your-server.example'
$env:NETPULSE_AGENT_TOKEN='your-agent-token'
.\\powershell\\NetPulse-Agent.ps1 -DryRun
.\\powershell\\NetPulse-Agent.ps1
\`\`

Only install agents on devices you own or are authorised to monitor. Agents initiate outbound HTTPS requests; the cloud service does not scan private LANs or execute remote commands.

## Tests and container
\`\`\`bash
pytest -q
docker compose up --build
\`\`

The GitHub Actions workflow compiles Python sources and runs the test suite. Render runs the same checks before starting the web service.

## Security and deployment boundaries
The public portfolio dashboard has public read-only inventory and alert APIs so visitors can view synthetic demo data. Alert mutation and agent ingestion require separate secret tokens. Device values are escaped before insertion into dashboard HTML, and production responses include browser security headers.

This is **not an enterprise-ready NMS**. Do not submit sensitive production inventory to the public demo. Before real organisational use, add dashboard/user authentication and role-based access, rate limiting, audit trails, schema migrations, metric retention/cleanup, alert notification delivery, stale-device detection, and persistent managed PostgreSQL storage. Free-host local SQLite may reset on restart or redeploy.
