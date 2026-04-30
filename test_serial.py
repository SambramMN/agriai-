"""Quick diagnostic: reads raw data from ESP32 serial for 30 seconds."""
import serial
import time
import sys

# Force UTF-8 output
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PORT = 'COM30'
BAUD = 115200

print(f"Reading from {PORT} at {BAUD} for 30 seconds...")
print("=" * 60)

try:
    ser = serial.Serial(PORT, BAUD, timeout=2)
    time.sleep(2)
    
    start = time.time()
    n = 0
    while time.time() - start < 30:
        if ser.in_waiting > 0:
            raw = ser.readline()
            line = raw.decode('ascii', errors='replace').strip()
            if line:
                n += 1
                print(f"[{n:3d}] {line}")
        else:
            time.sleep(0.1)
    
    print("=" * 60)
    print(f"Total lines: {n}")
    if n == 0:
        print("NO DATA. Firmware needs to be flashed.")
    ser.close()
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
