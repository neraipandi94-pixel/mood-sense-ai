"""MoodSense AI FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db
from app.routers import analysis, auth, dashboard, history, profile

ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT / "static"

app = FastAPI(
    title="MoodSense AI",
    version="1.0.0",
    description="Understand Your Words. Discover Your Mood.",
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

for module in (auth, analysis, history, dashboard, profile):
    app.include_router(module.router)


def _page(filename: str):
    return FileResponse(STATIC_DIR / filename)


@app.get("/")
def landing():
    return _page("index.html")


@app.get("/login")
def login_page():
    return _page("login.html")


@app.get("/signup")
def signup_page():
    return _page("signup.html")


@app.get("/dashboard")
def dashboard_page():
    return _page("dashboard.html")


@app.get("/analyzer")
def analyzer_page():
    return _page("analyzer.html")


@app.get("/history")
def history_page():
    return _page("history.html")


@app.get("/analytics")
def analytics_page():
    return _page("analytics.html")


@app.get("/profile")
def profile_page():
    return _page("profile.html")


@app.get("/settings")
def settings_page():
    return _page("settings.html")


@asynccontextmanager
async def lifespan(_app):
    init_db()
    yield


app.router.lifespan_context = lifespan
