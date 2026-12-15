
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


app = FastAPI(
    title="Autonomous AI Business Analyst",
    description=(
        "Multi-Agent Business Analytics "
        "and Decision Support System"
    ),
    version="1.0.0"
)


raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://127.0.0.1:5173,http://localhost:5173"
)
allowed_origins = [
    origin.strip()
    for origin in raw_origins.split(",")
    if origin.strip()
]

# Allow requests from the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.on_event("startup")
def startup_event():
    logger.info("Initializing database tables...")
    init_db()
    logger.info("InsightForge AI API started successfully.")


@app.get("/")
def home():
    return {
        "message": "Autonomous AI Business Analyst API is running.",
        "status": "active"
    }


app.include_router(router)
