import json
from app import agent
from test_core import c, login, dish

def test_register_login_logout():
    body = {"email": f"{__import__('uuid').uuid4().hex}@b.com", "password": "longpassword", "profile": {"diet": "veg", "city": "Pune"}}
    assert c.post("/api/register", json=body).status_code == 201
    assert c.post("/api/login", json={**body, "password": "wrongpassword"}).status_code == 401
    h = {"Authorization": "Bearer " + c.post("/api/login", json=body).json()["token"]}
    assert c.get("/api/profile", headers=h).json()["city"] == "Pune"
    assert c.post("/api/logout", headers=h).status_code == 204
    assert c.get("/api/profile", headers=h).status_code == 401

def test_agent_uses_mcp_and_places_only_on_yes(live, monkeypatch):  # scripted model stands in for Groq
    i = dish(); steps = [("add_to_cart", {"dish_id": i, "quantity": 2}), ("preview_order", {}), ("place_order", {})]
    def fake(messages, tools):
        assert "place_order" not in [t["function"]["name"] for t in tools]
        if steps:
            n, a = steps.pop(0)
            yield {"role": "assistant", "content": "", "tool_calls": [{"id": n, "type": "function",
                   "function": {"name": n, "arguments": json.dumps(a)}}]}
        else:
            assert "confirmation_id" not in json.dumps(messages)
            yield {"role": "assistant", "content": "ok"}
    monkeypatch.setattr(agent, "llm", fake)
    monkeypatch.setattr(agent, "post", lambda t, b: live.post("/mcp", json=b, headers=agent.headers(t)).json())
    monkeypatch.setenv("GROQ_API_KEY", "x"); monkeypatch.setenv("GROQ_MODEL", "x")
    h = login()
    say = lambda m: c.post("/api/chat", json={"message": m}, headers=h).text
    orders = lambda: len(c.get("/api/orders", headers=h).json())
    out = say("two please"); assert "Reply yes" in out and "Unknown tool" in out and orders() == 0
    say("yes"); assert orders() == 1
    say("yes"); assert orders() == 1

def test_eggetarian_token():
    r = c.post("/api/eval/token", json={"diet": "eggetarian", "allergens": [], "city": "Pune", "budget": 500})
    assert r.status_code == 200

def test_vague_reply_is_not_yes():
    assert not any(agent.YES.fullmatch(m) for m in ("ok", "sure", "yes but make it one", "no", "maybe"))

def test_order_history_and_cancel():
    h = login(); c.put("/api/cart", json={"dish_id": dish(), "quantity": 1}, headers=h)
    assert c.get("/api/cart", headers=h).json()["quote"]["total"] > 0
    cid = c.post("/api/orders/preview", headers=h).json()["confirmation_id"]
    oid = c.post("/api/orders", json={"confirmation_id": cid}, headers=h).json()["order_id"]
    assert c.get("/api/orders", headers=h).json()[0]["order_id"] == oid
    assert c.post(f"/api/orders/{oid}/cancel", headers=login()).status_code == 409
    assert c.post(f"/api/orders/{oid}/cancel", headers=h).json()["status"] == "CANCELLED"
