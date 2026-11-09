from fastapi import FastAPI
# Import your routers
from app.api.v1 import chat, health

description = """
the MoinSystems AI website chatbot backend (RAG, chat, lead capture)
"""

app = FastAPI(
    title="MoinSystems_AI_Chatbot",
    description=description,
    version="0.1.0",
)

app.include_router(health.router, prefix="/api/v1", tags=["health"])

# Mounting the chat router
app.include_router(chat.router, prefix="/api/v1", tags=["Chat"])

# TODO (Day 6): add CORS middleware (approved origins only),
# rate limiting, request-size limits and structured logging here.

# Routers (Step 4): app.include_router(...) with prefix="/api/v1"
