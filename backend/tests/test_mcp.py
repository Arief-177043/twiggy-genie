from contextlib import nullcontext
from test_core import app, login, dish

def test_mcp(live):
    with nullcontext(live) as c:
        def rpc(h, method, params={}):
            return c.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
                          headers={**h, "Accept": "application/json, text/event-stream"})
        def call(h, name, **args): return rpc(h, "tools/call", {"name": name, "arguments": args}).json()["result"]
        def ok(h, name, **args):
            r = call(h, name, **args); assert not r["isError"], r
            return r["structuredContent"]
        assert rpc({}, "tools/list").status_code == 401
        assert rpc({"Authorization": "Bearer bad"}, "tools/list").status_code == 401
        h, other = login(), login()
        tools = rpc(h, "tools/list").json()["result"]["tools"]
        assert len(tools) == 8 and all(t["inputSchema"] and t["outputSchema"] for t in tools)
        i = dish()
        assert ok(h, "search_restaurants")["items"]
        assert ok(h, "get_menu", restaurant_id="R001")["items"]
        ok(h, "add_to_cart", dish_id=i)
        assert ok(h, "view_cart")["items"] == {i: 1}
        assert ok(other, "view_cart")["items"] == {}
        assert ok(h, "add_to_cart", dish_id=i, quantity=3, replace=True)["items"] == {i: 3}
        assert ok(h, "add_to_cart", dish_id=i, quantity=0, replace=True)["items"] == {}
        assert call(h, "add_to_cart", dish_id=i, quantity=0)["isError"]
        ok(h, "add_to_cart", dish_id=i)
        assert all("description" not in r for r in ok(h, "search_restaurants", veg=True, max_eta=60, max_price=400, min_rating=3)["items"])
        cid = ok(h, "preview_order")["confirmation_id"]
        oid = ok(h, "place_order", confirmation_id=cid)["order_id"]
        assert ok(h, "track_order", order_id=oid)["status"] == "PLACED"
        assert call(other, "track_order", order_id=oid)["isError"]
        assert call(other, "cancel_order", order_id=oid)["isError"]
        assert ok(h, "cancel_order", order_id=oid)["status"] == "CANCELLED"
