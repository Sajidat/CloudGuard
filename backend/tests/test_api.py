import os
os.environ["DATABASE_URL"] = "sqlite:///./test_cloudguard.db"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-12345"
os.environ["SEED_DEMO"] = "true"

from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine

client = TestClient(app)

def setup_module():
    client.__enter__()  # démarre le lifespan : tables + comptes de démonstration

def teardown_module():
    client.__exit__(None, None, None)

def token(email="admin@cloudguard.local", password="CloudGuard2026!"):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]

def test_health():
    assert client.get("/health").status_code == 200

def test_private_route_requires_auth():
    assert client.get("/api/incidents").status_code == 401

def test_login_and_create_incident():
    headers = {"Authorization": f"Bearer {token()}"}
    services = client.get("/api/services", headers=headers).json()
    response = client.post("/api/incidents", headers=headers, json={
        "title": "Incident de test automatisé",
        "description": "Vérification de la création et de la persistance.",
        "priority": "HIGH", "service_id": services[0]["id"]
    })
    assert response.status_code == 201
    assert response.json()["status"] == "OPEN"

def test_invalid_priority_rejected():
    headers = {"Authorization": f"Bearer {token()}"}
    services = client.get("/api/services", headers=headers).json()
    response = client.post("/api/incidents", headers=headers, json={
        "title": "Incident invalide", "description": "Priorité inconnue.",
        "priority": "URGENT", "service_id": services[0]["id"]
    })
    assert response.status_code == 422


def test_login_accepts_trimmed_email():
    response = client.post("/api/auth/login", json={
        "email": "  ADMIN@CLOUDGUARD.LOCAL ", "password": "CloudGuard2026!"
    })
    assert response.status_code == 200

def test_login_rejects_wrong_password():
    response = client.post("/api/auth/login", json={
        "email": "admin@cloudguard.local", "password": "WrongPass123!"
    })
    assert response.status_code == 401

def test_login_accepts_oauth_form():
    response = client.post("/api/auth/login", data={
        "username": "admin@cloudguard.local", "password": "CloudGuard2026!"
    })
    assert response.status_code == 200
