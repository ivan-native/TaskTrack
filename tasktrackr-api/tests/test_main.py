from typing import Annotated
from database import SessionDep
from fastapi import Depends
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.testclient import TestClient
from main import app, health, create_user, login

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_user():
    response = client.post("/user", json={"username": "testuser", "password": "testpass"})
    assert response.status_code == 201

def test_login():
    response = client.post("/token", data={"username": "testuser", "password": "testpass"})
    assert response.status_code == 200
    assert "access_token" in response.json()

