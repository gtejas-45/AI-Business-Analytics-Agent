
from fastapi import FastAPI

from backend.api.routes import router
from backend.database.connection import init_db


app = FastAPI(
    title="Autonomous AI Business Analyst",
    description=(
        "Multi-Agent Business Analytics "
        "and Decision Support System"
    ),
    version="1.0.0"
)


@app.on_event("startup")
def startup_event():

    init_db()


@app.get("/")
def home():

    return {
        "message": "Autonomous AI Business Analyst API is running.",
        "status": "active"
    }


app.include_router(router)
