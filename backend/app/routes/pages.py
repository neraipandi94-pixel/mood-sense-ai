"""Serves the SaaS frontend pages."""

from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.config import get_settings

router = APIRouter(tags=["pages"])


def _page(name: str) -> FileResponse:
    path = get_settings().frontend_dir / name
    if not path.exists():
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail=f"Page {name} not found.")
    return FileResponse(path)


@router.get("/")
def home():
    return _page("index.html")


@router.get("/privacy")
def privacy():
    return _page("privacy.html")


@router.get("/terms")
def terms():
    return _page("terms.html")


@router.get("/contact")
def contact():
    return _page("contact.html")


@router.get("/login")
def login():
    return _page("login.html")


@router.get("/signup")
def signup():
    return _page("signup.html")


@router.get("/forgot-password")
def forgot_password():
    return _page("forgot-password.html")


@router.get("/reset-password")
def reset_password():
    return _page("reset-password.html")


@router.get("/dashboard")
def dashboard():
    return _page("dashboard.html")


@router.get("/analyzer")
def analyzer():
    return _page("analyzer.html")


@router.get("/history")
def history():
    return _page("history.html")


@router.get("/saved")
def saved():
    return _page("saved.html")


@router.get("/analytics")
def analytics():
    return _page("analytics.html")


@router.get("/profile")
def profile():
    return _page("profile.html")


@router.get("/settings")
def settings():
    return _page("settings.html")


@router.get("/result")
def result():
    return _page("result.html")
