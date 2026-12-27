# Test report, 26 December 2026
- Backend: 24 tests passed on SQLite. PostgreSQL 16 was last run before the agent and MCP changes (16 tests passed).
- Live local server: Genie ordered through /mcp with a scripted model.
- Alembic upgrade: ran without errors on both.
- Frontend: type-check and production build passed.
- Browser: signup, restaurants, menu, add to cart and chat screen loaded without page errors. Not run: live Groq evaluation, Claude Desktop, deployment, Docker build.
- MCP Inspector (CLI, 27 December 2026, local server): connected with an eval token, listed 8 tools and called search_restaurants.
- Not covered by tests: real-model clarifying questions and substitutions, invalid MCP tool arguments.
