from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_health(): assert client.get('/healthz').json()['status']=='ok'
def test_dashboard():
    r=client.get('/api/overview'); assert r.status_code==200 and r.json()['total_devices']>=1
def test_devices(): assert len(client.get('/api/devices').json())>=1
def test_ingest_requires_token(): assert client.post('/api/ingest',json={'hostname':'x','cpu':1,'memory':2,'disk':3}).status_code==401
