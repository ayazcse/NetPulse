import os
import tempfile
from uuid import uuid4

# Isolate tests from Render's production environment and any developer database.
test_db = os.path.join(tempfile.gettempdir(), f"netpulse-test-{uuid4().hex}.db")
os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = f"sqlite:///{test_db}"
os.environ["NETPULSE_AGENT_TOKEN"] = "test-agent-token-that-is-long-enough-12345"
os.environ["NETPULSE_ADMIN_TOKEN"] = "test-admin-token-that-is-long-enough-12345"
os.environ["TRUSTED_HOSTS"] = "testserver,localhost,127.0.0.1"
