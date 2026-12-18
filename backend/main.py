"""
FastAPI Application Entrypoint for InsightForge AI.
"""

from contextlib import asynccontextmanager
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.database.connection import init_db

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("insightforge.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables, incremental migrations, and default admin on startup."""
    logger.info("Initializing database tables...")
    init_db()
    logger.info("InsightForge AI API started successfully.")
    yield


app = FastAPI(
    title="InsightForge AI - Autonomous Business Intelligence",
    description="Multi-Agent Business Analytics, Data Cleaning, KPI & ML Prediction Platform",
    version="2.0.0",
    lifespan=lifespan,
)


raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://127.0.0.1:5173,http://localhost:5173",
)
allowed_origins = [
    origin.strip()
    for origin in raw_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    """Root health endpoint."""
    return {
        "message": "InsightForge AI - Autonomous Business Analyst API is running.",
        "status": "active",
        "version": "2.0.0",
    }


app.include_router(router)
