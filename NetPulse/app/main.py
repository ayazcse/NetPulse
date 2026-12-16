import os, secrets
from datetime import datetime, timezone, timedelta
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Float, DateTime, Boolean, ForeignKey, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

BASE = Path(__file__).resolve().parent
DB_URL = os.getenv('DATABASE_URL', 'sqlite:///./netpulse.db')
if DB_URL.startswith('postgres://'): DB_URL = DB_URL.replace('postgres://','postgresql://',1)
connect_args = {'check_same_thread': False} if DB_URL.startswith('sqlite') else {}
engine = create_engine(DB_URL, connect_args=connect_args, pool_pre_ping=True)
Session = sessionmaker(bind=engine, expire_on_commit=False)
class Base(DeclarativeBase): pass
class Device(Base):
    __tablename__='devices'
    id: Mapped[int]=mapped_column(primary_key=True)
    hostname: Mapped[str]=mapped_column(String(120), unique=True, index=True)
    ip_address: Mapped[str]=mapped_column(String(64), default='Unknown')
    os_name: Mapped[str]=mapped_column(String(120), default='Unknown')
    device_type: Mapped[str]=mapped_column(String(40), default='Endpoint')
    department: Mapped[str]=mapped_column(String(80), default='Unassigned')
    status: Mapped[str]=mapped_column(String(20), default='Online')
    last_seen: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
class Metric(Base):
    __tablename__='metrics'
    id: Mapped[int]=mapped_column(primary_key=True)
    device_id: Mapped[int]=mapped_column(ForeignKey('devices.id'), index=True)
    cpu: Mapped[float]=mapped_column(Float)
    memory: Mapped[float]=mapped_column(Float)
    disk: Mapped[float]=mapped_column(Float)
    latency: Mapped[float]=mapped_column(Float, default=0)
    packet_loss: Mapped[float]=mapped_column(Float, default=0)
    recorded_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
class Alert(Base):
    __tablename__='alerts'
    id: Mapped[int]=mapped_column(primary_key=True)
    hostname: Mapped[str]=mapped_column(String(120))
    severity: Mapped[str]=mapped_column(String(20))
    message: Mapped[str]=mapped_column(String(240))
    resolved: Mapped[bool]=mapped_column(Boolean, default=False)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
Base.metadata.create_all(engine)

def seed():
    with Session() as s:
        if s.scalar(select(func.count(Device.id))) == 0:
            rows=[('DEMO-WS-01','192.0.2.10','Windows 11','Workstation','Finance'),('DEMO-LT-02','192.0.2.11','Windows 11','Laptop','Operations'),('DEMO-SRV-01','192.0.2.20','Ubuntu 24.04','Server','IT'),('DEMO-NB-01','192.0.2.30','Network OS','Network device','IT'),('DEMO-WS-05','192.0.2.14','Windows 10','Workstation','HR'),('DEMO-LT-06','192.0.2.15','Windows 11','Laptop','Sales')]
            for i,(h,ip,osn,typ,dep) in enumerate(rows):
                d=Device(hostname=h,ip_address=ip,os_name=osn,device_type=typ,department=dep,status='Offline' if i==4 else 'Online'); s.add(d); s.flush()
                s.add(Metric(device_id=d.id,cpu=[32,64,18,12,94,48][i],memory=[58,71,44,30,91,62][i],disk=[66,48,72,20,83,51][i],latency=[12,28,4,2,0,18][i],packet_loss=[0,0,0,0,100,0][i]))
            s.add_all([Alert(hostname='DEMO-WS-05',severity='Critical',message='Endpoint not reporting'),Alert(hostname='DEMO-WS-05',severity='High',message='CPU utilisation above 85%'),Alert(hostname='DEMO-LT-02',severity='Medium',message='Memory utilisation elevated')]); s.commit()
seed()
app=FastAPI(title='NetPulse API',version='1.0.0',description='Network and endpoint health monitoring demonstration')
app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')
class Telemetry(BaseModel):
    hostname: str=Field(min_length=1,max_length=120)
    ip_address: str='Unknown'; os_name: str='Unknown'; device_type: str='Endpoint'; department: str='Unassigned'
    cpu: float=Field(ge=0,le=100); memory: float=Field(ge=0,le=100); disk: float=Field(ge=0,le=100)
    latency: float=Field(default=0,ge=0,le=60000); packet_loss: float=Field(default=0,ge=0,le=100)
@app.get('/',response_class=HTMLResponse)
def home(): return (BASE/'static/index.html').read_text()
@app.get('/healthz')
def health(): return {'status':'ok','service':'NetPulse'}
@app.get('/api/overview')
def overview():
    with Session() as s:
        devices=list(s.scalars(select(Device)))
        metrics=[s.scalar(select(Metric).where(Metric.device_id==d.id).order_by(Metric.recorded_at.desc()).limit(1)) for d in devices]
        active=s.scalar(select(func.count(Alert.id)).where(Alert.resolved==False)) or 0
        online=sum(d.status=='Online' for d in devices)
        vals=[m for m in metrics if m]
        return {'total_devices':len(devices),'online':online,'offline':len(devices)-online,'availability':round(online/len(devices)*100,1) if devices else 0,'active_alerts':active,'avg_latency':round(sum(m.latency for m in vals)/len(vals),1) if vals else 0,'avg_cpu':round(sum(m.cpu for m in vals)/len(vals),1) if vals else 0,'synthetic_demo_data':True}
@app.get('/api/devices')
def devices():
    with Session() as s:
        out=[]
        for d in s.scalars(select(Device).order_by(Device.hostname)):
            m=s.scalar(select(Metric).where(Metric.device_id==d.id).order_by(Metric.recorded_at.desc()).limit(1))
            out.append({'id':d.id,'hostname':d.hostname,'ip_address':d.ip_address,'os':d.os_name,'type':d.device_type,'department':d.department,'status':d.status,'cpu':m.cpu if m else None,'memory':m.memory if m else None,'disk':m.disk if m else None,'latency':m.latency if m else None,'last_seen':d.last_seen.isoformat()})
        return out
@app.get('/api/alerts')
def alerts():
    with Session() as s: return [{'id':a.id,'hostname':a.hostname,'severity':a.severity,'message':a.message,'resolved':a.resolved,'created_at':a.created_at.isoformat()} for a in s.scalars(select(Alert).order_by(Alert.created_at.desc()).limit(100))]
@app.post('/api/ingest')
def ingest(payload:Telemetry,x_agent_key:str=Header(default='')):
    token=os.getenv('NETPULSE_AGENT_TOKEN','')
    if not token or not secrets.compare_digest(x_agent_key,token): raise HTTPException(401,'Invalid agent key')
    now=datetime.now(timezone.utc)
    with Session() as s:
        d=s.scalar(select(Device).where(Device.hostname==payload.hostname))
        if not d: d=Device(hostname=payload.hostname); s.add(d)
        d.ip_address=payload.ip_address; d.os_name=payload.os_name; d.device_type=payload.device_type; d.department=payload.department; d.status='Online'; d.last_seen=now; s.flush()
        s.add(Metric(device_id=d.id,cpu=payload.cpu,memory=payload.memory,disk=payload.disk,latency=payload.latency,packet_loss=payload.packet_loss,recorded_at=now))
        checks=[(payload.cpu>85,'High','CPU utilisation above 85%'),(payload.memory>90,'High','Memory utilisation above 90%'),(payload.disk>85,'Medium','Disk utilisation above 85%'),(payload.packet_loss>5,'High','Packet loss above 5%'),(payload.latency>200,'Medium','Network latency above 200 ms')]
        for triggered,severity,msg in checks:
            if triggered and not s.scalar(select(Alert.id).where(Alert.hostname==d.hostname,Alert.message==msg,Alert.resolved==False)):
                s.add(Alert(hostname=d.hostname,severity=severity,message=msg))
        s.commit(); return {'accepted':True,'device_id':d.id,'recorded_at':now.isoformat()}
@app.post('/api/alerts/{alert_id}/resolve')
def resolve(alert_id:int):
    with Session() as s:
        a=s.get(Alert,alert_id)
        if not a: raise HTTPException(404,'Alert not found')
        a.resolved=True; s.commit(); return {'resolved':True}
