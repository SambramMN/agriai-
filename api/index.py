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


# Robust WSGI Middleware to fix Vercel rewrite PATH_INFO
class VercelPathFixer:
    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        # Vercel provides RAW_URI or REQUEST_URI or HTTP_X_MATCHED_PATH with the true client request path
        real_path = (
            environ.get('RAW_URI') or
            environ.get('REQUEST_URI') or
            environ.get('HTTP_X_MATCHED_PATH') or
            environ.get('PATH_INFO', '')
        )
        
        # Clean query parameters if present in RAW_URI / REQUEST_URI
        if '?' in real_path:
            real_path = real_path.split('?')[0]

        # Strip /api/index.py if prepended
        if real_path.startswith('/api/index.py'):
            real_path = real_path[13:] or '/'
        elif real_path.startswith('/api/index'):
            real_path = real_path[10:] or '/'

        if not real_path:
            real_path = '/'

        environ['PATH_INFO'] = real_path
        return self.wsgi_app(environ, start_response)


# Export for Vercel WSGI
app = VercelPathFixer(app)
