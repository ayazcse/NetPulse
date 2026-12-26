# Architecture

Authorised endpoint (Python or PowerShell collector) → outbound authenticated HTTPS POST \`/api/ingest\` → FastAPI request validation → SQLAlchemy persistence → dashboard read APIs → NOC dashboard.

Alert triage follows a separate path: dashboard operator supplies the admin token → authenticated \`POST /api/alerts/{id}/resolve\` → alert state is updated.

The central service does not open inbound connections to private endpoints. Demo seed records use documentation-only IP ranges and are visibly labelled as synthetic.
