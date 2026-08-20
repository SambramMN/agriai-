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


# WSGI Middleware to fix Vercel rewrite PATH_INFO
class VercelPathFixer:
    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        path = environ.get('PATH_INFO', '')
        if path.startswith('/api/index.py'):
            environ['PATH_INFO'] = path[13:] or '/'
        elif path.startswith('/api/index'):
            environ['PATH_INFO'] = path[10:] or '/'
        elif path.startswith('/api'):
            environ['PATH_INFO'] = path[4:] or '/'
        return self.wsgi_app(environ, start_response)


# Export for Vercel WSGI
app = VercelPathFixer(app)
