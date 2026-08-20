"""
AgriAI — WSGI Entry Point for Render.com / Gunicorn
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

# Import the Flask app and socketio instance
from app import app, socketio

# Initialize database and seed on first import
from modules.db_manager import init_db
from seed_data import run_seed

with app.app_context():
    init_db()
    try:
        run_seed()
    except Exception as e:
        print(f"[WSGI] Seed note: {e}")

print("[WSGI] AgriAI ready on Render.com")
