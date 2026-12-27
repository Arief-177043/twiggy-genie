# Architecture

```mermaid
flowchart LR
  UI[React app] -->|REST and SSE| API[FastAPI]
  AI[MCP client] -->|/mcp + bearer| MCP[MCP tools]
  API --> A[Groq agent]
  A -->|bearer token| MCP
  API --> L[logic.py: guardrails and orders]
  MCP --> L
  L --> DB[(SQLite / PostgreSQL)]
```

## Authentication
Register, login or /api/eval/token returns a JWT. Every REST and MCP call resolves the user from it; logout bumps a token version.

## Data
accounts.user_id points to users (profile, cart, chat history). dishes hold restaurant_id; orders and confirmations hold user_id. These are logical links, without database foreign keys.

## Confirmation ID lifecycle

```mermaid
sequenceDiagram
  User->>API: preview
  API->>DB: store hash(ID), user, cart snapshot, 5 min expiry
  API-->>User: ID and total
  User->>API: place(ID)
  API->>API: recheck diet, allergens, hours, budget, price
  API->>DB: conditional update marks ID used
  API->>DB: create order in the same transaction
```

## Agent and guardrails
The agent is an MCP client of /mcp; only set_limits is local. At most 8 model rounds per message. The model has no place-order tool; server code places the order on an explicit yes and never sees the confirmation ID in web chat. Restaurant descriptions are withheld from it.
MCP clients do receive descriptions and the confirmation ID, so human approval there depends on the client's tool approval.
All cart and order rules run in logic.py, whichever entry point is used.
