import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey, String, create_engine,
    func, select, text
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from starlette.middleware.trustedhost import TrustedHostMiddleware

BASE = Path(__file__).resolve().parent
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./netpulse.db").strip()
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
Session = sessionmaker(bind=engine, expire_on_commit=False)


def validate_production_secrets() -> None:
    if APP_ENV != "production":
        return
    for key in ("NETPULSE_AGENT_TOKEN", "NETPULSE_ADMIN_TOKEN"):
        value = os.getenv(key, "")
        if len(value) < 32:
            raise RuntimeError(f"{key} must be configured with at least 32 characters in production.")


validate_production_secrets()


def token_matches(provided: str, env_key: str) -> bool:
    expected = os.getenv(env_key, "")
    return bool(expected) and secrets.compare_digest(provided, expected)


class Base(DeclarativeBase):
    pass


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(primary_key=True)
    hostname: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    ip_address: Mapped[str] = mapped_column(String(64), default="Unknown")
    os_name: Mapped[str] = mapped_column(String(120), default="Unknown")
    device_type: Mapped[str] = mapped_column(String(40), default="Endpoint")
    department: Mapped[str] = mapped_column(String(80), default="Unassigned")
    status: Mapped[str] = mapped_column(String(20), default="Online")
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class Metric(Base):
    __tablename__ = "metrics"

    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    cpu: Mapped[float] = mapped_column(Float)
    memory: Mapped[float] = mapped_column(Float)
    disk: Mapped[float] = mapped_column(Float)
    latency: Mapped[float] = mapped_column(Float, default=0)
    packet_loss: Mapped[float] = mapped_column(Float, default=0)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    hostname: Mapped[str] = mapped_column(String(120))
    severity: Mapped[str] = mapped_column(String(20))
    message: Mapped[str] = mapped_column(String(240))
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


Base.metadata.create_all(engine)


def seed_demo_data() -> None:
    with Session() as session:
        if (session.scalar(select(func.count(Device.id))) or 0) != 0:
            return

        rows = [
            ("DEMO-WS-01", "192.0.2.10", "Windows 11", "Workstation", "Finance"),
            ("DEMO-LT-02", "192.0.2.11", "Windows 11", "Laptop", "Operations"),
            ("DEMO-SRV-01", "192.0.2.20", "Ubuntu 24.04", "Server", "IT"),
            ("DEMO-NB-01", "192.0.2.30", "Network OS", "Network device", "IT"),
            ("DEMO-WS-05", "192.0.2.14", "Windows 10", "Workstation", "HR"),
            ("DEMO-LT-06", "192.0.2.15", "Windows 11", "Laptop", "Sales"),
        ]
        cpu = [32, 64, 18, 12, 94, 48]
        memory = [58, 71, 44, 30, 91, 62]
        disk = [66, 48, 72, 20, 83, 51]
        latency = [12, 28, 4, 2, 0, 18]
        packet_loss = [0, 0, 0, 0, 100, 0]

        for index, (hostname, ip, os_name, device_type, department) in enumerate(rows):
            device = Device(
                hostname=hostname,
                ip_address=ip,
                os_name=os_name,
                device_type=device_type,
                department=department,
                status="Offline" if index == 4 else "Online",
            )
            session.add(device)
            session.flush()
            session.add(
                Metric(
                    device_id=device.id,
                    cpu=cpu[index],
                    memory=memory[index],
                    disk=disk[index],
                    latency=latency[index],
                    packet_loss=packet_loss[index],
                )
            )

        session.add_all(
            [
                Alert(
                    hostname="DEMO-WS-05",
                    severity="Critical",
                    message="Endpoint not reporting",
                ),
                Alert(
                    hostname="DEMO-WS-05",
                    severity="High",
                    message="CPU utilisation above 85%",
                ),
                Alert(
                    hostname="DEMO-LT-02",
                    severity="Medium",
                    message="Memory utilisation elevated",
                ),
            ]
        )
        session.commit()


seed_demo_data()

trusted_hosts = [
    value.strip()
    for value in os.getenv(
        "TRUSTED_HOSTS", "localhost,127.0.0.1,testserver"
    ).split(",")
    if value.strip()
]
if not trusted_hosts:
    raise RuntimeError("TRUSTED_HOSTS must contain at least one allowed host.")

app = FastAPI(
    title="NetPulse API",
    version="1.1.0",
    description="Network and endpoint health monitoring demonstration",
    docs_url=None if APP_ENV == "production" else "/docs",
    redoc_url=None if APP_ENV == "production" else "/redoc",
    openapi_url=None if APP_ENV == "production" else "/openapi.json",
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=trusted_hosts)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "connect-src 'self'; img-src 'self' data:; "
        "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
    )
    if APP_ENV == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


class Telemetry(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    hostname: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9._-]+$")
    ip_address: str = Field(default="Unknown", max_length=64)
    os_name: str = Field(default="Unknown", max_length=120)
    device_type: str = Field(default="Endpoint", max_length=40)
    department: str = Field(default="Unassigned", max_length=80)
    cpu: float = Field(ge=0, le=100, allow_inf_nan=False)
    memory: float = Field(ge=0, le=100, allow_inf_nan=False)
    disk: float = Field(ge=0, le=100, allow_inf_nan=False)
    latency: float = Field(default=0, ge=0, le=60000, allow_inf_nan=False)
    packet_loss: float = Field(default=0, ge=0, le=100, allow_inf_nan=False)


@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/healthz")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok", "service": "NetPulse", "database": "ok"}


@app.get("/api/overview")
def overview():
    with Session() as session:
        devices = list(session.scalars(select(Device)))
        metrics = [
            session.scalar(
                select(Metric)
                .where(Metric.device_id == device.id)
                .order_by(Metric.recorded_at.desc())
                .limit(1)
            )
            for device in devices
        ]
        active_alerts = (
            session.scalar(select(func.count(Alert.id)).where(Alert.resolved.is_(False)))
            or 0
        )
        online = sum(device.status == "Online" for device in devices)
        values = [metric for metric in metrics if metric is not None]
        return {
            "total_devices": len(devices),
            "online": online,
            "offline": len(devices) - online,
            "availability": round(online / len(devices) * 100, 1) if devices else 0,
            "active_alerts": active_alerts,
            "avg_latency": round(sum(metric.latency for metric in values) / len(values), 1)
            if values
            else 0,
            "avg_cpu": round(sum(metric.cpu for metric in values) / len(values), 1)
            if values
            else 0,
            "synthetic_demo_data": True,
        }


@app.get("/api/devices")
def devices():
    with Session() as session:
        output = []
        for device in session.scalars(select(Device).order_by(Device.hostname)):
            metric = session.scalar(
                select(Metric)
                .where(Metric.device_id == device.id)
                .order_by(Metric.recorded_at.desc())
                .limit(1)
            )
            output.append(
                {
                    "id": device.id,
                    "hostname": device.hostname,
                    "ip_address": device.ip_address,
                    "os": device.os_name,
                    "type": device.device_type,
                    "department": device.department,
                    "status": device.status,
                    "cpu": metric.cpu if metric else None,
                    "memory": metric.memory if metric else None,
                    "disk": metric.disk if metric else None,
                    "latency": metric.latency if metric else None,
                    "last_seen": device.last_seen.isoformat(),
                }
            )
        return output


@app.get("/api/alerts")
def alerts():
    with Session() as session:
        return [
            {
                "id": alert.id,
                "hostname": alert.hostname,
                "severity": alert.severity,
                "message": alert.message,
                "resolved": alert.resolved,
                "created_at": alert.created_at.isoformat(),
            }
            for alert in session.scalars(
                select(Alert).order_by(Alert.created_at.desc()).limit(100)
            )
        ]


@app.post("/api/ingest")
def ingest(
    payload: Telemetry,
    x_agent_key: str = Header(default="", alias="X-Agent-Key"),
):
    if not os.getenv("NETPULSE_AGENT_TOKEN"):
        raise HTTPException(status_code=503, detail="Agent ingestion is not configured")
    if not token_matches(x_agent_key, "NETPULSE_AGENT_TOKEN"):
        raise HTTPException(status_code=401, detail="Invalid agent key")

    now = datetime.now(timezone.utc)
    with Session() as session:
        device = session.scalar(
            select(Device).where(Device.hostname == payload.hostname)
        )
        if device is None:
            device = Device(hostname=payload.hostname)
            session.add(device)

        device.ip_address = payload.ip_address
        device.os_name = payload.os_name
        device.device_type = payload.device_type
        device.department = payload.department
        device.status = "Online"
        device.last_seen = now
        session.flush()

        session.add(
            Metric(
                device_id=device.id,
                cpu=payload.cpu,
                memory=payload.memory,
                disk=payload.disk,
                latency=payload.latency,
                packet_loss=payload.packet_loss,
                recorded_at=now,
            )
        )

        checks = [
            (payload.cpu > 85, "High", "CPU utilisation above 85%"),
            (payload.memory > 90, "High", "Memory utilisation above 90%"),
            (payload.disk > 85, "Medium", "Disk utilisation above 85%"),
            (payload.packet_loss > 5, "High", "Packet loss above 5%"),
            (payload.latency > 200, "Medium", "Network latency above 200 ms"),
        ]
        for triggered, severity, message in checks:
            existing = session.scalar(
                select(Alert.id).where(
                    Alert.hostname == device.hostname,
                    Alert.message == message,
                    Alert.resolved.is_(False),
                )
            )
            if triggered and existing is None:
                session.add(
                    Alert(hostname=device.hostname, severity=severity, message=message)
                )

        session.commit()
        return {
            "accepted": True,
            "device_id": device.id,
            "recorded_at": now.isoformat(),
        }


@app.post("/api/alerts/{alert_id}/resolve")
def resolve_alert(
    alert_id: int,
    x_admin_key: str = Header(default="", alias="X-Admin-Key"),
):
    if not os.getenv("NETPULSE_ADMIN_TOKEN"):
        raise HTTPException(status_code=503, detail="Alert administration is not configured")
    if not token_matches(x_admin_key, "NETPULSE_ADMIN_TOKEN"):
        raise HTTPException(status_code=401, detail="Invalid admin key")

    with Session() as session:
        alert = session.get(Alert, alert_id)
        if alert is None:
            raise HTTPException(status_code=404, detail="Alert not found")
        alert.resolved = True
        session.commit()
        return {"resolved": True, "alert_id": alert_id}
