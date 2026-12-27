import os, secrets, time, uuid
from typing import Literal
import jwt
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from . import logic
from .mcp_server import mcp
from contextlib import asynccontextmanager
from .accounts import router
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .group import router as group_router
from .db import Dish, Restaurant, Session, User, seed

SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
mcp_app = mcp.streamable_http_app()

@asynccontextmanager
async def lifespan(_):
    async with mcp.session_manager.run(): yield

app = FastAPI(title="Twiggy Genie", lifespan=lifespan); seed()
Allergen = Literal["peanut", "tree_nut", "dairy", "gluten", "soy", "egg", "shellfish"]

class Profile(BaseModel):
    diet: Literal["veg", "nonveg", "jain", "egg"]
    allergens: list[str] = []
    city: Literal["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"]
    budget: float = Field(500, gt=0)

    @field_validator("diet", mode="before")
    @classmethod
    def alias(cls, v): return "egg" if v == "eggetarian" else v

@app.exception_handler(logic.Blocked)
def blocked(_: Request, e: logic.Blocked): return JSONResponse({"error": str(e)}, 409)

def clean(allergens):
    names = {"peanuts": "peanut", "tree nuts": "tree_nut", "eggs": "egg"}
    al = [names.get(a.lower(), a.lower()) for a in allergens]
    if set(al) - set(Allergen.__args__): raise HTTPException(422, "Unknown allergen")
    return al

def token(uid, ver=0):
    return {"token": jwt.encode({"sub": uid, "ver": ver, "exp": time.time() + 86400}, SECRET, "HS256")}

@app.post("/api/eval/token")
def eval_token(p: Profile):
    al = clean(p.allergens)
    uid = str(uuid.uuid4())
    with Session.begin() as s: s.add(User(id=uid, data={**p.model_dump(), "allergens": al, "cart": {}}))
    return token(uid)

def user(authorization: str = Header("")):
    try: c = jwt.decode(authorization.removeprefix("Bearer "), SECRET, ["HS256"])
    except jwt.PyJWTError: raise HTTPException(401, "Invalid token")
    with Session() as s:
        u = s.get(User, c["sub"])
        if not u or u.data.get("ver", 0) != c.get("ver"): raise HTTPException(401, "Invalid token")
    return c["sub"]

app.include_router(router(Profile, clean, token, user))
app.include_router(group_router(SECRET, user))

@app.get("/health")
def health(): return {"ok": True}

@app.get("/api/restaurants")
def restaurants(city: str | None = None, cuisine: str | None = None, min_rating: float = 0,
                veg: bool = False, max_price_band: int = 4, max_eta: int | None = None):
    with Session() as s:
        dishes = {}
        for d in s.scalars(select(Dish)): dishes.setdefault(d.data["restaurant_id"], []).append(d.data)
        out = []
        for row in s.scalars(select(Restaurant)):
            r = row.data
            if (city and r["city"] != city) or (cuisine and r["cuisine"] != cuisine): continue
            if r["rating"] < min_rating or r["price_band"] > max_price_band: continue
            if veg and not any(d["veg_type"] == "veg" for d in dishes[r["id"]]): continue
            fastest = min(dishes[r["id"]], key=lambda d: d["prep_minutes"])
            minutes = logic.eta(s, r, [fastest], {})
            if not max_eta or minutes <= max_eta:
                out.append({**r, "open_now": logic.is_open(r), "min_eta": minutes})
        return out

@app.get("/api/restaurants/{rid}")
def restaurant(rid: str):
    with Session() as s:
        r = s.get(Restaurant, rid)
        if not r: raise HTTPException(404, "Not found")
        return {**r.data, "open_now": logic.is_open(r.data)}

@app.get("/api/restaurants/{rid}/menu")
def menu(rid: str, diet: Literal["veg", "nonveg", "jain", "egg"] = "nonveg", exclude: str = "",
         max_spice: int = 5, max_price: float = 100000):
    profile = {"diet": diet, "allergens": clean([a for a in exclude.split(",") if a])}
    with Session() as s:
        out = []
        for row in s.scalars(select(Dish)):
            d = row.data
            if d["restaurant_id"] != rid or d["spice_level"] > max_spice or d["price"] > max_price: continue
            try: logic.check_dish(d, profile); out.append(d)
            except logic.Blocked: pass
        return out

@app.get("/api/dishes/{did}")
def dish_detail(did: str):
    with Session() as s:
        d = s.get(Dish, did)
        if not d: raise HTTPException(404, "Not found")
        return d.data

class Item(BaseModel):
    dish_id: str
    quantity: int = Field(ge=0, le=50)

@app.put("/api/cart")
def cart(i: Item, uid=Depends(user)):
    with Session.begin() as s:
        logic.set_item(s, uid, i.dish_id, i.quantity); return s.get(User, uid).data["cart"]

@app.post("/api/orders/preview")
def preview(uid=Depends(user)):
    with Session.begin() as s: return logic.preview(s, uid)

class Place(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False

@app.post("/api/orders")
def place(p: Place, uid=Depends(user)):
    with Session.begin() as s: return logic.place(s, uid, p.confirmation_id, p.confirm_high_value)

@app.middleware("http")
async def mcp_auth(request: Request, call_next):
    if request.url.path.startswith("/mcp"):
        try: user(request.headers.get("authorization", ""))
        except HTTPException: return JSONResponse({"error": "Invalid token"}, 401)
    return await call_next(request)

app.add_middleware(CORSMiddleware, allow_methods=["*"], allow_headers=["*"],
                   allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","))
DIST = Path(__file__).parents[2] / "frontend" / "dist"
if DIST.exists():  # single-service deployment: the API also serves the built web app
    app.mount("/assets", StaticFiles(directory=DIST / "assets"))
    app.get("/")(lambda: FileResponse(DIST / "index.html"))

app.mount("/", mcp_app)  # serves /mcp; keep last
