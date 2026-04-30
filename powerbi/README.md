# 📊 Power BI Integration Guide — AgriAI Platform

## Overview

This guide helps you connect Microsoft Power BI to the AgriAI SQLite database and create professional dashboards.

---

## Step 1: Install ODBC Driver for SQLite

1. Download the **SQLite ODBC Driver** from: http://www.ch-werner.de/sqliteodbc/
2. Install `sqliteodbc_w64.exe` (64-bit)
3. After installation, open **ODBC Data Sources (64-bit)** from Windows
4. Add a new **System DSN** → Select **SQLite3 ODBC Driver**
5. Set Database Name to: `C:\Users\sambr\OneDrive\Desktop\6th sem\mini project\database\agriai.db`
6. DSN Name: `AgriAI_DB`

---

## Step 2: Connect Power BI Desktop

1. Open **Power BI Desktop**
2. Click **Get Data** → **ODBC**
3. Select DSN: `AgriAI_DB`
4. Load the following tables:
   - `history` — All prediction records
   - `sensor_logs` — IoT sensor data
   - `pump_logs` — Pump usage data
   - `alerts` — Alert notifications
   - `market_data` — Crop market prices
   - `fertilizer_logs` — Fertilizer recommendations

---

## Step 3: Create Dashboard Pages

### PAGE 1: Executive Overview
- Card: Total Predictions (COUNT of history)
- Card: Avg Soil Score (AVG of soil_score)
- Card: Avg Moisture (AVG of sensor_logs.moisture)
- Card: Pump Activations (COUNT of pump_logs WHERE action='ON')
- Card: High Risk Alerts (COUNT of history WHERE risk_level='High')
- Card: Top Crop (MODE of predicted_crop)

### PAGE 2: Crop Intelligence
- Bar Chart: Top Crops (predicted_crop COUNT)
- Line Chart: Crop Trends (predicted_crop by date)
- Map/Table: City-wise predictions (city, COUNT)
- Line Chart: Confidence trends over time

### PAGE 3: Soil Analytics
- Line Chart: Soil score over time
- Line Chart: Moisture trend (sensor_logs)
- Line Chart: pH trend (sensor_logs)
- Scatter: Temperature vs Humidity

### PAGE 4: Irrigation Analytics
- Bar: Pump ON/OFF events over time
- Card: Total water duration
- Line: Moisture before/after irrigation (pump_logs + sensor_logs)

### PAGE 5: Fertilizer Intelligence
- Bar: Most recommended fertilizers (fertilizer_logs)
- Card: Urea count, DAP count, MOP count
- Pie: Organic vs Chemical
- Table: Fertilizer by city

### PAGE 6: Profit Dashboard
- Table: Market data (crop, price, demand)
- Bar: Demand level comparison
- Card: Highest priced crop

---

## Step 4: Publish & Embed

1. **Publish** your dashboard to Power BI Service (app.powerbi.com)
2. Go to the published report → **File** → **Embed report** → **Website or portal**
3. Copy the embed URL
4. Paste it into `config.py`:

```python
POWERBI_EMBED_URL = 'https://app.powerbi.com/reportEmbed?reportId=YOUR_REPORT_ID&...'
```

5. Or set as environment variable:
```
set POWERBI_EMBED_URL=https://app.powerbi.com/...
```

6. Restart Flask. The `/analytics` page will show the embedded Power BI dashboard.

---

## Alternative: Chart.js Dashboard

The `/analytics` page already includes a **built-in Chart.js dashboard** with all 6 pages:
1. Executive Overview
2. Crop Intelligence  
3. Soil Analytics
4. Irrigation Analytics
5. Fertilizer Intelligence
6. Profit Dashboard

This works **without Power BI** and uses data directly from SQLite.

---

## Auto-Refresh (Optional)

To keep Power BI in sync with live data:

1. Install **Power BI Gateway** on your machine
2. Configure scheduled refresh in Power BI Service
3. Set refresh interval (e.g., every 15 minutes)

This will pull new data from your SQLite database automatically.
