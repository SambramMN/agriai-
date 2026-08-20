import os
import sys
import urllib.parse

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


# WSGI Middleware to fix Vercel PATH_INFO and SCRIPT_NAME for Flask routing
class VercelPathFixer:
    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        query_string = environ.get('QUERY_STRING', '')
        qs_params = urllib.parse.parse_qs(query_string)

        if 'path' in qs_params and qs_params['path']:
            path_val = qs_params['path'][0]
            if not path_val.startswith('/'):
                path_val = '/' + path_val
            environ['PATH_INFO'] = path_val
            del qs_params['path']
            environ['QUERY_STRING'] = urllib.parse.urlencode(qs_params, doseq=True)
        else:
            path_info = environ.get('PATH_INFO', '')
            if path_info.startswith('/api/index.py'):
                path_info = path_info[13:] or '/'
            elif path_info.startswith('/api/index'):
                path_info = path_info[10:] or '/'
            environ['PATH_INFO'] = path_info or '/'

        environ['SCRIPT_NAME'] = ''
        return self.wsgi_app(environ, start_response)


# Export for Vercel WSGI
app = VercelPathFixer(app)
