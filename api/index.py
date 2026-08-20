import os
import sys

# Ensure root directory is in sys.path
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

# Set VERCEL environment flag
os.environ['VERCEL'] = '1'

from app import app

# Initialize DB on cold start
with app.app_context():
    try:
        from modules.db_manager import init_db
        init_db()
        from seed_data import run_seed
        run_seed()
    except Exception as e:
        print("[Vercel] DB init warning:", e)

# Export for Vercel WSGI
app = app
