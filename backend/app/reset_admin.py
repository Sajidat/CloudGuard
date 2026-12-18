"""Reset the local demo administrator password without deleting application data."""
import os
from .database import Base, engine, SessionLocal
from .models import User, Role
from .security import hash_password

DEFAULT_EMAIL = "admin@cloudguard.local"
DEFAULT_PASSWORD = os.getenv("ADMIN_BOOTSTRAP_PASSWORD", "CloudGuard2026!")

def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == DEFAULT_EMAIL).first()
        if user is None:
            user = User(name="Administrateur", email=DEFAULT_EMAIL,
                        password_hash=hash_password(DEFAULT_PASSWORD), role=Role.ADMIN)
            db.add(user)
        else:
            user.password_hash = hash_password(DEFAULT_PASSWORD)
            user.role = Role.ADMIN
            user.active = True
        db.commit()
    print(f"Mot de passe administrateur réinitialisé pour {DEFAULT_EMAIL}")

if __name__ == "__main__":
    main()
