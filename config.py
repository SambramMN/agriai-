"""
AgriAI Smart Intelligence Platform — Configuration
"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


IS_VERCEL = os.environ.get('VERCEL') is not None or os.environ.get('VERCEL_ENV') is not None


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'agriai-secret-key-change-in-production-2024')
    DATABASE_PATH = '/tmp/agriai.db' if IS_VERCEL else os.path.join(BASE_DIR, 'database', 'agriai.db')
    MODEL_PATH = os.path.join(BASE_DIR, 'models', 'crop_model.pkl')
    SCALER_PATH = os.path.join(BASE_DIR, 'models', 'scaler.pkl')
    ENCODER_PATH = os.path.join(BASE_DIR, 'models', 'label_encoder.pkl')
    DATA_PATH = os.path.join(BASE_DIR, 'data', 'Crop_recommendation.csv')

    # IoT Settings
    MOISTURE_THRESHOLD_LOW = 30  # Below this → auto irrigation ON
    MOISTURE_THRESHOLD_HIGH = 70  # Above this → auto irrigation OFF
    PH_MIN_NORMAL = 5.5
    PH_MAX_NORMAL = 8.0
    SENSOR_INTERVAL_SECONDS = 10

    # Email Settings (configure with your SMTP)
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_USE_TLS = True

    # Twilio SMS (configure with your account)
    TWILIO_SID = os.environ.get('TWILIO_SID', '')
    TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', '')
    TWILIO_PHONE = os.environ.get('TWILIO_PHONE', '')
    ALERT_PHONE = os.environ.get('ALERT_PHONE', '')

    # Power BI
    POWERBI_EMBED_URL = os.environ.get('POWERBI_EMBED_URL', '')
