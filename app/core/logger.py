import logging
import sys

def setup_logging():
    # Configure root logger
    logging.basicConfig(
        stream=sys.stdout,
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    
    # Silence overly chatty loggers if needed (optional)
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)