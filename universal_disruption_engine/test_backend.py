#!/usr/bin/env python3
"""Smoke test the separated forecast backend."""

import httpx


BASE_URL = "http://localhost:8000"


def print_result(title, response):
    print(f"\n{title}")
    print("-" * 72)
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Location: {data.get('location', data.get('message', 'N/A'))}")
    if "site_risk" in data:
        print(f"Site risk: {data['site_risk']}")
        print(f"Pollutants: {len(data.get('pollutants', []))}")
        print(f"Alerts: {len(data.get('alerts', []))}")


def main():
    print("=" * 72)
    print("BACKEND FORECAST API SMOKE TEST")
    print("=" * 72)

    health = httpx.get(f"{BASE_URL}/health", timeout=10)
    print(f"Health: {health.status_code} {health.json()}")

    manual_payload = {
        "location_name": "Coimbatore Manual Site",
        "latitude": 11.0183,
        "longitude": 76.9725,
        "pollutants": {
            "co": 0.8,
            "no2": 32.0,
            "so2": 18.0,
            "o3": 42.0,
            "nh3": 24.0,
            "voc": 95.0,
        },
        "weather": {
            "temperature_c": 29.0,
            "humidity_pct": 62.0,
            "wind_speed_mps": 2.8,
            "rainfall_mm": 0.0,
            "solar_radiation_wm2": 420.0,
            "boundary_layer_height_m": 850.0,
        },
        "emissions": {
            "traffic_index": 0.55,
            "industrial_index": 0.45,
            "residential_fuel_index": 0.35,
        },
    }
    manual = httpx.post(f"{BASE_URL}/forecast", json=manual_payload, timeout=10)
    print_result("Manual forecast", manual)

    live = httpx.post(
        f"{BASE_URL}/forecast/by-location",
        json={"place": "Coimbatore Gandhipuram"},
        timeout=25,
    )
    print_result("Live location forecast", live)


if __name__ == "__main__":
    main()

