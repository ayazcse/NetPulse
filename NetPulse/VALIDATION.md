# NetPulse validation record

## Automated checks
- Python source compilation: included in GitHub Actions and the Render build.
- Pytest API/security regression suite: included in GitHub Actions and the Render build.
- Health endpoint: verifies database connectivity with \`SELECT 1\`.
- Production secrets: application startup checks the required token configuration.

The passing test count and deployment commit are recorded after the first successful hardened deployment. Do not describe the service as enterprise-ready.

## Known limitations
- Dashboard read-only APIs are public to support the portfolio demo.
- Seed records are synthetic; no dashboard login or role-based access is implemented.
- No rate limiting, audit log, migrations, alert notification delivery or metric retention policy.
- Free Render local SQLite storage may be reset on restart/redeploy; use managed PostgreSQL for durable telemetry.
- Browser end-to-end testing and a full Docker image build are separate validation tasks.
