from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app

client = TestClient(app)


class BrokenSession:
    def execute(self, *args, **kwargs):
        raise RuntimeError("database down")


def test_health_ok_when_database_up():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_degraded_when_database_down():
    app.dependency_overrides[get_db] = lambda: BrokenSession()
    try:
        response = client.get("/api/v1/health")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "unavailable"}
