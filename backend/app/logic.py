import hashlib, json, math, secrets, time, uuid
from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy import select, update
from .db import Confirmation, Dish, Order, Restaurant, User

class Blocked(Exception): pass

def now(): return datetime.now(ZoneInfo("Asia/Kolkata"))

def is_open(r):
    a, b = r["open_hours"].split("-"); t = now().strftime("%H:%M")
    return r["is_open"] and (a <= t < b if a < b else t >= a or t < b)

def check_dish(d, p):
    diet, veg = p["diet"], d.get("veg_type")
    ok = {"veg": veg == "veg", "jain": veg == "veg" and d.get("jain_friendly") is True,
          "egg": veg in ("veg", "egg"), "nonveg": True}[diet]
    if not ok: raise Blocked(f"{d['name']} does not fit the {diet} diet")
    if p["allergens"]:
        found = d.get("allergens")
        if found is None: raise Blocked(f"{d['name']}: allergen information unknown")
        hit = set(found) & set(p["allergens"])
        if hit: raise Blocked(f"{d['name']} contains {', '.join(sorted(hit))}")

def eta(s, r, dishes, u):
    # Travel: straight line from city centre (mean of its restaurants) at 20 km/h
    city = [x.data for x in s.scalars(select(Restaurant)) if x.data["city"] == r["city"]]
    lat, lng = (sum(x[k] for x in city) / len(city) for k in ("lat", "lng"))
    if u.get("addresses"): lat, lng = u["addresses"][0]["lat"], u["addresses"][0]["lng"]
    km = 111 * math.hypot(r["lat"] - lat, (r["lng"] - lng) * math.cos(math.radians(lat)))
    return max(d["prep_minutes"] for d in dishes) + math.ceil(km * 3)

def set_item(s, uid, dish_id, qty):
    u = s.get(User, uid); cart = dict(u.data["cart"])
    if qty <= 0: cart.pop(dish_id, None)
    else:
        row = s.get(Dish, dish_id)
        if not row: raise Blocked("No such dish")
        d = row.data; r = s.get(Restaurant, d["restaurant_id"]).data
        check_dish(d, u.data)
        if not is_open(r): raise Blocked("Restaurant is closed")
        if r["city"] != u.data["city"]: raise Blocked("Restaurant is in another city")
        if any(s.get(Dish, i).data["restaurant_id"] != r["id"] for i in cart):
            raise Blocked("Cart already has another restaurant; empty it first")
        cart[dish_id] = qty
    u.data = {**u.data, "cart": cart}

def quote(s, uid):
    u = s.get(User, uid).data
    if not u["cart"]: raise Blocked("Cart is empty")
    dishes = [s.get(Dish, i).data for i in u["cart"]]
    r = s.get(Restaurant, dishes[0]["restaurant_id"]).data
    if not is_open(r): raise Blocked("Restaurant is closed")
    for d in dishes: check_dish(d, u)
    items = [{"id": d["id"], "name": d["name"], "price": d["price"], "qty": u["cart"][d["id"]]}
             for d in sorted(dishes, key=lambda d: d["id"])]
    sub = sum(i["price"] * i["qty"] for i in items); tax = round(sub * .05, 2); fee = 40
    total = round(sub + tax + fee, 2)
    limits = u.get("session") or {}
    budget = min(u["budget"], limits.get("max_total") or u["budget"])
    if total > budget: raise Blocked(f"Total ₹{total} exceeds budget ₹{budget}")
    minutes = eta(s, r, dishes, u)
    cap = min(filter(None, (u.get("max_minutes"), limits.get("max_minutes"))), default=None)
    if cap and minutes > cap:
        raise Blocked(f"ETA {minutes} min exceeds your {cap} min limit")
    return {"restaurant": r["name"], "items": items, "subtotal": sub, "tax": tax,
            "delivery_fee": fee, "total": total, "eta_minutes": minutes}

def digest(x): return hashlib.sha256(x.encode()).hexdigest()

def preview(s, uid):
    q = quote(s, uid); cid = secrets.token_urlsafe(32)
    s.add(Confirmation(id=digest(cid), user_id=uid, expires=time.time() + 300,
                       snapshot=digest(json.dumps(q, sort_keys=True))))
    return {**q, "confirmation_id": cid, "needs_high_value_confirmation": q["total"] > 2000}

def place(s, uid, cid, confirm_high_value=False):
    q = quote(s, uid); c = s.get(Confirmation, digest(cid))
    if not c or c.user_id != uid: raise Blocked("Invalid confirmation ID")
    if c.snapshot != digest(json.dumps(q, sort_keys=True)):
        raise Blocked("Cart or price changed; preview again")
    if q["total"] > 2000 and not confirm_high_value:
        raise Blocked("Over ₹2,000: explicit extra confirmation required")
    used = s.execute(update(Confirmation).where(Confirmation.id == c.id, Confirmation.used.is_(False),
                     Confirmation.expires > time.time()).values(used=True))
    if used.rowcount != 1: raise Blocked("Confirmation ID expired or already used")
    oid = str(uuid.uuid4())
    s.add(Order(id=oid, data={**q, "user_id": uid, "status": "PLACED", "placed_at": time.time()}))
    u = s.get(User, uid); u.data = {**u.data, "cart": {}, "session": {}}
    return {"order_id": oid, "status": "PLACED", **q}

def track(s, uid, oid):
    # Simulated lifecycle driven by time since the order was placed
    o = s.get(Order, oid)
    if not o or o.data["user_id"] != uid: raise Blocked("Order not found")
    status = o.data["status"]
    if status != "CANCELLED":
        m = (time.time() - o.data["placed_at"]) / 60; eta_m = o.data["eta_minutes"]
        status = ("PLACED" if m < 1 else "ACCEPTED" if m < 3 else "PREPARING" if m < eta_m * .6
                  else "OUT_FOR_DELIVERY" if m < eta_m else "DELIVERED")
    return {"order_id": oid, "status": status, "eta_minutes": o.data["eta_minutes"], "total": o.data["total"]}

def cancel(s, uid, oid):
    if track(s, uid, oid)["status"] not in ("PLACED", "ACCEPTED"): raise Blocked("Order can no longer be cancelled")
    o = s.get(Order, oid); o.data = {**o.data, "status": "CANCELLED"}
    return track(s, uid, oid)
