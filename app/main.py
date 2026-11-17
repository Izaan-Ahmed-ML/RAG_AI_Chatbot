from dotenv import load_dotenv
from fastapi import FastAPI
# Import your routers
from app.api.v1 import chat, health, sessions, leads  # Make sure sessions is imported
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings # Ensure environment variables are loaded
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.limiter import limiter
from app.core.middleware import RequestSizeLimitMiddleware
from app.core.logger import setup_logging
import time
import logging
from fastapi import Request
    
setup_logging()

description = """
the MoinSystems AI website chatbot backend (RAG, chat, lead capture)
"""

app = FastAPI(
    title="MoinSystems_AI_Chatbot",
    description=description,
    version="0.1.0",
)

app.add_middleware(RequestSizeLimitMiddleware, max_upload_size=1_048_576) # 1MB


# Attach state and exception handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Include the sessions router
app.include_router(sessions.router, prefix="/api/v1", tags=["Sessions"])

app.include_router(health.router, prefix="/api/v1", tags=["health"])

# Mounting the chat router
app.include_router(chat.router, prefix="/api/v1", tags=["Chat"])

app.include_router(leads.router, prefix="/api/v1", tags=["Lead Capture"])

# Configure CORS using the environment-driven list
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],  # Or restrict to specific methods like ["GET", "POST"]
    allow_headers=["*"],  # Or restrict to specific headers like ["Authorization", "Content-Type"]
)

# Instantiate the logger for this module
logger = logging.getLogger("moin_systems.api")
@app.middleware("http")
async def structured_logging_middleware(request: Request, call_next):
    start_time = time.time()
    
    # Process the request
    response = await call_next(request)
    
    # Calculate execution time in milliseconds
    process_time = (time.time() - start_time) * 1000
    
    # Structured log output
    logger.info(
        f"HTTP Request | Method: {request.method} | Path: {request.url.path} | "
        f"Status: {response.status_code} | Duration: {process_time:.2f}ms"
    )
    
    return response



# TODO (Day 6): add CORS middleware (approved origins only),
# rate limiting, request-size limits and structured logging here.

# Routers (Step 4): app.include_router(...) with prefix="/api/v1"
