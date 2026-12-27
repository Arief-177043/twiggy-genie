<div align="center">

# 🧞 Twiggy Genie

**Order food from any AI assistant, over MCP. Or from Genie, Twiggy’s own chat.**

![Python](https://img.shields.io/badge/Python-3.12+-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-009688) ![React](https://img.shields.io/badge/React-TypeScript-61DAFB) ![MCP](https://img.shields.io/badge/MCP-Streamable_HTTP-F4620C) ![Tests](https://img.shields.io/badge/backend_tests-24_passing-brightgreen)


**Live demo:** YOUR-VERCEL-URL

</div>

> “Something spicy under ₹300 that arrives in 30 minutes, no peanuts, I’m vegetarian.”

## ✅ Proof: an order placed from a real MCP client

`place_order` called from **MCP Inspector**, after `preview_order` issued a confirmation ID:

![Order placed through MCP Inspector](docs/screenshots/mcp-order-placed.png)

## ✨ Highlights

| | |
|---|---|
| 🔌 **8 MCP tools** | Typed schemas, a bearer token per user |
| 🔐 **Two-step ordering** | Hashed, single-use confirmation ID with a 5-minute expiry |
| 🛡️ **Guardrails in code** | Diet, allergens, budget, opening hours, ₹2,000 double check |
| 🤖 **Genie agent** | Uses the same MCP server, streams replies and shows tool calls |
| 🗣️ **Extras** | Voice, Hinglish, “my usual”, group orders, Genie Shield |

## 🏗️ Architecture

```mermaid
flowchart LR
  UI[React web app] -->|REST + SSE| API[FastAPI]
  EXT[Any MCP client] -->|/mcp + bearer token| MCP[MCP server]
  API --> AG[Genie agent / Groq]
  AG -->|user's token| MCP
  API --> CORE[Commerce rules and guardrails]
  MCP --> CORE
  CORE --> DB[(SQLite / PostgreSQL)]
```

REST and MCP share one rules layer, so neither path skips a check. Details: [ARCHITECTURE.md](ARCHITECTURE.md).

## 🚀 Quick start

Needs Python 3.12+ and Node 20+.

```bash
# Terminal 1: backend
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
export GROQ_API_KEY=your-key       # PowerShell: $env:GROQ_API_KEY="your-key"
export GROQ_MODEL=openai/gpt-oss-120b
uvicorn app.main:app

# Terminal 2: frontend
cd frontend
npm install && npm run dev         # http://localhost:5173
```

The 120 restaurants and 3,000 dishes are imported at startup.

## 🔑 Get a test token

```bash
curl -X POST http://localhost:8000/api/eval/token -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Hyderabad","budget":500}'
```

```powershell
$body = '{"diet":"veg","allergens":["peanuts"],"city":"Hyderabad","budget":500}'
(Invoke-RestMethod -Method Post http://localhost:8000/api/eval/token -ContentType application/json -Body $body).token
```

Diets: `veg`, `jain`, `eggetarian`, `nonveg`. Each call creates a fresh user.

## 🔌 Connect an MCP client

Endpoint: `http://localhost:8000/mcp` (Streamable HTTP), header `Authorization: Bearer <token>`.

**MCP Inspector:** `npx @modelcontextprotocol/inspector@latest`

**Claude Desktop** (`claude_desktop_config.json`, through the mcp-remote bridge; not yet tested):

```json
{"mcpServers":{"twiggy":{"command":"npx","args":["mcp-remote","http://localhost:8000/mcp","--header","Authorization:${AUTH}"],"env":{"AUTH":"Bearer <token>"}}}}
```

| Tool | What it does | Main inputs |
|---|---|---|
| `search_restaurants` | Restaurants in your city | cuisine, veg, max_price, min_rating, max_eta |
| `get_menu` | Only dishes safe for you | restaurant_id, min_spice, max_price |
| `add_to_cart` | Add, change or remove | dish_id, quantity, replace |
| `view_cart` | Current cart | none |
| `preview_order` | Total, ETA and confirmation ID | none |
| `place_order` | Place the previewed order | confirmation_id, confirm_high_value |
| `track_order` | Order status | order_id |
| `cancel_order` | Cancel before preparation | order_id |

## 🛡️ Safety design

```mermaid
sequenceDiagram
  participant A as Agent or MCP client
  participant S as Server
  A->>S: preview_order
  S->>S: check diet, allergens, hours, budget
  S-->>A: total + confirmation ID (only its hash is stored)
  A->>S: place_order(ID)
  S->>S: right user, not expired, unused, cart unchanged
  S-->>A: PLACED
```

- **Why the ID lives in code:** text can persuade a model, but it cannot make the server accept an invalid, expired or used ID.
- **Genie never decides to order.** The model has no `place_order`; server code places it only after an explicit “yes”.
- **Prompt injection:** restaurant descriptions are left out of MCP search results.
- **Ask or act:** Genie is instructed to ask one question only when a request is ambiguous.
- **Limit of MCP:** the server cannot prove a human approved. Keep tool approval on for `place_order`.

## 📸 Screenshots

| Landing | Restaurants |
|---|---|
| ![Landing](docs/screenshots/landing.png) | ![Restaurants](docs/screenshots/restaurants.png) |
| **Menu** | **Genie Shield** |
| ![Menu](docs/screenshots/menu.png) | ![Shield](docs/screenshots/shield.png) |
| **Genie chat** | **Group order** |
| ![Chat](docs/screenshots/chat.png) | ![Group](docs/screenshots/group.png) |
| **Dashboard** | **Profile** |
| ![Dashboard](docs/screenshots/dashboard.png) | ![Profile](docs/screenshots/profile.png) |

## 🧪 Tests

```bash
cd backend && python -m pytest
```

24 backend tests pass on SQLite. They cover guardrails, confirmation reuse and expiry, concurrent orders, MCP auth and user isolation.

## 📊 Evaluation

```bash
python evaluations/run_eval.py --sleep 10    # from the project root
```

Runs the 40 sample intents and reports success, violations, tool calls, latency and cost (set `PRICE_IN_PER_M` and `PRICE_OUT_PER_M` for cost).

**Results: not run yet.** They will be added from `evaluations/report.md`.

## ⚙️ Configuration and deployment

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY`, `GROQ_MODEL` | Required for chat |
| `JWT_SECRET` | 32+ random characters |
| `DATABASE_URL` | SQLite by default; `postgresql://…` with `alembic upgrade head` |
| `CORS_ORIGINS`, `MCP_HOST` | Deployed frontend origin and API hostname |
| `VITE_API_URL` | Backend URL for a separately hosted frontend |

Options: `Dockerfile` (one service), or `render.yaml` plus Vercel for `frontend/`. The web app is deployed on **Vercel**.

## 🌟 Extra features, mapped to the brief

| Brief item | What Twiggy Genie does |
|---|---|
| **G1** Streaming and tool trace | Replies stream in, with each tool step shown in plain words |
| **G2** Preference memory | “Order my usual” in chat and a one-tap “Your usual” card |
| **G3** Live tracking in chat | SSE status updates (simulated lifecycle) appear in the conversation |
| **Bonus:** voice | Speak your order and hear replies, in supported browsers |
| **Bonus:** Hinglish | Ask in Hinglish, for example “400 ke andar kuch teekha” |
| **Bonus:** group orders | Friends add dishes from a shared link (valid 1 hour); only the host places the order |
| **Bonus:** time of day | Chat suggestions change for breakfast, lunch, snacks and dinner |

**Also included**

- **Genie Shield:** shows which dishes were hidden for your diet or allergies, and why.
- **Budget meter and chat limits:** see how much budget is used, and remove a budget or time limit set in chat.
- **Smart menus:** dish search, sorting, veg marks and spice levels.
- **Clear pricing:** subtotal, 5% tax, ₹40 delivery and an ETA of prep time plus 3 min per km (assumed rates).
