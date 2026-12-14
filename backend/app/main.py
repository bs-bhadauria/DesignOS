from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import config

app = FastAPI(
    title="DesignOS API",
    version="0.2.0",
    description="AI Native Document Operating System",
)

# ---------------------------------------------------
# CORS Configuration
# ---------------------------------------------------

allowed_origins = [
    origin.strip()
    for origin in config.settings.ALLOWED_ORIGINS.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# ---------------------------------------------------
# Register API Routes
# ---------------------------------------------------

app.include_router(api_router)

# ---------------------------------------------------
# Root Endpoint
# ---------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "Welcome to DesignOS 🚀"
    }