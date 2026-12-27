import os
from mcp.server.transport_security import TransportSecuritySettings
from typing import Annotated, Any
from mcp.server.fastmcp import Context, FastMCP
from pydantic import BaseModel, Field
from sqlalchemy import select
from . import logic
from .db import Dish, Restaurant, Session, User

hosts = ["localhost:*", "127.0.0.1:*", *filter(None, [os.getenv("RENDER_EXTERNAL_HOSTNAME"), os.getenv("MCP_HOST")])]
mcp = FastMCP("Twiggy Genie", stateless_http=True, json_response=True, transport_security=TransportSecuritySettings(
    allowed_hosts=hosts, allowed_origins=["http://localhost:*", "http://127.0.0.1:*"]))

class Records(BaseModel): items: list[dict[str, Any]]
class Cart(BaseModel):
    items: dict[str, int]
    names: dict[str, str]
class Line(BaseModel):
    id: str; name: str; price: float; qty: int
class Preview(BaseModel):
    restaurant: str; items: list[Line]; subtotal: float; tax: float; delivery_fee: float
    total: float; eta_minutes: int; confirmation_id: str; needs_high_value_confirmation: bool
class Status(BaseModel):
    order_id: str; status: str; eta_minutes: int; total: float

def uid(ctx: Context):  # identity comes only from the verified bearer token
    from .main import user
    return user(ctx.request_context.request.headers.get("authorization", ""))

def cart_of(s, u):
    items = s.get(User, u).data["cart"]
    return Cart(items=items, names={i: s.get(Dish, i).data["name"] for i in items})

def safe(d, profile):
    try: logic.check_dish(d, profile); return True
    except logic.Blocked: return False

@mcp.tool()
def search_restaurants(ctx: Context, cuisine: str | None = None, veg: bool = False, max_price: float | None = None,
                       min_rating: float = 0, max_eta: int | None = None) -> Records:
    """Restaurants in the user's city. max_price is rupees per dish; max_eta is minutes."""
    with Session() as s:
        profile = s.get(User, uid(ctx)).data; dishes = {}; out = []
        for d in s.scalars(select(Dish)):
            x = d.data
            if safe(x, profile) and (not veg or x["veg_type"] == "veg") and (max_price is None or x["price"] <= max_price):
                dishes.setdefault(x["restaurant_id"], []).append(x)
        for row in s.scalars(select(Restaurant)):
            r = row.data
            if r["city"] != profile["city"] or r["id"] not in dishes or r["rating"] < min_rating: continue
            if cuisine and r["cuisine"].lower() != cuisine.lower(): continue
            minutes = logic.eta(s, r, [min(dishes[r["id"]], key=lambda d: d["prep_minutes"])], profile)
            if max_eta and minutes > max_eta: continue
            # description is withheld: untrusted text that may carry injected instructions
            out.append({**{k: r[k] for k in ("id", "name", "cuisine", "rating", "price_band")},
                        "open_now": logic.is_open(r), "min_eta_minutes": minutes})
        return Records(items=out)

@mcp.tool()
def get_menu(ctx: Context, restaurant_id: str, min_spice: int = 0, max_price: float | None = None) -> Records:
    """Dishes that fit the user's diet and allergies."""
    with Session() as s:
        profile = s.get(User, uid(ctx)).data
        return Records(items=[d.data for d in s.scalars(select(Dish))
            if d.data["restaurant_id"] == restaurant_id and safe(d.data, profile) and d.data["spice_level"] >= min_spice
            and (max_price is None or d.data["price"] <= max_price)])

@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, quantity: Annotated[int, Field(ge=0, le=50)] = 1,
                replace: bool = False) -> Cart:
    """Add a quantity of a dish. With replace=true, set the exact quantity; 0 removes the dish."""
    if quantity == 0 and not replace: raise ValueError("Use replace=true to remove a dish")
    with Session.begin() as s:
        u = uid(ctx); have = 0 if replace else s.get(User, u).data["cart"].get(dish_id, 0)
        logic.set_item(s, u, dish_id, min(have + quantity, 50))
        return cart_of(s, u)

@mcp.tool()
def view_cart(ctx: Context) -> Cart:
    """Dish ids, names and quantities in the cart."""
    with Session() as s: return cart_of(s, uid(ctx))

@mcp.tool()
def preview_order(ctx: Context) -> Preview:
    """Price the cart. Show it to the user and wait for an explicit yes before place_order."""
    with Session.begin() as s: return Preview(**logic.preview(s, uid(ctx)))

@mcp.tool()
def place_order(ctx: Context, confirmation_id: str, confirm_high_value: bool = False) -> Status:
    """Place the order only after the user explicitly approves the preview."""
    with Session.begin() as s:
        u = uid(ctx); o = logic.place(s, u, confirmation_id, confirm_high_value); s.flush()
        return Status(**logic.track(s, u, o["order_id"]))

@mcp.tool()
def track_order(ctx: Context, order_id: str) -> Status:
    """Current order status."""
    with Session() as s: return Status(**logic.track(s, uid(ctx), order_id))

@mcp.tool()
def cancel_order(ctx: Context, order_id: str) -> Status:
    """Cancel an order that is not yet being prepared."""
    with Session.begin() as s: return Status(**logic.cancel(s, uid(ctx), order_id))
