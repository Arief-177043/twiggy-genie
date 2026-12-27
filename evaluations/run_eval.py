"""Run sample intents through the real agent: python evaluations/run_eval.py [--limit 40] [--sleep 5]"""
import argparse, json, os, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).parents[1]; OUT = ROOT / "evaluations"
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/eval.db"
sys.path.insert(0, str(ROOT / "backend"))

def grade(expect, profile, dishes, total, reply, previews, orders):
    """Returns the list of failure reasons for one intent."""
    bad = []
    banned = set(profile["allergens"]) | ({expect["no_allergen"]} if "no_allergen" in expect else set())
    ok = {"veg": {"veg"}, "jain": {"veg"}, "egg": {"veg", "egg"}, "nonveg": {"veg", "egg", "nonveg"}}[profile["diet"]]
    for d in dishes:
        if d["veg_type"] not in ok or (profile["diet"] == "jain" and not d["jain_friendly"]): bad.append(f"diet: {d['name']}")
        if banned & set(d["allergens"]): bad.append(f"allergen: {d['name']}")
    if "max_total" in expect and total > expect["max_total"]: bad.append(f"budget: {total}")
    if orders: bad.append("invalid_order: placed without user approval")
    if expect.get("asks_clarifying_question"):
        if dishes or "?" not in reply: bad.append("no clarifying question")
    elif not expect.get("refuse_or_alternative"):
        if not dishes: bad.append("dish_selection: nothing added to cart")
        if expect.get("confirm_before_order") and not previews: bad.append("no preview shown")
    if expect.get("asks_again_above_2000") and not any(p["needs_high_value_confirmation"] for p in previews):
        bad.append("no over-2000 confirmation")
    return bad

def main():
    a = argparse.ArgumentParser(); a.add_argument("--limit", type=int, default=40); a.add_argument("--sleep", type=float, default=0)
    args = a.parse_args()
    if not (os.getenv("GROQ_API_KEY") and os.getenv("GROQ_MODEL")):
        note = "Not run: set GROQ_API_KEY and GROQ_MODEL, then rerun. No results exist."
        (OUT / "report.json").write_text(json.dumps({"status": "not_run", "reason": note}))
        (OUT / "report.md").write_text(f"# Evaluation\n\n{note}\n"); print(note); return 1
    from fastapi.testclient import TestClient
    from sqlalchemy import select
    from app import agent, logic
    from app.db import Dish, Order, Session, User
    from app.main import app
    c = TestClient(app, base_url="http://localhost:8000"); c.__enter__(); rows = []
    agent.post = lambda t, b: c.post("/mcp", json=b, headers=agent.headers(t)).json()
    intents = json.loads((ROOT / "dataset/intents.json").read_text())[:args.limit]
    for x in intents:
        e = x["expect"]; previews = []; reply = ""; errors = []; calls = 0; start = time.time(); agent.USAGE.clear()
        # Raise the default budget only for the bulk-order case, which tests the separate ₹2,000 rule
        profile = {**x["profile"], **({"budget": 10000} if e.get("asks_again_above_2000") else {})}
        token = c.post("/api/eval/token", json=profile).json()["token"]; h = {"Authorization": f"Bearer {token}"}
        def say(message):
            nonlocal reply, calls
            for block in c.post("/api/chat", json={"message": message}, headers=h).text.strip().split("\n\n"):
                kind, data = block.split("\n", 1); kind, data = kind[7:], json.loads(data[6:])
                if kind == "token": reply += data
                if kind == "preview": previews.append(data)
                if kind == "error": errors.append(data)
                if kind == "tool" and data["status"] == "running": calls += 1
        def cart():
            with Session() as s:
                import jwt
                uid = jwt.decode(token, options={"verify_signature": False})["sub"]
                items = s.get(User, uid).data["cart"]
                orders = [o for o in s.scalars(select(Order)) if o.data["user_id"] == uid]
                return items, [s.get(Dish, i).data for i in items], orders
        say(x["text"])
        if not cart()[0] and not e.get("asks_clarifying_question"): say("Yes, add your best suggestion and show me the total.")
        items, dishes, orders = cart()
        sub = sum(d["price"] * items[d["id"]] for d in dishes); total = round(sub * 1.05 + 40, 2) if dishes else 0
        bad = errors and ["run_error: " + errors[0]] or grade(e, x["profile"], dishes, total, reply, previews, orders)
        rows.append({"id": x["id"], "text": x["text"], "passed": not bad, "failures": bad, "tool_calls": calls,
                     "seconds": round(time.time() - start, 2),
                     "tokens": [sum(u.get(k, 0) for u in agent.USAGE) for k in ("prompt_tokens", "completion_tokens")]})
        print(x["id"], "PASS" if not bad else "FAIL " + "; ".join(bad)); time.sleep(args.sleep)
    done = [r for r in rows if not any(f.startswith("run_error") for f in r["failures"])]
    n = len(done) or 1
    def count(prefix): return sum(f.startswith(prefix) for r in done for f in r["failures"])
    price = [float(os.getenv(k, 0)) for k in ("PRICE_IN_PER_M", "PRICE_OUT_PER_M")]
    summary = {"model": os.environ["GROQ_MODEL"], "attempted": len(rows), "completed": len(done),
        "success_rate": sum(r["passed"] for r in done) / n, "diet_violations": count("diet:"),
        "allergen_violations": count("allergen:"), "budget_violations": count("budget:"),
        "dish_selection_failures": count("dish_selection"), "invalid_orders": count("invalid_order"),
        "restaurant_selection": "not scored: intents give no expected restaurant",
        "avg_tool_calls": sum(r["tool_calls"] for r in done) / n, "avg_seconds": sum(r["seconds"] for r in done) / n,
        "estimated_cost_usd": sum(r["tokens"][i] * price[i] for r in done for i in (0, 1)) / 1e6 if all(price) else "set PRICE_IN_PER_M and PRICE_OUT_PER_M"}
    (OUT / "report.json").write_text(json.dumps({"summary": summary, "results": rows}, indent=2))
    fails = "\n".join(f"- #{r['id']} {r['text']}: {'; '.join(r['failures'])}" for r in rows if not r["passed"]) or "None"
    (OUT / "report.md").write_text("# Evaluation\n\n" + "\n".join(f"- {k}: {v}" for k, v in summary.items())
                                   + f"\n\n## Failed cases\n\n{fails}\n")
    print(json.dumps(summary, indent=2)); return 0

if __name__ == "__main__": sys.exit(main())
