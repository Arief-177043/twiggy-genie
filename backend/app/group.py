"""Group orders: a short-lived link lets friends add dishes to the host's cart, never view or place it."""
import time
import jwt
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from . import logic
from .db import Dish, Restaurant, Session, User

class Start(BaseModel): restaurant_id: str
class Add(BaseModel): dish_id: str

def router(secret, user):
    r = APIRouter(prefix="/api/group")

    def read(s, t):
        try: c = jwt.decode(t, secret, ["HS256"], audience="group")  # the audience stops it working as a login token
        except jwt.PyJWTError: raise HTTPException(401, "This link has expired")
        u = s.get(User, c["host"])
        if not u or u.data.get("ver", 0) != c["ver"]: raise HTTPException(401, "This link has expired")
        return c, u

    @r.post("")
    def start(x: Start, uid=Depends(user)):
        with Session() as s:
            if not s.get(Restaurant, x.restaurant_id): raise HTTPException(404, "Not found")
            claims = {"aud": "group", "host": uid, "rid": x.restaurant_id, "ver": s.get(User, uid).data.get("ver", 0), "exp": time.time() + 3600}
        return {"token": jwt.encode(claims, secret, "HS256")}

    @r.get("/{t}")
    def view(t: str):
        with Session() as s:
            c, u = read(s, t); dishes = []
            for row in s.scalars(select(Dish)):
                d = row.data
                if d["restaurant_id"] != c["rid"]: continue
                try: logic.check_dish(d, u.data)
                except logic.Blocked: continue
                dishes.append({**{k: d[k] for k in ("id", "name", "price", "veg_type", "allergens")}, "in_cart": u.data["cart"].get(d["id"], 0)})
            return {"restaurant": s.get(Restaurant, c["rid"]).data["name"], "dishes": dishes}

    @r.post("/{t}/items")
    def add(t: str, x: Add):
        with Session.begin() as s:
            c, u = read(s, t); d = s.get(Dish, x.dish_id)
            if not d or d.data["restaurant_id"] != c["rid"]: raise HTTPException(404, "Not on this menu")
            have = u.data["cart"].get(x.dish_id, 0)
            logic.set_item(s, c["host"], x.dish_id, min(have + 1, 20))
        return {"in_cart": min(have + 1, 20)}
    return r
