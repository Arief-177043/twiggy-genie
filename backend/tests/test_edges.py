from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import pytest
from app import logic
from test_core import c, login, dish, add, prev, place

def test_closed_restaurant(monkeypatch):
    h = login(); i = dish()
    monkeypatch.setattr(logic, "now", lambda: datetime(2026, 12, 26, 5, 0))
    assert add(h, i).status_code == 409

def test_multiple_and_unknown_allergens():
    p = {"diet": "veg", "allergens": ["peanut", "dairy"]}
    base = {"name": "x", "veg_type": "veg"}
    for found in (["dairy"], ["peanut", "soy"], None):
        with pytest.raises(logic.Blocked): logic.check_dish({**base, "allergens": found}, p)
    logic.check_dish({**base, "allergens": ["soy"]}, p)

def test_concurrent_place():
    h = login(); add(h, dish()); cid = prev(h)["confirmation_id"]
    def attempt(_):
        try: return place(h, cid)
        except Exception as e: return type(e).__name__
    with ThreadPoolExecutor(5) as pool: results = list(pool.map(attempt, range(5)))
    assert results.count(200) == 1, results
    assert len(c.get("/api/orders", headers=h).json()) == 1

def test_filters():
    r = c.get("/api/restaurants?city=Pune&max_eta=30&max_price_band=2").json()
    assert all(x["min_eta"] <= 30 and x["price_band"] <= 2 for x in r)
    m = c.get("/api/restaurants/R001/menu?diet=jain&max_spice=2").json()
    assert all(d["jain_friendly"] and d["spice_level"] <= 2 for d in m)
