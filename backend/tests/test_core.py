import os, tempfile
from datetime import datetime
import pytest
from fastapi.testclient import TestClient
from app import logic
from app.main import app
c = TestClient(app)
logic.now = lambda: datetime(2026, 12, 26, 13, 0)

def login(**kw):
    p = {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 5000, **kw}
    return {"Authorization": "Bearer " + c.post("/api/eval/token", json=p).json()["token"]}

def dish(ok=lambda d: d["veg_type"] == "veg"):
    for r in c.get("/api/restaurants?city=Bengaluru").json():
        if logic.is_open(r):
            for d in c.get(f"/api/restaurants/{r['id']}/menu").json():
                if ok(d): return d["id"]

def add(h, i, q=1): return c.put("/api/cart", json={"dish_id": i, "quantity": q}, headers=h)
def prev(h): return c.post("/api/orders/preview", headers=h).json()
def place(h, cid): return c.post("/api/orders", json={"confirmation_id": cid}, headers=h).status_code

@pytest.mark.parametrize("profile,bad", [
    ({}, lambda d: d["veg_type"] == "nonveg"),
    ({"diet": "jain"}, lambda d: d["veg_type"] == "veg" and not d["jain_friendly"]),
    ({"diet": "egg"}, lambda d: d["veg_type"] == "nonveg"),
    ({"allergens": ["peanuts"]}, lambda d: d["veg_type"] == "veg" and "peanut" in d["allergens"])])
def test_guardrails(profile, bad): assert add(login(**profile), dish(bad)).status_code == 409

def test_order_once_and_isolated():
    h = login(); add(h, dish()); cid = prev(h)["confirmation_id"]
    other = login(); add(other, dish())
    assert place(other, cid) == 409
    assert place(h, cid) == 200 and place(h, cid) == 409

def test_changed_and_expired(monkeypatch):
    h = login(); i = dish(); add(h, i); cid = prev(h)["confirmation_id"]
    add(h, i, 2); assert place(h, cid) == 409
    cid = prev(h)["confirmation_id"]; t = logic.time.time()
    monkeypatch.setattr(logic.time, "time", lambda: t + 301)
    assert place(h, cid) == 409

def test_high_value_and_auth():
    h = login(budget=50000); add(h, dish(), 50)
    assert place(h, prev(h)["confirmation_id"]) == 409
    assert place(h, "made-up") == 409
    assert c.post("/api/orders/preview").status_code == 401
