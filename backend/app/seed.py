from sqlalchemy.orm import Session
from .models import User, Service, Role, Incident, Priority, Status
from .security import hash_password


def seed_demo(db: Session) -> None:
    """Create missing demo records without overwriting existing user credentials."""
    users = {u.email: u for u in db.query(User).all()}
    admin = users.get("admin@cloudguard.local")
    if admin is None:
        admin = User(
            name="Administrateur",
            email="admin@cloudguard.local",
            password_hash=hash_password("CloudGuard2026!"),
            role=Role.ADMIN,
        )
        db.add(admin)

    tech = users.get("tech@cloudguard.local")
    if tech is None:
        tech = User(
            name="Technicien Démo", email="tech@cloudguard.local",
            password_hash=hash_password("Tech123!"), role=Role.TECHNICIAN,
        )
        db.add(tech)

    supervisor = users.get("supervisor@cloudguard.local")
    if supervisor is None:
        supervisor = User(
            name="Superviseur", email="supervisor@cloudguard.local",
            password_hash=hash_password("Super123!"), role=Role.SUPERVISOR,
        )
        db.add(supervisor)

    service_names = {s.name for s in db.query(Service).all()}
    services = [
        Service(name="Infrastructure", description="Serveurs, réseau et virtualisation"),
        Service(name="Applications", description="Applications métier et API"),
        Service(name="Cybersécurité", description="Sécurité opérationnelle et alertes"),
    ]
    new_services = [s for s in services if s.name not in service_names]
    db.add_all(new_services)
    db.flush()

    # Keep demo incidents only on a fresh database; never duplicate them on restart.
    if db.query(Incident).count() == 0:
        service_by_name = {s.name: s for s in db.query(Service).all()}
        db.add_all([
            Incident(
                title="Indisponibilité du serveur applicatif",
                description="Le serveur applicatif de démonstration ne répond plus.",
                priority=Priority.CRITICAL, status=Status.IN_PROGRESS,
                service_id=service_by_name["Infrastructure"].id,
                created_by=admin.id, assigned_to=tech.id,
            ),
            Incident(
                title="Erreur de connexion à l'application",
                description="Plusieurs utilisateurs signalent un échec de connexion.",
                priority=Priority.HIGH, status=Status.OPEN,
                service_id=service_by_name["Applications"].id,
                created_by=supervisor.id,
            ),
        ])
    db.commit()
