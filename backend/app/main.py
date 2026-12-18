import os
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc
from .database import Base, engine, get_db, SessionLocal
from .models import User, Service, Incident, IncidentHistory, Role, Status, Priority
from .schemas import (LoginIn, TokenOut, UserOut, ServiceOut, IncidentCreate,
                      IncidentUpdate, IncidentOut, HistoryOut)
from .security import verify_password, create_token, current_user, require_roles
from .seed import seed_demo

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if os.getenv("SEED_DEMO", "true").lower() == "true":
        with SessionLocal() as db:
            seed_demo(db)
    yield

app = FastAPI(title="CloudGuard API", version="1.0.0", description="API de gestion sécurisée des incidents", lifespan=lifespan)
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PATCH", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])

@app.get("/")
def root():
    return {"name": "CloudGuard API", "docs": "/docs", "health": "/health"}

@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(__import__("sqlalchemy").text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")

@app.post("/api/auth/login", response_model=TokenOut)
async def login(request: Request, db: Session = Depends(get_db)):
    """Accept JSON (frontend) and OAuth2 form payloads (Swagger / integrations)."""
    try:
        content_type = request.headers.get("content-type", "").lower()
        if "application/json" in content_type:
            payload = await request.json()
        elif "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
            form = await request.form()
            payload = {"email": form.get("email") or form.get("username"),
                       "password": form.get("password")}
        else:
            raise HTTPException(status_code=415, detail="Format attendu : JSON ou formulaire OAuth2")
        data = LoginIn.model_validate(payload)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Données de connexion invalides : email et mot de passe requis")

    user = db.query(User).filter(User.email == str(data.email).lower()).first()
    if not user or not user.active or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect")
    return {"access_token": create_token(user), "token_type": "bearer"}

@app.get("/api/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user

@app.get("/api/users", response_model=list[UserOut])
def users(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(User).filter(User.active == True).order_by(User.name).all()

@app.get("/api/services", response_model=list[ServiceOut])
def services(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(Service).order_by(Service.name).all()

def as_incident(i: Incident):
    return IncidentOut(id=i.id, title=i.title, description=i.description, priority=i.priority,
        status=i.status, service_id=i.service_id, service_name=i.service.name,
        created_by=i.created_by, creator_name=i.creator.name, assigned_to=i.assigned_to,
        assignee_name=i.assignee.name if i.assignee else None,
        created_at=i.created_at, updated_at=i.updated_at)

@app.get("/api/incidents", response_model=list[IncidentOut])
def list_incidents(status_filter: Status | None = Query(default=None, alias="status"),
                   priority: Priority | None = None, search: str | None = None,
                   offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200),
                   db: Session = Depends(get_db), user: User = Depends(current_user)):
    q = db.query(Incident)
    if status_filter: q = q.filter(Incident.status == status_filter)
    if priority: q = q.filter(Incident.priority == priority)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(Incident.title.ilike(term), Incident.description.ilike(term)))
    return [as_incident(i) for i in q.order_by(desc(Incident.created_at)).offset(offset).limit(limit).all()]

@app.post("/api/incidents", response_model=IncidentOut, status_code=201)
def create_incident(data: IncidentCreate, db: Session = Depends(get_db),
                    user: User = Depends(current_user)):
    service = db.get(Service, data.service_id)
    if not service:
        raise HTTPException(status_code=404, detail="Service introuvable")
    assignee = None
    if data.assigned_to:
        if user.role != Role.ADMIN:
            raise HTTPException(status_code=403, detail="Seul un administrateur peut affecter un incident")
        assignee = db.get(User, data.assigned_to)
        if not assignee or assignee.role != Role.TECHNICIAN:
            raise HTTPException(status_code=400, detail="Technicien invalide")
    incident = Incident(title=data.title.strip(), description=data.description.strip(),
        priority=data.priority, status=Status.OPEN, service_id=service.id,
        created_by=user.id, assigned_to=assignee.id if assignee else None)
    db.add(incident)
    db.flush()
    db.add(IncidentHistory(incident_id=incident.id, changed_by=user.id,
        action="CREATED", before_value=None, after_value="OPEN"))
    db.commit()
    db.refresh(incident)
    return as_incident(incident)

@app.patch("/api/incidents/{incident_id}", response_model=IncidentOut)
def update_incident(incident_id: str, data: IncidentUpdate, db: Session = Depends(get_db),
                    user: User = Depends(current_user)):
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident introuvable")
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="Aucune modification fournie")
    if user.role == Role.SUPERVISOR:
        raise HTTPException(status_code=403, detail="Le superviseur dispose d'un accès en lecture seule")
    if user.role == Role.TECHNICIAN:
        if incident.assigned_to != user.id:
            raise HTTPException(status_code=403, detail="Vous ne pouvez modifier que les incidents qui vous sont affectés")
        if "assigned_to" in changes:
            raise HTTPException(status_code=403, detail="Seul un administrateur peut réaffecter un incident")
    if "assigned_to" in changes and user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="Permission insuffisante pour affecter")
    if changes.get("assigned_to"):
        target = db.get(User, changes["assigned_to"])
        if not target or target.role != Role.TECHNICIAN:
            raise HTTPException(status_code=400, detail="Technicien invalide")
    for field, new_value in changes.items():
        old_value = getattr(incident, field)
        if old_value == new_value:
            continue
        old_display = old_value.value if hasattr(old_value, "value") else old_value
        new_display = new_value.value if hasattr(new_value, "value") else new_value
        db.add(IncidentHistory(incident_id=incident.id, changed_by=user.id,
            action=field.upper(), before_value=str(old_display) if old_display is not None else None,
            after_value=str(new_display) if new_display is not None else None))
        setattr(incident, field, new_value)
        if field == "status" and new_value == Status.RESOLVED:
            incident.resolved_at = datetime.now(timezone.utc)
        elif field == "status" and new_value != Status.RESOLVED:
            incident.resolved_at = None
    incident.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(incident)
    return as_incident(incident)

@app.get("/api/incidents/{incident_id}/history", response_model=list[HistoryOut])
def history(incident_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if not db.get(Incident, incident_id):
        raise HTTPException(status_code=404, detail="Incident introuvable")
    rows = db.query(IncidentHistory).filter(IncidentHistory.incident_id == incident_id).order_by(IncidentHistory.created_at).all()
    return [HistoryOut(id=h.id, action=h.action, before_value=h.before_value,
        after_value=h.after_value, created_at=h.created_at, actor_name=h.actor.name) for h in rows]

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    total = db.query(Incident).count()
    return {"total": total,
            "open": db.query(Incident).filter(Incident.status == Status.OPEN).count(),
            "in_progress": db.query(Incident).filter(Incident.status == Status.IN_PROGRESS).count(),
            "resolved": db.query(Incident).filter(Incident.status == Status.RESOLVED).count(),
            "critical": db.query(Incident).filter(Incident.priority == Priority.CRITICAL).count()}
