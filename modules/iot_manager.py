"""
AgriAI — IoT Manager
Handles ESP32 sensor data ingestion, auto-irrigation logic, and pump control.
"""
import json
from datetime import datetime
from modules.db_manager import (
    save_sensor_log, get_latest_sensor, save_pump_log,
    save_alert, get_sensor_history, get_pump_logs
)
from config import Config


def _debug(msg):
    """Print debug log with timestamp."""
    ts = datetime.now().strftime('%H:%M:%S')
    try:
        print(f'[IoT {ts}] {msg}')
    except UnicodeEncodeError:
        print(f'[IoT {ts}] {msg}'.encode('ascii', errors='replace').decode('ascii'))


def _send_pump_command(action):
    """Send PUMP_ON or PUMP_OFF to ESP32 via serial."""
    from modules import serial_reader
    cmd = 'PUMP_ON' if action.upper() == 'ON' else 'PUMP_OFF'
    result = serial_reader.send_command(cmd)
    _debug(f'Serial command "{cmd}" -> {result}')
    return result


# Global pump state
pump_state = {
    'is_on': False,
    'last_on_time': None,
    'mode': 'auto'  # 'auto' or 'manual'
}


def process_sensor_data(data):
    """
    Process incoming sensor data from ESP32.
    data: dict with moisture, ph, temperature, humidity
    Returns: dict with processed data and any triggered actions.
    """
    moisture = float(data.get('moisture', 0))
    ph = float(data.get('ph', 7.0))
    temperature = float(data.get('temperature', 25))
    humidity = float(data.get('humidity', 50))

    _debug(f'Sensor -> moisture={moisture:.1f}  temp={temperature:.1f}  hum={humidity:.1f}  pH={ph:.2f}')

    # Save to database
    save_sensor_log(moisture, ph, temperature, humidity)

    result = {
        'moisture': round(moisture, 1),
        'ph': round(ph, 2),
        'temperature': round(temperature, 1),
        'humidity': round(humidity, 1),
        'timestamp': datetime.now().isoformat(),
        'alerts': [],
        'pump_action': None
    }

    # ── Check for alerts ──
    if moisture < Config.MOISTURE_THRESHOLD_LOW:
        alert_msg = f"⚠️ Low moisture detected: {moisture:.1f}% (threshold: {Config.MOISTURE_THRESHOLD_LOW}%)"
        save_alert('moisture_low', alert_msg, 'warning')
        result['alerts'].append({'type': 'moisture_low', 'message': alert_msg})

    if ph < Config.PH_MIN_NORMAL:
        alert_msg = f"⚠️ Abnormal pH detected: {ph:.2f} (too acidic, normal range: {Config.PH_MIN_NORMAL}-{Config.PH_MAX_NORMAL})"
        save_alert('ph_abnormal', alert_msg, 'warning')
        result['alerts'].append({'type': 'ph_abnormal', 'message': alert_msg})
    elif ph > Config.PH_MAX_NORMAL:
        alert_msg = f"⚠️ Abnormal pH detected: {ph:.2f} (too alkaline, normal range: {Config.PH_MIN_NORMAL}-{Config.PH_MAX_NORMAL})"
        save_alert('ph_abnormal', alert_msg, 'warning')
        result['alerts'].append({'type': 'ph_abnormal', 'message': alert_msg})

    if temperature > 45:
        alert_msg = f"🔥 Extreme temperature detected: {temperature:.1f}°C"
        save_alert('temp_extreme', alert_msg, 'critical')
        result['alerts'].append({'type': 'temp_extreme', 'message': alert_msg})

    # ── Auto-irrigation logic ──
    _debug(f'Pump check -> mode={pump_state["mode"]}  is_on={pump_state["is_on"]}  '
           f'moisture={moisture:.1f}  LOW={Config.MOISTURE_THRESHOLD_LOW}  HIGH={Config.MOISTURE_THRESHOLD_HIGH}')

    if pump_state['mode'] == 'auto':
        if moisture < Config.MOISTURE_THRESHOLD_LOW and not pump_state['is_on']:
            # Turn pump ON
            _debug(f'AUTO-ON: moisture {moisture:.1f}% < threshold {Config.MOISTURE_THRESHOLD_LOW}% -> turning pump ON')
            result['pump_action'] = 'ON'
            pump_state['is_on'] = True
            pump_state['last_on_time'] = datetime.now()
            save_pump_log('ON', 'auto', moisture)
            save_alert('auto_irrigation', f"🚿 Auto-irrigation activated. Moisture at {moisture:.1f}%", 'info')
            _send_pump_command('ON')

        elif moisture > Config.MOISTURE_THRESHOLD_HIGH and pump_state['is_on']:
            # Turn pump OFF
            _debug(f'AUTO-OFF: moisture {moisture:.1f}% > threshold {Config.MOISTURE_THRESHOLD_HIGH}% -> turning pump OFF')
            duration = 0
            if pump_state['last_on_time']:
                duration = int((datetime.now() - pump_state['last_on_time']).total_seconds())
            result['pump_action'] = 'OFF'
            pump_state['is_on'] = False
            save_pump_log('OFF', 'auto', moisture, duration)
            _send_pump_command('OFF')
        else:
            _debug(f'No pump change (moisture in range or pump already in correct state)')
    else:
        _debug(f'Pump in MANUAL mode — skipping auto-irrigation logic')

    result['pump_state'] = pump_state['is_on']
    result['pump_mode'] = pump_state['mode']

    _debug(f'Result -> pump_state={result["pump_state"]}  pump_action={result["pump_action"]}')

    return result


def manual_pump_control(action):
    """
    Manually control the water pump.
    action: 'ON' or 'OFF'
    Returns: dict with pump state.
    """
    _debug(f'Manual pump control: action={action}')
    latest = get_latest_sensor()
    moisture = latest['moisture'] if latest else 0

    if action.upper() == 'ON':
        pump_state['is_on'] = True
        pump_state['last_on_time'] = datetime.now()
        pump_state['mode'] = 'manual'
        save_pump_log('ON', 'manual', moisture)
        _send_pump_command('ON')
        _debug('Manual pump ON -> serial command sent')
        return {'success': True, 'pump_state': True, 'message': 'Pump turned ON manually.'}

    elif action.upper() == 'OFF':
        duration = 0
        if pump_state['last_on_time']:
            duration = int((datetime.now() - pump_state['last_on_time']).total_seconds())
        pump_state['is_on'] = False
        pump_state['mode'] = 'auto'
        save_pump_log('OFF', 'manual', moisture, duration)
        _send_pump_command('OFF')
        _debug('Manual pump OFF -> serial command sent, mode back to auto')
        return {'success': True, 'pump_state': False, 'message': 'Pump turned OFF. Switched back to auto mode.'}

    _debug(f'Invalid pump action: {action}')
    return {'success': False, 'message': 'Invalid action. Use ON or OFF.'}


def set_mode(mode):
    """Set pump control mode: 'auto' or 'manual'."""
    if mode in ('auto', 'manual'):
        pump_state['mode'] = mode
        return {'success': True, 'mode': mode}
    return {'success': False, 'message': 'Invalid mode.'}


def get_iot_dashboard_data():
    """Get all data needed for IoT dashboard."""
    latest = get_latest_sensor()
    sensor_history = get_sensor_history(50)
    pump_logs_data = get_pump_logs(20)

    return {
        'latest_sensor': dict(latest) if latest else {
            'moisture': 0, 'ph': 7.0, 'temperature': 25, 'humidity': 50
        },
        'sensor_history': sensor_history,
        'pump_logs': pump_logs_data,
        'pump_state': pump_state['is_on'],
        'pump_mode': pump_state['mode'],
    }
