"""Main entrypoint for F1 Pit Strategy AI FastAPI Service."""
import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load local environment variables if available
load_dotenv()

import sys
from pathlib import Path

# Add current directory to path so app.* imports work anywhere
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

ROOT_DIR = CURRENT_DIR.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.api import health, data, models, strategy, ingestion

app = FastAPI(
    title="Formula 1 Pit Strategy AI Engine",
    description="High-performance machine learning inference & race strategy optimization API.",
    version="1.0.0"
)

# Configure CORS
origins_str = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000")
allowed_origins = [o.strip() for o in origins_str.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes with /api prefix
app.include_router(health.router, prefix="/api")
app.include_router(data.router, prefix="/api")
app.include_router(models.router, prefix="/api")
app.include_router(strategy.router, prefix="/api")
app.include_router(ingestion.router, prefix="/api")

@app.get("/")
def root():
    return {
        "service": "Formula 1 Pit Strategy AI Backend",
        "status": "operational",
        "docs_url": "/docs",
        "health_check": "/api/health"
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("API_PORT", 8000))
    host = os.getenv("API_HOST", "0.0.0.0")
    uvicorn.run("main:app", host=host, port=port, reload=True)
