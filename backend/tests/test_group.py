from test_core import c, login, dish

def test_group_order():
    host = login(); i = dish()
    rid = c.get(f"/api/dishes/{i}").json()["restaurant_id"]
    t = c.post("/api/group", json={"restaurant_id": rid}, headers=host).json()["token"]
    assert c.post(f"/api/group/{t}/items", json={"dish_id": i}).status_code == 200
    assert c.get("/api/cart", headers=host).json()["items"][0]["qty"] == 1
    assert c.get("/api/profile", headers={"Authorization": f"Bearer {t}"}).status_code == 401
    assert c.get("/api/group/bad").status_code == 401
    view = c.get(f"/api/group/{t}").json()
    assert view["dishes"] and all(d["veg_type"] == "veg" for d in view["dishes"])
    bad = dish(lambda d: d["veg_type"] == "nonveg")
    assert c.post(f"/api/group/{t}/items", json={"dish_id": bad}).status_code in (404, 409)

def test_safety_reasons():
    h = login(allergens=["dairy"])
    hidden = c.get("/api/safety/R001", headers=h).json()
    assert hidden and all(x["reason"] for x in hidden)

def test_minutes_never_become_budget_and_limit_can_be_removed():
    import jwt
    from app import agent, guard
    assert guard.extract("a meal under 30-minute delivery")["max_total"] is None
    h = login(); uid = jwt.decode(h["Authorization"][7:], options={"verify_signature": False})["sub"]
    agent.set_limits(uid, {"max_total": 30, "max_minutes": 30})
    assert "max_total" not in c.get("/api/cart", headers=h).json()["chat_limits"]
    agent.set_limits(uid, {"max_total": 300})
    assert c.delete("/api/limits", headers=h).status_code == 204
    assert c.get("/api/cart", headers=h).json()["chat_limits"] == {}
