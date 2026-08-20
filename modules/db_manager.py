"""
AgriAI — Database Manager
Handles all SQLite operations: schema creation, CRUD for all 6+ tables.
"""
import sqlite3
import os
import json
from datetime import datetime

from config import Config


def get_raw_db():
    """Get direct database connection without auto-init check."""
    os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def get_db():
    """Get a database connection, auto-initializing tables and seed if missing."""
    conn = get_raw_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        if not cursor.fetchone():
            conn.close()
            init_db()
            try:
                from seed_data import run_seed
                run_seed()
            except Exception as e:
                print("[DB] Auto-seed warning:", e)
            conn = get_raw_db()
    except Exception as e:
        print("[DB] Auto-check error:", e)
    return conn


def init_db():
    """Initialize all database tables."""
    conn = get_raw_db()
    cursor = conn.cursor()

    # ── Users ──
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            city TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Prediction History ──
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            n REAL, p REAL, k REAL, ph REAL,
            temperature REAL, humidity REAL, rainfall REAL, moisture REAL,
            predicted_crop TEXT,
            confidence REAL,
            top3_crops TEXT,
            yield_level TEXT,
            risk_level TEXT,
            soil_score REAL,
            fertilizer_recommendation TEXT,
            ai_explanation TEXT,
            city TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    # ── Sensor Logs ──
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sensor_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            moisture REAL,
            ph REAL,
            temperature REAL,
            humidity REAL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Pump Logs ──
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pump_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT,
            trigger_type TEXT,
            moisture_at_trigger REAL,
            duration_seconds INTEGER DEFAULT 0,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Alerts ──
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_type TEXT,
            message TEXT,
            severity TEXT DEFAULT 'info',
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Market Data ──
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS market_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crop TEXT,
            market_price REAL,
            demand_level TEXT,
            season TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ── Fertilizer Logs ──
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fertilizer_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prediction_id INTEGER,
            fertilizer_name TEXT,
            fertilizer_type TEXT,
            reason TEXT,
            priority TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (prediction_id) REFERENCES history(id)
        )
    ''')

    conn.commit()
    conn.close()
    print("[DB] All tables initialized successfully.")


# ═══════════════════════════════════════════
# USER OPERATIONS
# ═══════════════════════════════════════════

def create_user(username, email, password_hash, role='user', city=''):
    conn = get_db()
    try:
        conn.execute(
            'INSERT INTO users (username, email, password_hash, role, city) VALUES (?, ?, ?, ?, ?)',
            (username, email, password_hash, role, city)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_user_by_username(username):
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    return user


def get_user_by_id(user_id):
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return user


def get_user_by_email(email):
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
    conn.close()
    return user


def get_all_users():
    conn = get_db()
    users = conn.execute('SELECT id, username, email, role, city, created_at FROM users ORDER BY created_at DESC').fetchall()
    conn.close()
    return users


def update_user_role(user_id, role):
    conn = get_db()
    conn.execute('UPDATE users SET role = ? WHERE id = ?', (role, user_id))
    conn.commit()
    conn.close()


def delete_user(user_id):
    conn = get_db()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()


def get_user_count():
    conn = get_db()
    count = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    conn.close()
    return count


# ═══════════════════════════════════════════
# HISTORY OPERATIONS
# ═══════════════════════════════════════════

def save_prediction(user_id, inputs, results, city=''):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO history (
            user_id, n, p, k, ph, temperature, humidity, rainfall, moisture,
            predicted_crop, confidence, top3_crops, yield_level, risk_level,
            soil_score, fertilizer_recommendation, ai_explanation, city
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        user_id,
        inputs['N'], inputs['P'], inputs['K'], inputs['ph'],
        inputs['temperature'], inputs['humidity'], inputs['rainfall'], inputs['moisture'],
        results['predicted_crop'],
        results['confidence'],
        json.dumps(results['top3_crops']),
        results['yield_level'],
        results['risk_level'],
        results['soil_score'],
        json.dumps(results['fertilizer_recommendation']),
        results['ai_explanation'],
        city
    ))
    prediction_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return prediction_id


def get_prediction(prediction_id):
    conn = get_db()
    pred = conn.execute('SELECT * FROM history WHERE id = ?', (prediction_id,)).fetchone()
    conn.close()
    return pred


def get_user_history(user_id, limit=50):
    conn = get_db()
    history = conn.execute(
        'SELECT * FROM history WHERE user_id = ? ORDER BY created_at DESC LIMIT ?',
        (user_id, limit)
    ).fetchall()
    conn.close()
    return history


def get_all_history(limit=100):
    conn = get_db()
    history = conn.execute(
        'SELECT h.*, u.username FROM history h LEFT JOIN users u ON h.user_id = u.id ORDER BY h.created_at DESC LIMIT ?',
        (limit,)
    ).fetchall()
    conn.close()
    return history


def get_prediction_count():
    conn = get_db()
    count = conn.execute('SELECT COUNT(*) FROM history').fetchone()[0]
    conn.close()
    return count


def get_avg_soil_score():
    conn = get_db()
    result = conn.execute('SELECT AVG(soil_score) FROM history').fetchone()[0]
    conn.close()
    return round(result, 1) if result else 0


def get_top_crop():
    conn = get_db()
    result = conn.execute(
        'SELECT predicted_crop, COUNT(*) as cnt FROM history GROUP BY predicted_crop ORDER BY cnt DESC LIMIT 1'
    ).fetchone()
    conn.close()
    return result['predicted_crop'] if result else 'N/A'


def get_high_risk_count():
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM history WHERE risk_level = 'High'").fetchone()[0]
    conn.close()
    return count


def get_crop_distribution():
    conn = get_db()
    data = conn.execute(
        'SELECT predicted_crop, COUNT(*) as cnt FROM history GROUP BY predicted_crop ORDER BY cnt DESC LIMIT 10'
    ).fetchall()
    conn.close()
    return [dict(row) for row in data]


def get_city_distribution():
    conn = get_db()
    data = conn.execute(
        "SELECT city, COUNT(*) as cnt FROM history WHERE city != '' GROUP BY city ORDER BY cnt DESC LIMIT 10"
    ).fetchall()
    conn.close()
    return [dict(row) for row in data]


def get_soil_score_trend(limit=30):
    conn = get_db()
    data = conn.execute(
        'SELECT soil_score, created_at FROM history ORDER BY created_at DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in reversed(data)]


def get_risk_distribution():
    conn = get_db()
    data = conn.execute(
        'SELECT risk_level, COUNT(*) as cnt FROM history GROUP BY risk_level'
    ).fetchall()
    conn.close()
    return [dict(row) for row in data]


def get_yield_distribution():
    conn = get_db()
    data = conn.execute(
        'SELECT yield_level, COUNT(*) as cnt FROM history GROUP BY yield_level'
    ).fetchall()
    conn.close()
    return [dict(row) for row in data]


def get_confidence_trend(limit=30):
    conn = get_db()
    data = conn.execute(
        'SELECT confidence, created_at FROM history ORDER BY created_at DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in reversed(data)]


# ═══════════════════════════════════════════
# SENSOR LOG OPERATIONS
# ═══════════════════════════════════════════

def save_sensor_log(moisture, ph, temperature, humidity):
    conn = get_db()
    conn.execute(
        'INSERT INTO sensor_logs (moisture, ph, temperature, humidity) VALUES (?, ?, ?, ?)',
        (moisture, ph, temperature, humidity)
    )
    conn.commit()
    conn.close()


def get_latest_sensor():
    conn = get_db()
    log = conn.execute('SELECT * FROM sensor_logs ORDER BY timestamp DESC LIMIT 1').fetchone()
    conn.close()
    return log


def get_sensor_history(limit=100):
    conn = get_db()
    logs = conn.execute(
        'SELECT * FROM sensor_logs ORDER BY timestamp DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in logs]


def get_avg_moisture():
    conn = get_db()
    result = conn.execute('SELECT AVG(moisture) FROM sensor_logs').fetchone()[0]
    conn.close()
    return round(result, 1) if result else 0


def get_moisture_trend(limit=50):
    conn = get_db()
    data = conn.execute(
        'SELECT moisture, timestamp FROM sensor_logs ORDER BY timestamp DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in reversed(data)]


def get_ph_trend(limit=50):
    conn = get_db()
    data = conn.execute(
        'SELECT ph, timestamp FROM sensor_logs ORDER BY timestamp DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in reversed(data)]


def get_temp_humidity_trend(limit=50):
    conn = get_db()
    data = conn.execute(
        'SELECT temperature, humidity, timestamp FROM sensor_logs ORDER BY timestamp DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in reversed(data)]


# ═══════════════════════════════════════════
# PUMP LOG OPERATIONS
# ═══════════════════════════════════════════

def save_pump_log(action, trigger_type, moisture_at_trigger, duration=0):
    conn = get_db()
    conn.execute(
        'INSERT INTO pump_logs (action, trigger_type, moisture_at_trigger, duration_seconds) VALUES (?, ?, ?, ?)',
        (action, trigger_type, moisture_at_trigger, duration)
    )
    conn.commit()
    conn.close()


def get_pump_logs(limit=50):
    conn = get_db()
    logs = conn.execute(
        'SELECT * FROM pump_logs ORDER BY timestamp DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in logs]


def get_pump_activation_count():
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM pump_logs WHERE action = 'ON'").fetchone()[0]
    conn.close()
    return count


def get_total_water_duration():
    conn = get_db()
    result = conn.execute('SELECT SUM(duration_seconds) FROM pump_logs').fetchone()[0]
    conn.close()
    return result or 0


def get_pump_usage_trend(limit=30):
    conn = get_db()
    data = conn.execute(
        "SELECT action, trigger_type, moisture_at_trigger, duration_seconds, timestamp FROM pump_logs ORDER BY timestamp DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in reversed(data)]


# ═══════════════════════════════════════════
# ALERT OPERATIONS
# ═══════════════════════════════════════════

def save_alert(alert_type, message, severity='info'):
    conn = get_db()
    conn.execute(
        'INSERT INTO alerts (alert_type, message, severity) VALUES (?, ?, ?)',
        (alert_type, message, severity)
    )
    conn.commit()
    conn.close()


def get_unread_alerts(limit=20):
    conn = get_db()
    alerts = conn.execute(
        'SELECT * FROM alerts WHERE is_read = 0 ORDER BY created_at DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in alerts]


def get_all_alerts(limit=50):
    conn = get_db()
    alerts = conn.execute(
        'SELECT * FROM alerts ORDER BY created_at DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in alerts]


def mark_alert_read(alert_id):
    conn = get_db()
    conn.execute('UPDATE alerts SET is_read = 1 WHERE id = ?', (alert_id,))
    conn.commit()
    conn.close()


def mark_all_alerts_read():
    conn = get_db()
    conn.execute('UPDATE alerts SET is_read = 1')
    conn.commit()
    conn.close()


def get_unread_count():
    conn = get_db()
    count = conn.execute('SELECT COUNT(*) FROM alerts WHERE is_read = 0').fetchone()[0]
    conn.close()
    return count


# ═══════════════════════════════════════════
# MARKET DATA OPERATIONS
# ═══════════════════════════════════════════

def get_market_data(crop=None):
    conn = get_db()
    if crop:
        data = conn.execute('SELECT * FROM market_data WHERE crop = ?', (crop,)).fetchone()
    else:
        data = conn.execute('SELECT * FROM market_data ORDER BY crop').fetchall()
        data = [dict(row) for row in data]
    conn.close()
    return data


# ═══════════════════════════════════════════
# FERTILIZER LOG OPERATIONS
# ═══════════════════════════════════════════

def save_fertilizer_log(prediction_id, fertilizer_name, fertilizer_type, reason, priority):
    conn = get_db()
    conn.execute(
        'INSERT INTO fertilizer_logs (prediction_id, fertilizer_name, fertilizer_type, reason, priority) VALUES (?, ?, ?, ?, ?)',
        (prediction_id, fertilizer_name, fertilizer_type, reason, priority)
    )
    conn.commit()
    conn.close()


def get_fertilizer_stats():
    conn = get_db()
    data = conn.execute(
        'SELECT fertilizer_name, fertilizer_type, COUNT(*) as cnt FROM fertilizer_logs GROUP BY fertilizer_name ORDER BY cnt DESC'
    ).fetchall()
    conn.close()
    return [dict(row) for row in data]


def get_fertilizer_type_stats():
    conn = get_db()
    data = conn.execute(
        'SELECT fertilizer_type, COUNT(*) as cnt FROM fertilizer_logs GROUP BY fertilizer_type'
    ).fetchall()
    conn.close()
    return [dict(row) for row in data]


# ═══════════════════════════════════════════
# ANALYTICS AGGREGATIONS
# ═══════════════════════════════════════════

def get_dashboard_stats():
    """Get all stats needed for the main dashboard."""
    return {
        'total_predictions': get_prediction_count(),
        'avg_soil_score': get_avg_soil_score(),
        'avg_moisture': get_avg_moisture(),
        'pump_activations': get_pump_activation_count(),
        'high_risk_alerts': get_high_risk_count(),
        'top_crop': get_top_crop(),
        'unread_alerts': get_unread_count(),
        'total_users': get_user_count(),
    }


def get_analytics_data():
    """Get all analytics data for charts."""
    return {
        'crop_distribution': get_crop_distribution(),
        'city_distribution': get_city_distribution(),
        'soil_score_trend': get_soil_score_trend(),
        'risk_distribution': get_risk_distribution(),
        'yield_distribution': get_yield_distribution(),
        'confidence_trend': get_confidence_trend(),
        'moisture_trend': get_moisture_trend(),
        'ph_trend': get_ph_trend(),
        'temp_humidity': get_temp_humidity_trend(),
        'pump_usage': get_pump_usage_trend(),
        'fertilizer_stats': get_fertilizer_stats(),
        'fertilizer_type_stats': get_fertilizer_type_stats(),
        'dashboard_stats': get_dashboard_stats(),
    }


if __name__ == '__main__':
    init_db()
    print("[DB] Database initialized at:", Config.DATABASE_PATH)
