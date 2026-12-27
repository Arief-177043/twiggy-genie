import os, tempfile
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tempfile.mkdtemp()}/t.db"

import pytest

@pytest.fixture(scope="session")
def live():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app, base_url="http://localhost:8000") as c: yield c
