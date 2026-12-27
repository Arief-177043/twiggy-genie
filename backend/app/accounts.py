import hashlib, hmac, os, secrets, uuid
import json, time
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from pydantic import BaseModel, Field
from . import agent, logic
from .db import Account, Dish, Order, Session, User

class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)

class Address(BaseModel):
    label: str
    line: str
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)

class Chat(BaseModel): message: str = Field(min_length=1, max_length=1000)

def hashed(pw, salt=None):
    salt = salt or secrets.token_bytes(16)
    return salt.hex() + ":" + hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1).hex()

def router(Profile, clean, token, user):
    r = APIRouter(prefix="/api")

    class Signup(Credentials): profile: Profile
    class Settings(Profile):
        addresses: list[Address] = []
        max_minutes: int | None = Field(None, gt=0)

    @r.post("/register", status_code=201)
    def register(x: Signup):
        uid = str(uuid.uuid4()); email = x.email.lower()
        with Session.begin() as s:
            if s.get(Account, email): raise HTTPException(409, "Email already registered")
            s.add(User(id=uid, data={**x.profile.model_dump(), "allergens": clean(x.profile.allergens), "cart": {}}))
            s.add(Account(email=email, password=hashed(x.password), user_id=uid))
        return token(uid)

    @r.post("/login")
    def login(x: Credentials):
        with Session() as s:
            a = s.get(Account, x.email.lower())
            if not a or not hmac.compare_digest(a.password, hashed(x.password, bytes.fromhex(a.password.split(":")[0]))):
                raise HTTPException(401, "Wrong email or password")
            return token(a.user_id, s.get(User, a.user_id).data.get("ver", 0))

    @r.post("/logout", status_code=204)
    def logout(uid=Depends(user)):
        with Session.begin() as s:
            u = s.get(User, uid); u.data = {**u.data, "ver": u.data.get("ver", 0) + 1}

    @r.get("/profile")
    def profile(uid=Depends(user)):
        with Session() as s:
            return {k: v for k, v in s.get(User, uid).data.items() if k not in ("cart", "history", "ver", "pending", "session")}

    @r.put("/profile")
    def save(x: Settings, uid=Depends(user)):
        with Session.begin() as s:
            u = s.get(User, uid)
            u.data = {**u.data, **x.model_dump(), "allergens": clean(x.allergens), "session": {}}
        return profile(uid)

    @r.post("/chat")
    def chat(x: Chat, uid=Depends(user), authorization: str = Header("")):
        if not (os.getenv("GROQ_API_KEY") and os.getenv("GROQ_MODEL")):
            raise HTTPException(503, "Set GROQ_API_KEY and GROQ_MODEL")
        return agent.stream(uid, authorization.removeprefix("Bearer "), x.message)

    @r.get("/chat/history")
    def chat_history(uid=Depends(user)):
        with Session() as s: return s.get(User, uid).data.get("history", [])

    @r.get("/usual")
    def usual_order(uid=Depends(user)):
        with Session() as s:
            mine = [o.data for o in s.scalars(select(Order)) if o.data["user_id"] == uid and o.data["status"] != "CANCELLED"]
        if not mine: return None
        names = [o["restaurant"] for o in mine]; top = max(set(names), key=names.count)
        last = max((o for o in mine if o["restaurant"] == top), key=lambda o: o["placed_at"])
        return {"restaurant": top, "items": last["items"]}

    @r.get("/safety/{rid}")
    def safety(rid: str, uid=Depends(user)):
        with Session() as s:
            profile = s.get(User, uid).data; hidden = []
            for row in s.scalars(select(Dish)):
                if row.data["restaurant_id"] != rid: continue
                try: logic.check_dish(row.data, profile)
                except logic.Blocked as e: hidden.append({"id": row.id, "reason": str(e)})
        return hidden

    @r.delete("/limits", status_code=204)
    def clear_limits(uid=Depends(user)):
        with Session.begin() as s:
            u = s.get(User, uid); u.data = {**u.data, "session": {}}

    @r.get("/cart")
    def cart(uid=Depends(user)):
        with Session() as s:
            chat = s.get(User, uid).data.get("session") or {}
            lines = [{"id": i, "name": s.get(Dish, i).data["name"], "price": s.get(Dish, i).data["price"], "qty": q}
                     for i, q in s.get(User, uid).data["cart"].items()]
            try: return {"chat_limits": chat, "items": lines, "quote": logic.quote(s, uid) if lines else None, "problem": None}
            except logic.Blocked as e: return {"chat_limits": chat, "items": lines, "quote": None, "problem": str(e)}

    def status(uid, oid):
        with Session() as s: return logic.track(s, uid, oid)

    @r.get("/orders")
    def history(uid=Depends(user)):
        with Session() as s:
            mine = [o for o in s.scalars(select(Order)) if o.data["user_id"] == uid]
            return [{**logic.track(s, uid, o.id), "restaurant": o.data["restaurant"], "items": o.data["items"]}
                    for o in sorted(mine, key=lambda o: -o.data["placed_at"])]

    @r.post("/orders/{oid}/cancel")
    def cancel(oid: str, uid=Depends(user)):
        with Session.begin() as s: return logic.cancel(s, uid, oid)

    @r.get("/orders/{oid}/events")
    def watch(oid: str, uid=Depends(user)):
        status(uid, oid)  # reject before streaming
        def gen():
            while True:
                x = status(uid, oid)
                yield f"event: status\ndata: {json.dumps(x)}\n\n"
                if x["status"] in ("DELIVERED", "CANCELLED"): return
                time.sleep(5)
        return StreamingResponse(gen(), media_type="text/event-stream")
    return r
