from slowapi import Limiter
from slowapi.util import get_remote_address
from app.core.config import settings

# Initialize the limiter using the client's IP address and default rate from settings
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[settings.rate_limit]  # Pulls "30/minute" from your .env / config.py
)