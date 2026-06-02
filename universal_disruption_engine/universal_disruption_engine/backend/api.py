from typing import Dict, Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from air_quality_core import (
    HORIZONS,
    POLLUTANT_NAMES,
    build_manual_forecast_response,
    fetch_openweather_coordinate_forecast,
    fetch_openweather_location_forecast,
)


app = FastAPI(
    title="Gaseous Air Pollutant Short-Term Forecast API",
    description=(
        "Short-term gaseous air pollutant forecasting with manual-input "
        "simulation and place-based OpenWeather integration."
    ),
    version="4.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PollutantLevels(BaseModel):
    co: float = Field(0.8, ge=0)
    no2: float = Field(32.0, ge=0)
    so2: float = Field(18.0, ge=0)
    o3: float = Field(42.0, ge=0)
    nh3: float = Field(24.0, ge=0)
    voc: float = Field(95.0, ge=0)


class WeatherSignals(BaseModel):
    temperature_c: float = Field(29.0, ge=-30, le=60)
    humidity_pct: float = Field(62.0, ge=0, le=100)
    wind_speed_mps: float = Field(2.8, ge=0, le=60)
    rainfall_mm: float = Field(0.0, ge=0, le=500)
    solar_radiation_wm2: float = Field(420.0, ge=0, le=1400)
    boundary_layer_height_m: float = Field(850.0, ge=50, le=5000)


class EmissionSignals(BaseModel):
    traffic_index: float = Field(0.55, ge=0, le=1)
    industrial_index: float = Field(0.45, ge=0, le=1)
    residential_fuel_index: float = Field(0.35, ge=0, le=1)


class ForecastRequest(BaseModel):
    location_name: str = Field("Monitoring Site")
    latitude: Optional[float] = Field(None)
    longitude: Optional[float] = Field(None)
    pollutants: PollutantLevels = Field(default_factory=PollutantLevels)
    weather: WeatherSignals = Field(default_factory=WeatherSignals)
    emissions: EmissionSignals = Field(default_factory=EmissionSignals)


class LiveLocationRequest(BaseModel):
    place: str = Field(..., min_length=2, description="Place name such as Coimbatore Gandhipuram")
    api_key: Optional[str] = Field(None, description="OpenWeather API key. Optional if OPENWEATHER_API_KEY is set.")


class LiveCoordinateRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    label: Optional[str] = Field(None, description="Optional display label for the selected map point.")
    api_key: Optional[str] = Field(None, description="OpenWeather API key. Optional if OPENWEATHER_API_KEY is set.")


@app.get("/")
def home() -> Dict[str, object]:
    return {
        "message": "Gaseous Air Pollutant Short-Term Forecast API",
        "supported_pollutants": list(POLLUTANT_NAMES.values()),
        "forecast_horizons_hours": HORIZONS,
        "manual_endpoint": "POST /forecast",
        "live_location_endpoint": "POST /forecast/by-location",
        "live_coordinate_endpoint": "POST /forecast/by-coordinates",
        "dashboard": "http://localhost:3000",
    }


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/forecast")
def forecast_air_quality(request: ForecastRequest) -> Dict[str, object]:
    return build_manual_forecast_response(
        location_name=request.location_name,
        latitude=request.latitude,
        longitude=request.longitude,
        pollutants=request.pollutants.model_dump(),
        weather=request.weather.model_dump(),
        emissions=request.emissions.model_dump(),
    )


@app.post("/forecast/by-location")
def forecast_by_location(request: LiveLocationRequest) -> Dict[str, object]:
    try:
        return fetch_openweather_location_forecast(request.place, request.api_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        if status_code in {401, 403}:
            detail = "OpenWeather rejected the API key. Leave the field blank to use the bundled key, or enter a valid OpenWeather key."
            raise HTTPException(status_code=401, detail=detail) from exc
        if status_code == 429:
            detail = "OpenWeather rate limit was reached. Please try again later or use another API key."
            raise HTTPException(status_code=429, detail=detail) from exc
        raise HTTPException(
            status_code=502,
            detail=f"OpenWeather returned HTTP {status_code}. Please try again shortly.",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to reach OpenWeather. Check your internet connection and try again.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to fetch live location data from OpenWeather at this time.",
        ) from exc


@app.post("/forecast/by-coordinates")
def forecast_by_coordinates(request: LiveCoordinateRequest) -> Dict[str, object]:
    try:
        return fetch_openweather_coordinate_forecast(
            latitude=request.latitude,
            longitude=request.longitude,
            label=request.label,
            api_key=request.api_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        if status_code in {401, 403}:
            detail = "OpenWeather rejected the API key. Leave the field blank to use the bundled key, or enter a valid OpenWeather key."
            raise HTTPException(status_code=401, detail=detail) from exc
        if status_code == 429:
            detail = "OpenWeather rate limit was reached. Please try again later or use another API key."
            raise HTTPException(status_code=429, detail=detail) from exc
        raise HTTPException(
            status_code=502,
            detail=f"OpenWeather returned HTTP {status_code}. Please try again shortly.",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to reach OpenWeather. Check your internet connection and try again.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to fetch live map data from OpenWeather at this time.",
        ) from exc
