import sqlite3
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.database import create_tables, get_db
from backend.routers import (
    auth,
    content,
    goals,
    library,
    open_library,
    reading,
    statistics,
)

create_tables()


app = FastAPI(
    title="Smart Reading Journal",
    description="Персональный читательский дневник и трекер",
    version="1.0.0"
)


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static"
)


app.include_router(auth.router)
app.include_router(library.router)
app.include_router(reading.router)
app.include_router(content.router)
app.include_router(goals.router)
app.include_router(statistics.router)
app.include_router(open_library.router)


@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
def health_check(
    db: sqlite3.Connection = Depends(get_db)
):
    db.execute("SELECT 1")

    return {
        "status": "OK",
        "database": "connected"
    }
