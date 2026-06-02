## Atmos Forecast Console

This project is now separated into a FastAPI backend and a standalone frontend dashboard.

### Quick Start

1. Install dependencies:

```bash
pip install -r universal_disruption_engine/requirements.txt
```

2. Start the backend:

```bash
cd universal_disruption_engine
uvicorn backend.api:app --reload
```

The API runs at `http://localhost:8000`.

3. Start the frontend:

```bash
python serve_dashboard.py
```

Open `http://localhost:3000`.

### Features

- Live place lookup through OpenWeather.
- Manual pollutant, weather, and emission simulation.
- Responsive operations dashboard UI.
- Canvas-based 24-hour forecast chart with no frontend build step.
- Color-coded site and pollutant risk.
- Detailed pollutant cards, alerts, model basis, and API health status.

### Supported Pollutants

- CO - Carbon Monoxide
- NO2 - Nitrogen Dioxide
- SO2 - Sulfur Dioxide
- O3 - Ozone
- NH3 - Ammonia
- VOC - Volatile Organic Compounds

### API Endpoints

- `GET /` - API info
- `GET /health` - API health
- `POST /forecast` - Manual forecast
- `POST /forecast/by-location` - Live location forecast
- `GET /docs` - Interactive API documentation

### OpenWeather API

For live place lookup, set your OpenWeather API key before starting the backend.

PowerShell:

```powershell
$env:OPENWEATHER_API_KEY="your_api_key_here"
```

Bash:

```bash
export OPENWEATHER_API_KEY="your_api_key_here"
```

### Project Structure

```text
universal_disruption_engine/
├── backend/
│   └── api.py                  # FastAPI app and schemas
├── frontend/
│   ├── index.html              # Dashboard shell
│   ├── styles.css              # UI system
│   └── app.js                  # API integration and charting
├── app.py                      # Backward-compatible API import
├── air_quality_core.py         # Forecasting logic
├── serve_dashboard.py          # Frontend static server
├── requirements.txt            # Backend dependencies
└── validate_model.py           # Model validation
```

### Stack

- Backend: FastAPI, Uvicorn, Pydantic, HTTPX
- Frontend: HTML, CSS, vanilla JavaScript
- Charts: native Canvas
- External data: OpenWeather Air Pollution APIs

### Troubleshooting

- If the dashboard says the API is offline, make sure the backend is running at `http://localhost:8000`.
- If live lookup fails, confirm that the OpenWeather API key is valid.
- If port `3000` is occupied, change `PORT` in `serve_dashboard.py`.

