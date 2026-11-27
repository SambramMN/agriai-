"""
🌱 AgriAI Smart Intelligence Platform
Main Flask Application — All Routes
AI + IoT + Multi-ML + Fertilizer Intelligence + Power BI
"""
import os
import json
import csv
import io
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, jsonify, send_file, Response
)
from flask_login import login_required, current_user
from flask_socketio import SocketIO
from flask_cors import CORS

from config import Config
from modules.db_manager import (
    init_db, save_prediction, get_prediction, get_user_history,
    get_all_history, get_dashboard_stats, get_analytics_data,
    get_unread_alerts, get_all_alerts, mark_alert_read, mark_all_alerts_read,
    get_unread_count, save_fertilizer_log, get_all_users, update_user_role,
    delete_user, get_market_data, get_latest_sensor
)
from modules.auth import auth_bp, login_manager
from modules.ml_engine import get_engine
from modules.fertilizer_engine import get_recommendation
from modules.crop_intelligence import get_crop_insights
from modules.iot_manager import process_sensor_data, manual_pump_control, get_iot_dashboard_data
from modules.report_generator import generate_report
from modules.alert_engine import trigger_alert
from modules import serial_reader


# ═══════════════════════════════════════════
# APP FACTORY
# ═══════════════════════════════════════════

app = Flask(__name__)
app.config.from_object(Config)

# Extensions
CORS(app)
# Auto-detect async mode: eventlet for production (Render with USE_EVENTLET=1), threading for local dev/Vercel
IS_VERCEL = os.environ.get('VERCEL') is not None or os.environ.get('VERCEL_ENV') is not None

_async_mode = 'threading'
if os.environ.get('USE_EVENTLET') == '1' and not IS_VERCEL:
    try:
        import eventlet
        eventlet.monkey_patch()
        _async_mode = 'eventlet'
    except Exception:
        _async_mode = 'threading'

socketio = SocketIO(app, cors_allowed_origins="*", async_mode=_async_mode)
login_manager.init_app(app)
app.register_blueprint(auth_bp)


# ── Template Context Processor ──
@app.context_processor
def inject_globals():
    """Inject global variables into all templates."""
    unread = 0
    if hasattr(current_user, 'is_authenticated') and current_user.is_authenticated:
        unread = get_unread_count()
    return {
        'unread_alerts': unread,
        'current_year': datetime.now().year
    }


# ═══════════════════════════════════════════
# MAIN ROUTES
# ═══════════════════════════════════════════

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('auth.login'))


@app.route('/dashboard')
@login_required
def dashboard():
    stats = get_dashboard_stats()
    recent = get_user_history(current_user.id, limit=5)
    alerts = get_unread_alerts(5)
    return render_template('dashboard.html', stats=stats, recent=recent, alerts=alerts)


# ═══════════════════════════════════════════
# PREDICTION
# ═══════════════════════════════════════════

@app.route('/predict', methods=['GET', 'POST'])
@login_required
def predict():
    if request.method == 'POST':
        try:
            # Collect inputs
            inputs = {
                'N': float(request.form.get('nitrogen', 0)),
                'P': float(request.form.get('phosphorus', 0)),
                'K': float(request.form.get('potassium', 0)),
                'temperature': float(request.form.get('temperature', 25)),
                'humidity': float(request.form.get('humidity', 50)),
                'ph': float(request.form.get('ph', 7.0)),
                'rainfall': float(request.form.get('rainfall', 100)),
                'moisture': float(request.form.get('moisture', 50)),
            }
            city = request.form.get('city', current_user.city or '')
            organic_mode = request.form.get('organic_mode') == 'on'

            # ML Prediction
            engine = get_engine()
            results = engine.predict(inputs)

            if 'error' in results:
                flash(results['error'], 'danger')
                return redirect(url_for('predict'))

            # Fertilizer recommendation
            fert_recs = get_recommendation(inputs, organic_mode=organic_mode)
            results['fertilizer_recommendation'] = fert_recs

            # Save to database
            prediction_id = save_prediction(current_user.id, inputs, results, city)

            # Save fertilizer logs
            for f in fert_recs:
                save_fertilizer_log(
                    prediction_id,
                    f['fertilizer_name'],
                    f['type'],
                    f['reason'],
                    f['priority']
                )

            # Trigger alerts for high risk
            if results['risk_level'] == 'High':
                trigger_alert(
                    'high_risk',
                    f"High risk prediction for {results['predicted_crop']}. Soil score: {results['soil_score']}/100",
                    'warning'
                )

            return redirect(url_for('results', prediction_id=prediction_id))

        except Exception as e:
            flash(f'Prediction error: {str(e)}', 'danger')
            return redirect(url_for('predict'))

    return render_template('predict.html')


@app.route('/results/<int:prediction_id>')
@login_required
def results(prediction_id):
    pred = get_prediction(prediction_id)
    if not pred:
        flash('Prediction not found.', 'danger')
        return redirect(url_for('dashboard'))

    # Parse JSON fields
    pred_dict = dict(pred)
    try:
        pred_dict['top3_crops'] = json.loads(pred_dict.get('top3_crops', '[]'))
    except (json.JSONDecodeError, TypeError):
        pred_dict['top3_crops'] = []

    try:
        pred_dict['fertilizer_recommendation'] = json.loads(pred_dict.get('fertilizer_recommendation', '[]'))
    except (json.JSONDecodeError, TypeError):
        pred_dict['fertilizer_recommendation'] = []

    # Get crop insights
    crop_insights = get_crop_insights(pred_dict.get('predicted_crop', ''))

    # Get market data
    market = get_market_data(pred_dict.get('predicted_crop', '').lower())

    return render_template(
        'results.html',
        prediction=pred_dict,
        crop_insights=crop_insights,
        market_data=dict(market) if market else None
    )


# ═══════════════════════════════════════════
# IOT ENDPOINTS
# ═══════════════════════════════════════════

@app.route('/iot')
@login_required
def iot_dashboard():
    data = get_iot_dashboard_data()
    return render_template('iot_dashboard.html', iot_data=data)


@app.route('/iot/data', methods=['POST'])
def iot_data_endpoint():
    """ESP32 posts sensor data here."""
    data = request.get_json(force=True)
    result = process_sensor_data(data)

    # Emit via WebSocket for real-time update
    socketio.emit('sensor_update', result)

    return jsonify(result)


@app.route('/iot/pump', methods=['POST'])
@login_required
def pump_control():
    """Manual pump control."""
    action = request.form.get('action', request.json.get('action', '') if request.is_json else '')
    result = manual_pump_control(action)
    if request.is_json:
        return jsonify(result)
    flash(result['message'], 'success' if result['success'] else 'danger')
    return redirect(url_for('iot_dashboard'))


@app.route('/iot/latest')
def iot_latest():
    """Get latest sensor data as JSON."""
    data = get_iot_dashboard_data()
    return jsonify(data)


# ── Weather Endpoint (Open-Meteo, no API key required) ──

@app.route('/api/weather')
def api_weather():
    """
    Returns current weather for a city using Open-Meteo (free, no API key).
    Query param: ?city=Bangalore
    Returns: {temperature, humidity, rainfall, city_name, country}
    """
    import urllib.request
    import urllib.parse
    import ssl

    city = request.args.get('city', '').strip()
    if not city:
        return jsonify({'error': 'city parameter required'}), 400

    # Common Indian / international city aliases for better geocoding accuracy
    ALIASES = {
        'bangalore': 'Bengaluru',
        'bombay': 'Mumbai',
        'calcutta': 'Kolkata',
        'madras': 'Chennai',
        'mysore': 'Mysuru',
        'mangalore': 'Mangaluru',
        'baroda': 'Vadodara',
        'trivandrum': 'Thiruvananthapuram',
        'cochin': 'Kochi',
        'pondicherry': 'Puducherry',
        'poona': 'Pune',
        'orissa': 'Odisha',
        'benares': 'Varanasi',
        'banaras': 'Varanasi',
    }
    search_query = ALIASES.get(city.lower(), city)

    def _fetch_url(url):
        req = urllib.request.Request(url, headers={'User-Agent': 'AgriAI/1.0'})
        try:
            # Try default verified SSL first
            return urllib.request.urlopen(req, timeout=10)
        except Exception:
            # Fallback to unverified SSL context if OS root certificates are missing/expired
            ctx = ssl._create_unverified_context()
            return urllib.request.urlopen(req, context=ctx, timeout=10)

    try:
        # Step 1: Geocode city name → lat/lon (fetch top 5 to pick best match by population)
        geo_url = ('https://geocoding-api.open-meteo.com/v1/search?name='
                   + urllib.parse.quote(search_query)
                   + '&count=5&language=en&format=json')
        geo_resp = _fetch_url(geo_url)
        geo_data = json.loads(geo_resp.read().decode('utf-8'))

        results = geo_data.get('results')
        if not results:
            return jsonify({'error': f'City "{city}" not found. Try a different spelling.'}), 404

        # Prefer entry with highest population if available
        results_sorted = sorted(results, key=lambda r: (r.get('population') or 0), reverse=True)
        loc = results_sorted[0]

        lat = loc['latitude']
        lon = loc['longitude']
        city_name = loc.get('name', city)
        country = loc.get('country', '')
        admin1 = loc.get('admin1', '')

        # Step 2: Get current weather + daily precipitation
        wx_url = ('https://api.open-meteo.com/v1/forecast'
                  '?latitude=' + str(lat)
                  + '&longitude=' + str(lon)
                  + '&current=temperature_2m,relative_humidity_2m,precipitation'
                  + '&daily=precipitation_sum'
                  + '&timezone=auto&forecast_days=1')
        wx_resp = _fetch_url(wx_url)
        wx = json.loads(wx_resp.read().decode('utf-8'))

        curr = wx.get('current', {})
        daily = wx.get('daily', {})
        rain_sum = (daily.get('precipitation_sum') or [0])[0] or 0.0

        return jsonify({
            'city_name': city_name,
            'admin1': admin1,
            'country': country,
            'temperature': curr.get('temperature_2m'),
            'humidity': curr.get('relative_humidity_2m'),
            'rainfall': round(rain_sum, 1),
        })

    except Exception as e:
        return jsonify({'error': f'Weather lookup failed: {str(e)}'}), 500


# ── ESP32 Direct Endpoints ──
# These are the simple /update and /data endpoints
# your ESP32 firmware should POST/GET to.

@app.route('/update', methods=['POST'])
def esp32_update():
    """
    ESP32 posts sensor data here.
    Expected JSON: {"moisture": 45.2, "temperature": 28.1, "humidity": 65, "ph": 6.8}
    Optional:      {"pump": "ON"} or {"pump": "OFF"}
    """
    data = request.get_json(force=True)
    result = process_sensor_data(data)

    # Emit via WebSocket for real-time dashboard update
    socketio.emit('sensor_update', result)

    return jsonify({
        'status': 'ok',
        'moisture': result['moisture'],
        'temperature': result['temperature'],
        'humidity': result['humidity'],
        'ph': result['ph'],
        'pump': 'ON' if result['pump_state'] else 'OFF',
        'pump_action': result.get('pump_action'),
        'alerts': result.get('alerts', []),
        'timestamp': result['timestamp']
    })


@app.route('/data', methods=['GET'])
def esp32_data():
    """
    Returns latest sensor values + pump state as flat JSON.
    ESP32 or any client can poll this every few seconds.
    """
    from modules.iot_manager import pump_state as _ps
    global _last_moisture_raw
    latest = get_latest_sensor()

    if latest:
        return jsonify({
            'status': 'ok',
            'moisture': latest['moisture'],
            'moisture_raw': _last_moisture_raw if _last_moisture_raw else 0,
            'temperature': latest['temperature'],
            'humidity': latest['humidity'],
            'ph': latest['ph'],
            'pump': 'ON' if _ps['is_on'] else 'OFF',
            'pump_mode': _ps['mode'],
            'timestamp': latest['timestamp']
        })
    else:
        return jsonify({
            'status': 'ok',
            'moisture': 0,
            'moisture_raw': 0,
            'temperature': 0,
            'humidity': 0,
            'ph': 7.0,
            'pump': 'OFF',
            'pump_mode': 'auto',
            'timestamp': None
        })



# ═══════════════════════════════════════════
# USB SERIAL — ESP32 via COM PORT
# ═══════════════════════════════════════════

# Store raw moisture for debugging (not in DB)
_last_moisture_raw = 0

def _serial_data_callback(parsed):
    """Called by serial_reader when sensor data arrives from USB."""
    global _last_moisture_raw
    _last_moisture_raw = parsed.get('moisture_raw', 0)
    result = process_sensor_data(parsed)
    socketio.emit('sensor_update', result)


@app.route('/serial/start', methods=['POST'])
def serial_start():
    """Start reading ESP32 data from USB serial port."""
    port = None
    baud = 115200
    if request.is_json:
        port = request.json.get('port')
        baud = request.json.get('baud', 115200)
    result = serial_reader.start(port=port, baud=baud, callback=_serial_data_callback)
    return jsonify(result)


@app.route('/serial/stop', methods=['POST'])
def serial_stop():
    """Stop serial reader."""
    result = serial_reader.stop()
    return jsonify(result)


@app.route('/serial/status', methods=['GET'])
def serial_status():
    """Get serial connection status and available ports."""
    return jsonify(serial_reader.get_status())


@app.route('/serial/send', methods=['POST'])
def serial_send():
    """Send a raw command to ESP32 via serial."""
    cmd = ''
    if request.is_json:
        cmd = request.json.get('command', '')
    else:
        cmd = request.form.get('command', '')
    if not cmd:
        return jsonify({'success': False, 'message': 'No command provided'})
    result = serial_reader.send_command(cmd)
    return jsonify(result)


# ═══════════════════════════════════════════
# ANALYTICS
# ═══════════════════════════════════════════

@app.route('/analytics')
@login_required
def analytics():
    data = get_analytics_data()
    powerbi_url = Config.POWERBI_EMBED_URL
    market_data = get_market_data()  # All crops
    return render_template('analytics.html', analytics=data, powerbi_url=powerbi_url, market_data=market_data)


@app.route('/api/analytics/data')
@login_required
def analytics_api():
    """JSON API for analytics data."""
    data = get_analytics_data()
    return jsonify(data)


# ═══════════════════════════════════════════
# HISTORY & EXPORT
# ═══════════════════════════════════════════

@app.route('/history')
@login_required
def history():
    if current_user.is_admin:
        records = get_all_history(100)
    else:
        records = get_user_history(current_user.id, 100)
    return render_template('history.html', records=records)


@app.route('/export/csv')
@login_required
def export_csv():
    """Export prediction history as CSV."""
    if current_user.is_admin:
        records = get_all_history(1000)
    else:
        records = get_user_history(current_user.id, 1000)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Crop', 'Confidence', 'Soil Score', 'Yield', 'Risk',
                     'N', 'P', 'K', 'pH', 'Temp', 'Humidity', 'Rainfall', 'Moisture', 'City', 'Date'])

    for r in records:
        writer.writerow([
            r['id'], r['predicted_crop'], r['confidence'], r['soil_score'],
            r['yield_level'], r['risk_level'],
            r['n'], r['p'], r['k'], r['ph'],
            r['temperature'], r['humidity'], r['rainfall'], r['moisture'],
            r['city'], r['created_at']
        ])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename=agriai_history_{datetime.now().strftime("%Y%m%d")}.csv'}
    )


@app.route('/export/pdf/<int:prediction_id>')
@login_required
def export_pdf(prediction_id):
    """Download PDF report for a prediction."""
    pred = get_prediction(prediction_id)
    if not pred:
        flash('Prediction not found.', 'danger')
        return redirect(url_for('history'))

    pred_dict = dict(pred)
    buffer = generate_report(pred_dict)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'AgriAI_Report_{prediction_id}_{datetime.now().strftime("%Y%m%d")}.pdf',
        mimetype='application/pdf'
    )


# ═══════════════════════════════════════════
# ALERTS
# ═══════════════════════════════════════════

@app.route('/alerts')
@login_required
def alerts_page():
    alerts = get_all_alerts(50)
    return render_template('alerts.html', alerts=alerts)


@app.route('/api/alerts/read/<int:alert_id>', methods=['POST'])
@login_required
def read_alert(alert_id):
    mark_alert_read(alert_id)
    return jsonify({'success': True})


@app.route('/api/alerts/read-all', methods=['POST'])
@login_required
def read_all_alerts():
    mark_all_alerts_read()
    return jsonify({'success': True})


# ═══════════════════════════════════════════
# ADMIN
# ═══════════════════════════════════════════

@app.route('/admin')
@login_required
def admin():
    if not current_user.is_admin:
        flash('Admin access required.', 'danger')
        return redirect(url_for('dashboard'))

    users = get_all_users()
    stats = get_dashboard_stats()
    return render_template('admin.html', users=users, stats=stats)


@app.route('/admin/user/<int:user_id>/role', methods=['POST'])
@login_required
def change_role(user_id):
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403

    role = request.form.get('role', 'user')
    update_user_role(user_id, role)
    flash(f'User role updated to {role}.', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/user/<int:user_id>/delete', methods=['POST'])
@login_required
def delete_user_route(user_id):
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403

    if user_id == current_user.id:
        flash('Cannot delete your own account.', 'danger')
        return redirect(url_for('admin'))

    delete_user(user_id)
    flash('User deleted.', 'success')
    return redirect(url_for('admin'))


# ═══════════════════════════════════════════
# WEBSOCKET EVENTS
# ═══════════════════════════════════════════

@socketio.on('connect')
def handle_connect():
    print('[WS] Client connected')


@socketio.on('disconnect')
def handle_disconnect():
    print('[WS] Client disconnected')


@socketio.on('request_pump')
def handle_pump_request(data):
    action = data.get('action', 'OFF')
    result = manual_pump_control(action)
    socketio.emit('pump_response', result)


# ═══════════════════════════════════════════
# STARTUP
# ═══════════════════════════════════════════

if __name__ == '__main__':
    # Initialize database
    init_db()

    # Seed data if needed
    from seed_data import run_seed
    run_seed()

    port = int(os.environ.get('PORT', 5001))
    print("\n" + "=" * 60)
    print("[AgriAI] Smart Intelligence Platform")
    print("   AI + IoT + Multi-ML + Fertilizer Intelligence")
    print("=" * 60)
    print(f"   URL:   http://localhost:{port}")
    print("   Admin: admin / admin123")
    print("   Demo:  demo / demo123")
    print("=" * 60)

    # ── Auto-start USB Serial Reader ──
    # Wrapped in try/except so serial issues never prevent server startup
    try:
        print("\n[Serial] Scanning for ESP32 on USB...")
        serial_result = serial_reader.start(callback=_serial_data_callback)
        if serial_result['success']:
            print(f"[Serial] OK: {serial_result['message']}")
        else:
            print(f"[Serial] WARN: {serial_result['message']}")
            print("[Serial]    -> Connect ESP32 via USB and click 'Start Connection' on dashboard")
    except Exception as e:
        print(f"[Serial] ERROR during auto-start (non-fatal): {e}")
        print("[Serial]    -> You can manually start serial from the IoT Dashboard")

    print()
    print("=" * 60)
    print(f"  Server running on http://localhost:{port}")
    print("=" * 60)
    print()

    try:
        socketio.run(app, debug=True, host='0.0.0.0', port=port, allow_unsafe_werkzeug=True, use_reloader=False)
    except OSError:
        port = 8080
        print(f"Port busy/restricted, falling back to port {port}")
        socketio.run(app, debug=True, host='0.0.0.0', port=port, allow_unsafe_werkzeug=True, use_reloader=False)


