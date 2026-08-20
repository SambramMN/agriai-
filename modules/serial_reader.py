"""
AgriAI - USB Serial Reader
Reads ESP32 sensor data from USB serial port (COM port).
No WiFi or Arduino IDE needed during demo.
Runs as a background thread inside Flask.
"""
try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    serial = None
    HAS_SERIAL = False

import json
import re
import threading
import time
import sys
from datetime import datetime


# ===================================================
# Global State
# ===================================================

_serial_thread = None
_serial_conn = None
_running = False
_lock = threading.Lock()
_callback = None

_status = {
    'connected': False,
    'port': None,
    'baud': 115200,
    'error': None,
    'last_line': None,
    'readings_count': 0,
}

# Accumulator for multi-line sensor blocks
_block = {}


# ===================================================
# Port Detection
# ===================================================

def get_available_ports():
    """List all available COM ports."""
    if not HAS_SERIAL:
        return []
    ports = serial.tools.list_ports.comports()
    result = [{'port': p.device, 'desc': p.description, 'hwid': p.hwid} for p in ports]
    if not result:
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DEVICEMAP\SERIALCOMM')
            i = 0
            while True:
                try:
                    name, value, _ = winreg.EnumValue(key, i)
                    result.append({'port': value, 'desc': name, 'hwid': ''})
                    i += 1
                except OSError:
                    break
            winreg.CloseKey(key)
        except Exception:
            pass
    return result


def find_esp32_port():
    """Auto-detect ESP32 COM port."""
    if not HAS_SERIAL:
        return None
    ports = serial.tools.list_ports.comports()
    for p in ports:
        desc = (p.description or '').lower()
        hwid = (p.hwid or '').lower()
        if any(kw in desc for kw in [
            'cp210', 'cp2102', 'ch340', 'ch9102', 'ch910',
            'esp32', 'silicon labs', 'usb-serial', 'usb serial',
            'ft232', 'ftdi', 'uart'
        ]):
            return p.device
        if any(vid in hwid for vid in ['10c4', '1a86', '303a', '0403']):
            return p.device
    if ports:
        return ports[0].device
    return None


def _check_driver_status():
    """Check if ESP32 USB chip is present but driver missing."""
    try:
        import subprocess
        result = subprocess.run(
            ['powershell', '-Command',
             "Get-PnpDevice | Where-Object { $_.InstanceId -match 'VID_10C4|VID_1A86|VID_303A|VID_0403|VID_067B' } "
             "| Select-Object Status, FriendlyName, InstanceId | ConvertTo-Json"],
            capture_output=True, text=True, timeout=10
        )
        if result.stdout.strip():
            data = json.loads(result.stdout)
            if isinstance(data, dict):
                data = [data]
            for dev in data:
                name = dev.get('FriendlyName', '')
                status = dev.get('Status', '')
                if any(kw in name.lower() for kw in ['cp210', 'ch340', 'ch910', 'uart', 'serial', 'bridge']):
                    return {
                        'found': True,
                        'driver_ok': status == 'OK',
                        'status': status,
                        'chip_name': name,
                    }
    except Exception:
        pass
    return {'found': False, 'driver_ok': False, 'chip_name': None, 'status': None}


# ===================================================
# Multi-line Block Parser
# Handles the actual ESP32 firmware output format:
#
#   ===== SENSOR DATA =====
#   Moisture Raw: 4095
#   Moisture %: 0
#   pH: 12.35
#   Temp: 33.30
#   Humidity: 33.00
#   Motor State: ON
#   ========================
# ===================================================

def _process_line(line):
    """
    Process one serial line. Accumulates multi-line blocks.
    Returns parsed dict when a complete block is found, else None.
    Also handles single-line JSON and [DATA] formats.
    """
    global _block
    line = line.strip()
    if not line:
        return None

    # -- Single-line JSON format --
    if line.startswith('{'):
        try:
            data = json.loads(line)
            if any(k in data for k in ('moisture', 'temperature', 'humidity', 'ph')):
                raw_ph = float(data.get('ph', 7.0))
                cal_ph = max(0.0, min(14.0, (raw_ph * 1.0) + (-7.0)))  # Same calibration
                return {
                    'moisture': float(data.get('moisture', 0)),
                    'temperature': float(data.get('temperature', 0)),
                    'humidity': float(data.get('humidity', 0)),
                    'ph': round(cal_ph, 2),
                    'pump': 'ON' if data.get('pump', '').upper() == 'ON' else 'OFF',
                }
        except (json.JSONDecodeError, ValueError, TypeError):
            pass

    # -- Single-line [DATA] format --
    if '[DATA]' in line:
        m = re.search(r'Moisture=([\d.]+)', line)
        t = re.search(r'Temp=([\d.]+)', line)
        h = re.search(r'Humidity=([\d.]+)', line)
        p = re.search(r'pH=([\d.]+)', line)
        if m or t or h or p:
            return {
                'moisture': float(m.group(1)) if m else 0,
                'temperature': float(t.group(1)) if t else 0,
                'humidity': float(h.group(1)) if h else 0,
                'ph': float(p.group(1)) if p else 7.0,
                'pump': 'OFF',
            }

    # -- Multi-line block format (actual ESP32 firmware) --
    # Start of block
    if 'SENSOR DATA' in line:
        _block = {}
        return None

    # End of block -> emit parsed data
    if line.startswith('=====') or line.startswith('===='):
        if _block and ('moisture' in _block or 'temperature' in _block):
            result = {
                'moisture': _block.get('moisture', 0),
                'moisture_raw': _block.get('moisture_raw', 0),
                'temperature': _block.get('temperature', 0),
                'humidity': _block.get('humidity', 0),
                'ph': _block.get('ph', 7.0),
                'pump': _block.get('pump', 'OFF'),
            }
            _block = {}
            return result
        return None

    # Parse individual lines within a block

    # "Moisture Raw: 4095" -> use this for proper calibration
    m = re.match(r'Moisture\s*Raw\s*:\s*([\d.]+)', line)
    if m:
        raw = float(m.group(1))
        _block['moisture_raw'] = raw
        # Calibration: adjust these for your sensor
        # Typical capacitive sensor: air/dry ~3500, water/wet ~1200
        # Typical resistive sensor:  air/dry ~4095, water/wet ~0
        DRY_VALUE = 4095   # ADC reading in dry air
        WET_VALUE = 1000   # ADC reading in water
        if DRY_VALUE != WET_VALUE:
            pct = (DRY_VALUE - raw) / (DRY_VALUE - WET_VALUE) * 100.0
        else:
            pct = 0
        pct = max(0, min(100, pct))  # clamp 0-100
        _block['moisture'] = round(pct, 1)
        return None

    # "Moisture %: 0" -> skip (ESP32's calculation is wrong, we recalculate from raw)
    if re.match(r'Moisture\s*%\s*:', line):
        return None

    # "pH: 12.35"
    m = re.match(r'pH\s*:\s*([\d.]+)', line, re.IGNORECASE)
    if m:
        raw_ph = float(m.group(1))
        # ── pH Calibration (Python-side) ──
        # If your sensor reads too high/low, adjust these:
        PH_OFFSET = -7.0    # Calibrated: acid pH4 buffer raw=11.0 → 11.0-7.0 = 4.0
        PH_SCALE  = 1.0     # Multiply factor (1.0 = no scaling)
        calibrated_ph = (raw_ph * PH_SCALE) + PH_OFFSET
        calibrated_ph = max(0.0, min(14.0, calibrated_ph))  # Clamp 0-14
        _block['ph'] = round(calibrated_ph, 2)
        return None

    # "Temp: 33.30"
    m = re.match(r'Temp(?:erature)?\s*:\s*([\d.]+)', line, re.IGNORECASE)
    if m:
        _block['temperature'] = float(m.group(1))
        return None

    # "Humidity: 33.00"
    m = re.match(r'Humidity\s*:\s*([\d.]+)', line, re.IGNORECASE)
    if m:
        _block['humidity'] = float(m.group(1))
        return None

    # "Motor State: ON" or "Pump: ON"
    m = re.match(r'(?:Motor\s*State|Pump(?:\s*Status)?)\s*:\s*(\w+)', line, re.IGNORECASE)
    if m:
        _block['pump'] = m.group(1).upper()
        return None

    return None


# ===================================================
# Background Reader Thread
# ===================================================

def _reader_loop(port, baud):
    """Background thread: reads serial data continuously."""
    global _serial_conn, _running, _status

    try:
        _serial_conn = serial.Serial(port, baud, timeout=2)
        time.sleep(2)  # Wait for ESP32 reset

        with _lock:
            _status['connected'] = True
            _status['port'] = port
            _status['baud'] = baud
            _status['error'] = None

        _safe_print(f"[Serial] Connected to {port} at {baud} baud")
        _safe_print(f"[Serial] Waiting for sensor data...")

        while _running:
            try:
                if _serial_conn and _serial_conn.in_waiting > 0:
                    raw = _serial_conn.readline()
                    try:
                        line = raw.decode('ascii', errors='replace').strip()
                    except Exception:
                        continue

                    if not line:
                        continue

                    with _lock:
                        _status['last_line'] = line

                    parsed = _process_line(line)
                    if parsed:
                        with _lock:
                            _status['readings_count'] += 1

                        if _callback:
                            try:
                                _callback(parsed)
                            except Exception as e:
                                _safe_print(f"[Serial] Callback error: {e}")

                        _safe_print(
                            f"[Serial] #{_status['readings_count']} "
                            f"M={parsed['moisture']}% "
                            f"T={parsed['temperature']}C "
                            f"H={parsed['humidity']}% "
                            f"pH={parsed['ph']} "
                            f"Pump={parsed.get('pump', '?')}"
                        )
                else:
                    time.sleep(0.05)

            except serial.SerialException as e:
                _safe_print(f"[Serial] Read error: {e}")
                with _lock:
                    _status['connected'] = False
                    _status['error'] = str(e)
                break
            except Exception as e:
                _safe_print(f"[Serial] Error: {e}")
                time.sleep(0.5)

    except serial.SerialException as e:
        _safe_print(f"[Serial] Connection failed: {e}")
        with _lock:
            _status['connected'] = False
            _status['error'] = str(e)
    finally:
        if _serial_conn and _serial_conn.is_open:
            try:
                _serial_conn.close()
            except Exception:
                pass
        _serial_conn = None
        with _lock:
            _status['connected'] = False
        _safe_print("[Serial] Disconnected")


def _safe_print(msg):
    """Print safely on Windows console (avoid charmap errors)."""
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode('ascii', errors='replace').decode('ascii'))


# ===================================================
# Public API
# ===================================================

def start(port=None, baud=115200, callback=None):
    """Start reading serial data in background thread."""
    global _serial_thread, _running, _callback

    if _running:
        return {
            'success': False,
            'message': f'Already connected to {_status.get("port")}',
            'port': _status.get('port')
        }

    if not port:
        port = find_esp32_port()
    if not port:
        available = get_available_ports()
        driver_info = _check_driver_status()
        if driver_info['found'] and not driver_info['driver_ok']:
            chip = driver_info['chip_name']
            # Still try available ports — PnP status can be misleading
            if available:
                port = available[0]['port']
                _safe_print(f"[Serial] WARN: Driver status unclear for {chip}, but trying {port} anyway...")
            else:
                return {
                    'success': False,
                    'message': f'ESP32 detected ({chip}) but no COM port available. '
                               f'Try reinstalling the USB driver.',
                    'driver_missing': True,
                    'chip_name': chip,
                }
        if not port:
            port_list = ', '.join(p['port'] + ' (' + p['desc'] + ')' for p in available) if available else 'none'
            return {
                'success': False,
                'message': f'No ESP32 COM port found. Available: {port_list}. Connect via USB.'
            }

    _callback = callback
    _running = True

    with _lock:
        _status['error'] = None
        _status['readings_count'] = 0

    _serial_thread = threading.Thread(
        target=_reader_loop, args=(port, baud), daemon=True
    )
    _serial_thread.start()

    time.sleep(2.5)

    with _lock:
        connected = _status['connected']
        error = _status.get('error')

    if connected:
        return {'success': True, 'message': f'Connected to {port}', 'port': port}
    else:
        _running = False
        return {
            'success': False,
            'message': f'Failed to connect to {port}: {error or "timeout"}',
            'port': port
        }


def stop():
    """Stop the serial reader."""
    global _running, _serial_conn
    _running = False
    if _serial_conn and _serial_conn.is_open:
        try:
            _serial_conn.close()
        except Exception:
            pass
    with _lock:
        _status['connected'] = False
    return {'success': True, 'message': 'Serial reader stopped'}


def send_command(command):
    """Send command to ESP32 via serial."""
    _safe_print(f"[Serial] Sending command to ESP32: '{command}'")
    if _serial_conn and _serial_conn.is_open:
        try:
            _serial_conn.write((command + '\n').encode('utf-8'))
            _safe_print(f"[Serial] Command sent OK: {command}")
            return {'success': True, 'message': f'Sent: {command}'}
        except serial.SerialException as e:
            _safe_print(f"[Serial] Command send FAILED: {e}")
            return {'success': False, 'message': str(e)}
    _safe_print(f"[Serial] Command send FAILED: not connected (conn={_serial_conn is not None})")
    return {'success': False, 'message': 'Not connected'}


def get_status():
    """Get current serial reader status."""
    driver_info = _check_driver_status()
    with _lock:
        return {
            'running': _running,
            'connected': _status['connected'],
            'port': _status.get('port'),
            'baud': _status.get('baud'),
            'error': _status.get('error'),
            'last_line': _status.get('last_line'),
            'readings_count': _status.get('readings_count', 0),
            'available_ports': get_available_ports(),
            'driver_info': driver_info,
        }


def is_connected():
    """Quick check if serial is connected."""
    with _lock:
        return _status['connected']
