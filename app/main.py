from fastapi import FastAPI


description = """
the MoinSystems AI website chatbot backend (RAG, chat, lead capture)
"""

app = FastAPI(
    title="MoinSystems_AI_Chatbot",
    description=description,
    version="0.1.0",
)

from app.api.v1 import health
app.include_router(health.router, prefix="/api/v1", tags=["health"])

# TODO (Day 6): add CORS middleware (approved origins only),
# rate limiting, request-size limits and structured logging here.

# Routers (Step 4): app.include_router(...) with prefix="/api/v1"

