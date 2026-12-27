# Twiggy Genie: order food from any AI assistant, over MCP

## Features
Accounts and profiles, restaurant and menu filters, cart, two-step ordering, diet/allergen/budget guardrails, 8 MCP tools, Groq chat agent with streaming and tool traces, React web app, live (simulated) order tracking, evaluation script.

## Stack and layout
FastAPI, SQLAlchemy, PostgreSQL or SQLite (`backend/`), React, Vite, TypeScript, Tailwind (`frontend/`), `dataset/`, `evaluations/`, `docs/`. See ARCHITECTURE.md.

## Setup
Needs Python 3.12+ and Node 20+.

    cd backend
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app

    cd frontend
    npm install && npm run dev      # http://localhost:5173

The dataset is imported automatically at backend startup.

## Environment variables (export them; .env files are not auto-loaded by the backend)
- DATABASE_URL: default is SQLite. PostgreSQL: create a database, then `postgresql://USER:PASSWORD@localhost/twiggy` and run `alembic upgrade head`.
- JWT_SECRET: 32+ random characters; if unset, logins end when the server restarts.
- GROQ_API_KEY, GROQ_MODEL: required for chat; choose a Groq model that supports tool calling.
- CORS_ORIGINS, MCP_HOST: for deployment. VITE_API_URL: frontend's backend URL.

## Evaluation token and MCP
    curl -X POST localhost:8000/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanuts"],"city":"Hyderabad","budget":500}'

Endpoint: `http://localhost:8000/mcp` (Streamable HTTP, bearer token).
MCP Inspector: `npx @modelcontextprotocol/inspector`, then add header `Authorization: Bearer <token>`.
Claude Desktop (through the mcp-remote bridge), in claude_desktop_config.json:

    {"mcpServers":{"twiggy":{"command":"npx","args":["mcp-remote","http://localhost:8000/mcp","--header","Authorization:${AUTH}"],"env":{"AUTH":"Bearer <token>"}}}}

Keep tool approval on for place_order: a confirmation ID proves a preview, not human approval.

## Tests and evaluation
    cd backend && python -m pytest
    python evaluations/run_eval.py --sleep 5    # from the project root

## Deployment
Render: render.yaml. Vercel: root directory `frontend`, set VITE_API_URL. Set CORS_ORIGINS to the Vercel URL. Health check: /health.

## Screenshots
![landing](docs/screenshots/landing.png)
![dashboard](docs/screenshots/dashboard.png)
![restaurants](docs/screenshots/restaurants.png)
![menu](docs/screenshots/menu.png)
![chat](docs/screenshots/chat.png)
![mobile](docs/screenshots/mobile.png)

## Guardrails and extras
- Allergens, budget and time limits in a message are parsed by code (`app/guard.py`) before the model runs. Allergens are saved; budget and time apply until the order is placed.
- Voice input and spoken replies (Web Speech API, Chrome/Edge), Hinglish, "my usual" from past orders, live tracking in chat, time-of-day suggestions.

## Known limitations
- Delivery time assumes 3 min per km (city centre if no address); tax 5% and delivery ₹40 are assumptions.
- Order status is simulated from elapsed time. The dataset has no dish images.
- Limits stated only in chat are saved (tighten only) if the model records them.
- MCP search results omit restaurant descriptions, which are untrusted.

## How Genie orders
Genie calls the MCP server over HTTP with the user's token (set MCP_URL if the backend is not on port 8000 or $PORT). Only set_limits is a local tool. The model has no place_order: after a preview, the server itself places the order when the next message is an explicit "yes" (twice above ₹2,000).
Over MCP, edit the cart with add_to_cart replace=true (quantity 0 removes).

## Group orders
On a menu page choose "Start group order" and share the link (valid 1 hour). Friends can add dishes from that restaurant that pass the host's diet and allergen rules; only the host can view the cart total and place the order. Anyone with the link can use it. The link uses the address you have open, so friends on other devices need a deployed site.

## One-service deployment (Docker)
The Dockerfile builds the web app and serves it from the API, so one host runs everything. Set JWT_SECRET, GROQ_API_KEY, GROQ_MODEL, DATABASE_URL, and MCP_HOST (your public hostname, without https; Render sets its own). The image has not been built or deployed yet.

## Genie Shield
Menus show how many dishes were hidden for your diet and allergies, with each reason. The cart shows budget used.
