# Architecture

Endpoint (Python or PowerShell collector) → outbound authenticated HTTP(S) POST `/api/ingest` → FastAPI validation → SQLAlchemy database → dashboard APIs → NOC dashboard.

The central service never opens inbound connections to private endpoints. Agents initiate outbound connections. Demo seed records are synthetic and visibly labelled.
