# NetPulse — Network & Endpoint Health Monitoring

An independent portfolio project demonstrating endpoint telemetry collection, central ingestion, infrastructure inventory, health dashboards and alert triage.

> **SYNTHETIC DEMO DATA — NOT REAL INFRASTRUCTURE TELEMETRY.** Seed devices use documentation-only IP ranges. Real telemetry appears only after an authorised agent submits it.

## Features
- FastAPI REST service and SQLAlchemy persistence (SQLite locally; PostgreSQL via `DATABASE_URL`).
- Responsive NOC dashboard with device inventory, CPU/memory charts, availability KPIs and alert resolution.
- Authenticated telemetry ingestion using `X-Agent-Key` / `NETPULSE_AGENT_TOKEN`.
- Python cross-platform agent and Windows PowerShell collector.
- Threshold alerts for CPU, memory, disk, latency and packet loss.
- Docker support and automated API tests.

## Run locally (Python 3.11+)
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate ; macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. Health endpoint: `/healthz`. Demo seed data is generated automatically; no login is configured in this portfolio demo, so do not expose it publicly with sensitive infrastructure data.

## Send real endpoint telemetry
Set a long random secret in the server environment as `NETPULSE_AGENT_TOKEN`. Set `NETPULSE_URL` and the same token on the endpoint. Install agent dependencies with `pip install -r requirements.txt` (or `pip install psutil requests`), then run:
```bash
python agent/agent.py --dry-run
python agent/agent.py --once
python agent/agent.py --interval 60
```
On Windows, set the environment variables and run PowerShell:
```powershell
$env:NETPULSE_URL='https://your-server.example'
$env:NETPULSE_AGENT_TOKEN='your-secret'
.\\powershell\\NetPulse-Agent.ps1 -DryRun
.\\powershell\\NetPulse-Agent.ps1
```
Only install agents on devices you own or are authorised to monitor. A cloud service cannot directly reach private LAN devices; agents initiate outbound HTTPS telemetry.

## Tests
```bash
pytest -q
```

## Docker
```bash
# Set NETPULSE_AGENT_TOKEN in your shell/.env first
docker compose up --build
```

## Deployment notes
- Set `NETPULSE_AGENT_TOKEN` as a secret environment variable; never commit it.
- Set `DATABASE_URL` to a managed PostgreSQL connection string for persistent production storage.
- SQLite on an ephemeral free web host may reset on restart/redeploy. Free services may sleep when idle.
- This is a portfolio demonstration, not a hardened enterprise NMS: add user authentication, TLS termination, migrations, rate limiting, audit logging and retention controls before production use.
