"""Vercel entry point — imports the FastAPI app from app/main.py."""
import sys
import os

# Make the project root importable
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.main import app  # noqa: F401 — Vercel picks up 'app'
