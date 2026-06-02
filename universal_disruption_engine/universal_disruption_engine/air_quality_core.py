import os
import re
from typing import Dict, List, Optional, Tuple

import httpx

DEFAULT_OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY", "")
KNOWN_CITY_CONTEXTS = {
    "chennai": ("Chennai", "Tamil Nadu", "IN"),
    "madras": ("Chennai", "Tamil Nadu", "IN"),
    "madurai": ("Madurai", "Tamil Nadu", "IN"),
    "coimbatore": ("Coimbatore", "Tamil Nadu", "IN"),
    "kovai": ("Coimbatore", "Tamil Nadu", "IN"),
    "trichy": ("Tiruchirappalli", "Tamil Nadu", "IN"),
    "tiruchirappalli": ("Tiruchirappalli", "Tamil Nadu", "IN"),
    "salem": ("Salem", "Tamil Nadu", "IN"),
    "tirunelveli": ("Tirunelveli", "Tamil Nadu", "IN"),
    "erode": ("Erode", "Tamil Nadu", "IN"),
    "vellore": ("Vellore", "Tamil Nadu", "IN"),
    "thanjavur": ("Thanjavur", "Tamil Nadu", "IN"),
    "thoothukudi": ("Thoothukudi", "Tamil Nadu", "IN"),
    "tuticorin": ("Thoothukudi", "Tamil Nadu", "IN"),
    "tiruppur": ("Tiruppur", "Tamil Nadu", "IN"),
    "udumalapettai": ("Udumalapettai", "Tamil Nadu", "IN"),
}


POLLUTANT_UNITS = {
    "co": "mg/m3",
    "no2": "ug/m3",
    "so2": "ug/m3",
    "o3": "ug/m3",
    "nh3": "ug/m3",
    "voc": "ug/m3",
}

POLLUTANT_NAMES = {
    "co": "Carbon Monoxide",
    "no2": "Nitrogen Dioxide",
    "so2": "Sulfur Dioxide",
    "o3": "Ozone",
    "nh3": "Ammonia",
    "voc": "Volatile Organic Compounds",
}

POLLUTANT_LIMITS = {
    "co": 4.0,
    "no2": 80.0,
    "so2": 80.0,
    "o3": 100.0,
    "nh3": 200.0,
    "voc": 300.0,
}

HORIZONS = [1, 2, 3, 6, 12, 24]


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def risk_level(ratio: float) -> str:
    if ratio < 0.5:
        return "Good"
    if ratio < 0.9:
        return "Moderate"
    if ratio < 1.2:
        return "High"
    return "Severe"


def dominant_driver(driver_map: Dict[str, float]) -> str:
    return max(driver_map.items(), key=lambda item: item[1])[0]


def build_voc_estimate(
    co_mg: float,
    no2: float,
    nh3: float,
    traffic_index: float,
    industrial_index: float,
    temperature_c: float,
) -> float:
    # OpenWeather does not report VOC; keep this estimate intentionally conservative
    # until it can be calibrated against local sensor measurements.
    estimated = (
        22.0
        + 12.0 * co_mg
        + 0.62 * no2
        + 0.24 * nh3
        + 82.0 * traffic_index
        + 104.0 * industrial_index
        + 1.15 * max(0.0, temperature_c - 20.0)
    )
    return round(clamp(estimated, 10.0, 360.0), 2)


def infer_emission_indices(place: str, weather: Dict[str, float], pollutants: Dict[str, float]) -> Dict[str, float]:
    lower_name = place.lower()

    traffic = 0.58
    industrial = 0.40
    residential = 0.34

    traffic_keywords = ["road", "junction", "market", "central", "bus", "station", "gandhipuram"]
    industrial_keywords = ["industrial", "factory", "plant", "estate", "harbour", "port"]

    if any(keyword in lower_name for keyword in traffic_keywords):
        traffic += 0.18
    if any(keyword in lower_name for keyword in industrial_keywords):
        industrial += 0.22

    traffic += clamp(pollutants.get("no2", 0.0) / 240.0, 0.0, 0.20)
    industrial += clamp(pollutants.get("so2", 0.0) / 240.0, 0.0, 0.18)
    residential += clamp(pollutants.get("nh3", 0.0) / 500.0, 0.0, 0.12)

    if weather.get("wind_speed_mps", 0.0) < 2.0:
        traffic += 0.05
        industrial += 0.04
    if weather.get("temperature_c", 0.0) > 32.0:
        residential += 0.03

    return {
        "traffic_index": round(clamp(traffic, 0.1, 1.0), 2),
        "industrial_index": round(clamp(industrial, 0.1, 1.0), 2),
        "residential_fuel_index": round(clamp(residential, 0.1, 1.0), 2),
    }


def compute_pollutant_forecast(
    pollutant_key: str,
    current_value: float,
    weather: Dict[str, float],
    emissions: Dict[str, float],
) -> Dict[str, object]:
    traffic = emissions["traffic_index"]
    industrial = emissions["industrial_index"]
    residential = emissions["residential_fuel_index"]

    wet_deposition = clamp(weather["rainfall_mm"] / 60.0, 0.0, 0.45)
    ventilation = clamp(
        (weather["wind_speed_mps"] / 12.0) + (weather["boundary_layer_height_m"] / 2200.0),
        0.0,
        1.2,
    )
    trapping = clamp(
        ((80.0 - weather["wind_speed_mps"] * 6.5) / 100.0)
        + ((1100.0 - weather["boundary_layer_height_m"]) / 2000.0),
        0.0,
        1.0,
    )
    sunlight = clamp(weather["solar_radiation_wm2"] / 900.0, 0.0, 1.4)
    heat_factor = clamp((weather["temperature_c"] - 22.0) / 18.0, -0.3, 1.0)
    humidity_factor = clamp((weather["humidity_pct"] - 45.0) / 55.0, -0.2, 1.0)

    if pollutant_key == "co":
        source_pressure = 0.45 * traffic + 0.25 * industrial + 0.30 * residential
        weather_pressure = 0.10 * trapping - 0.20 * ventilation - 0.10 * wet_deposition
        chemistry_pressure = -0.02 * sunlight
        persistence = 0.86
    elif pollutant_key == "no2":
        source_pressure = 0.48 * traffic + 0.34 * industrial + 0.18 * residential
        weather_pressure = 0.14 * trapping - 0.18 * ventilation - 0.07 * wet_deposition
        chemistry_pressure = 0.05 * humidity_factor - 0.04 * sunlight
        persistence = 0.82
    elif pollutant_key == "so2":
        source_pressure = 0.15 * traffic + 0.60 * industrial + 0.25 * residential
        weather_pressure = 0.10 * trapping - 0.19 * ventilation - 0.12 * wet_deposition
        chemistry_pressure = 0.03 * humidity_factor
        persistence = 0.80
    elif pollutant_key == "o3":
        source_pressure = 0.22 * traffic + 0.18 * industrial
        weather_pressure = -0.09 * wet_deposition - 0.10 * humidity_factor
        chemistry_pressure = 0.19 * sunlight + 0.08 * heat_factor - 0.12 * trapping
        persistence = 0.72
    elif pollutant_key == "nh3":
        source_pressure = 0.12 * traffic + 0.26 * industrial + 0.62 * residential
        weather_pressure = 0.06 * heat_factor - 0.15 * ventilation - 0.09 * wet_deposition
        chemistry_pressure = 0.05 * humidity_factor
        persistence = 0.81
    else:
        source_pressure = 0.28 * traffic + 0.32 * industrial + 0.20 * residential
        weather_pressure = 0.05 * trapping - 0.17 * ventilation - 0.10 * wet_deposition
        chemistry_pressure = 0.06 * heat_factor + 0.02 * sunlight
        persistence = 0.72

    growth_rate = clamp(source_pressure + weather_pressure + chemistry_pressure, -0.35, 0.55)
    if pollutant_key == "voc":
        growth_rate = clamp(growth_rate * 0.72, -0.28, 0.34)

    values: List[Dict[str, float]] = []

    for hours in HORIZONS:
        time_factor = (hours / 24.0) ** 0.72
        projected = current_value * (persistence + (1.0 - persistence) * (1.0 + growth_rate * time_factor))
        if pollutant_key == "o3":
            projected += 9.0 * chemistry_pressure * time_factor
        else:
            projected += current_value * 0.18 * growth_rate * time_factor
        if pollutant_key == "voc":
            projected = min(projected, current_value * 1.18)
        projected = round(max(0.0, projected), 2)
        values.append({"hours_ahead": hours, "value": projected})

    limit = POLLUTANT_LIMITS[pollutant_key]
    peak_value = max(entry["value"] for entry in values)
    peak_ratio = peak_value / limit if limit else 0.0

    driver_scores = {
        "traffic emissions": traffic,
        "industrial emissions": industrial,
        "residential fuel use": residential,
        "atmospheric trapping": trapping,
        "sunlight chemistry": max(0.0, sunlight),
    }

    result = {
        "pollutant_key": pollutant_key,
        "pollutant": POLLUTANT_NAMES[pollutant_key],
        "unit": POLLUTANT_UNITS[pollutant_key],
        "current": round(current_value, 2),
        "forecasts": values,
        "peak_forecast": round(peak_value, 2),
        "risk_level": risk_level(peak_ratio),
        "exceeds_reference_limit": peak_value > limit,
        "reference_limit": limit,
        "dominant_driver": dominant_driver(driver_scores),
    }
    if pollutant_key == "voc":
        result["calibration_status"] = "estimated; validate against local VOC sensor data"
    if pollutant_key == "o3":
        result["calibration_status"] = "photochemical response conservatively damped"
    return result


def build_manual_forecast_response(
    location_name: str,
    latitude: Optional[float],
    longitude: Optional[float],
    pollutants: Dict[str, float],
    weather: Dict[str, float],
    emissions: Dict[str, float],
) -> Dict[str, object]:
    pollutant_results = [
        compute_pollutant_forecast(key, value, weather, emissions)
        for key, value in pollutants.items()
    ]

    severe_count = sum(1 for item in pollutant_results if item["risk_level"] == "Severe")
    high_count = sum(1 for item in pollutant_results if item["risk_level"] == "High")

    if severe_count:
        site_risk = "Severe"
    elif high_count >= 2:
        site_risk = "High"
    elif high_count == 1:
        site_risk = "Elevated"
    else:
        site_risk = "Moderate"

    alerts = [
        f"{item['pollutant']} may exceed the reference limit within 24 hours."
        for item in pollutant_results
        if item["exceeds_reference_limit"]
    ]

    return {
        "source": "manual-model",
        "location": location_name,
        "coordinates": {"latitude": latitude, "longitude": longitude},
        "site_risk": site_risk,
        "forecast_basis": {"weather": weather, "emissions": emissions},
        "pollutants": pollutant_results,
        "alerts": alerts,
        "note": (
            "This response is generated from the project forecasting model using "
            "the values entered by the user."
        ),
    }


def get_openweather_api_key(explicit_key: Optional[str] = None) -> Optional[str]:
    return explicit_key or os.getenv("OPENWEATHER_API_KEY") or DEFAULT_OPENWEATHER_API_KEY


def _get_json(client: httpx.Client, url: str, params: Dict[str, object]) -> Dict[str, object]:
    response = client.get(url, params=params)
    response.raise_for_status()
    return response.json()


def _normalized_tokens(value: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", value.lower())


def _compact(value: str) -> str:
    return "".join(_normalized_tokens(value))


def _known_city_context(tokens: List[str]) -> Optional[Tuple[int, str, str, str]]:
    for count in range(min(3, len(tokens)), 0, -1):
        candidate = " ".join(token.lower() for token in tokens[:count])
        if candidate in KNOWN_CITY_CONTEXTS:
            city, state, country = KNOWN_CITY_CONTEXTS[candidate]
            return count, city, state, country
    return None


def _candidate_place_queries(place: str) -> List[str]:
    cleaned = " ".join(part for part in place.replace(",", " ").split() if part)
    if not cleaned:
        return []

    tokens = cleaned.split()
    queries: List[str] = []
    context = _known_city_context(tokens)

    if context:
        city_token_count, city, state, country = context
        area = " ".join(tokens[city_token_count:]).strip()
        if area:
            queries.extend(
                [
                    f"{area}, {city}, {state}, {country}",
                    f"{area}, {city}, {country}",
                    f"{city}, {area}, {state}, {country}",
                    f"{cleaned}, {state}, {country}",
                ]
            )
        queries.extend([f"{city}, {state}, {country}", f"{city}, {country}"])

    queries.append(cleaned)

    if len(tokens) >= 2:
        queries.append(", ".join(tokens))
        queries.append(", ".join(reversed(tokens)))
        for split_at in range(1, len(tokens)):
            left = " ".join(tokens[:split_at])
            right = " ".join(tokens[split_at:])
            queries.append(f"{right}, {left}, IN")
            queries.append(f"{left}, {right}, IN")
        queries.append(" ".join(tokens[:-1]))
        queries.append(" ".join(tokens[1:]))
        queries.append(f"{tokens[-1]}, {tokens[0]}")
        queries.append(f"{tokens[0]}, {tokens[-1]}")

    known_aliases = {
        "coimbatore gandhipuram": [
            "Gandhipuram, Coimbatore, IN",
            "Coimbatore, Tamil Nadu, IN",
            "Gandhipuram, Tamil Nadu, IN",
        ],
        "chennai t nagar": [
            "T Nagar, Chennai, Tamil Nadu, IN",
            "Thyagaraya Nagar, Chennai, Tamil Nadu, IN",
        ],
        "madurai anna nagar": [
            "Anna Nagar, Madurai, Tamil Nadu, IN",
        ],
    }
    queries.extend(known_aliases.get(cleaned.lower(), []))

    deduped: List[str] = []
    seen = set()
    for query in queries:
        normalized = query.strip().lower()
        if normalized and normalized not in seen:
            seen.add(normalized)
            deduped.append(query.strip())
    return deduped


def _location_text(location: Dict[str, object]) -> str:
    parts = [str(location.get("name", "")), str(location.get("state", "")), str(location.get("country", ""))]
    local_names = location.get("local_names")
    if isinstance(local_names, dict):
        parts.extend(str(value) for value in local_names.values())
    return " ".join(part for part in parts if part)


def _preferred_display_name(place: str, location: Dict[str, object]) -> str:
    cleaned = " ".join(part for part in place.replace(",", " ").split() if part)
    tokens = cleaned.split()
    context = _known_city_context(tokens)
    if context and len(tokens) > context[0]:
        city_token_count, city, state, country = context
        area = " ".join(tokens[city_token_count:])
        return f"{area}, {city}, {state}, {country}"
    return ", ".join(
        part
        for part in [location.get("name"), location.get("state"), location.get("country")]
        if part
    )


def _score_location_result(place: str, query: str, location: Dict[str, object], query_index: int) -> int:
    place_tokens = _normalized_tokens(place)
    result_text = _location_text(location)
    result_tokens = set(_normalized_tokens(result_text))
    query_tokens = set(_normalized_tokens(query))
    score = max(0, 20 - query_index)

    ignored = {"india", "in", "tamil", "nadu"}
    for token in place_tokens:
        if token in ignored:
            continue
        if token in result_tokens:
            score += 8
        elif token in query_tokens:
            score += 2

    tokens = place.split()
    context = _known_city_context(tokens)
    if context:
        city_token_count, city, state, country = context
        area = " ".join(tokens[city_token_count:]).strip()
        compact_result = _compact(result_text)
        compact_area = _compact(area)
        city_present = _compact(city) in compact_result
        state_present = _compact(state) in compact_result
        area_present = bool(compact_area) and compact_area in compact_result

        if city_present:
            score += 30
        if state_present or str(location.get("country", "")).upper() == country:
            score += 8
        if area:
            if area_present:
                score += 55
            elif not city_present:
                score -= 40

    return score


def _resolve_location(client: httpx.Client, place: str, key: str) -> Dict[str, object]:
    best_location: Optional[Dict[str, object]] = None
    best_score = -1

    for query_index, query in enumerate(_candidate_place_queries(place)):
        try:
            geo_data = _get_json(
                client,
                "https://api.openweathermap.org/geo/1.0/direct",
                {"q": query, "limit": 5, "appid": key},
            )
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                continue
            raise
        for location in geo_data:
            score = _score_location_result(place, query, location, query_index)
            if score > best_score:
                best_location = dict(location)
                best_location["matched_query"] = query
                best_location["display_name"] = _preferred_display_name(place, best_location)
                best_score = score
    if best_location:
        return best_location
    raise ValueError(f"Location '{place}' was not found.")


def _build_openweather_forecast(
    lat: float,
    lon: float,
    resolved_name: str,
    key: str,
) -> Dict[str, object]:
    with httpx.Client(timeout=15.0) as client:
        weather_data = _get_json(
            client,
            "https://api.openweathermap.org/data/2.5/weather",
            {"lat": lat, "lon": lon, "appid": key, "units": "metric"},
        )
        current_air = _get_json(
            client,
            "https://api.openweathermap.org/data/2.5/air_pollution",
            {"lat": lat, "lon": lon, "appid": key},
        )
        forecast_air = _get_json(
            client,
            "https://api.openweathermap.org/data/2.5/air_pollution/forecast",
            {"lat": lat, "lon": lon, "appid": key},
        )

    weather = {
        "temperature_c": round(weather_data["main"]["temp"], 2),
        "humidity_pct": round(weather_data["main"]["humidity"], 2),
        "wind_speed_mps": round(weather_data.get("wind", {}).get("speed", 0.0), 2),
        "rainfall_mm": round(weather_data.get("rain", {}).get("1h", 0.0), 2),
        "solar_radiation_wm2": round(max(80.0, 850.0 - (weather_data.get("clouds", {}).get("all", 0) * 6.5)), 2),
        "boundary_layer_height_m": round(
            clamp(1400.0 - weather_data.get("main", {}).get("humidity", 0) * 5.5, 250.0, 1800.0),
            2,
        ),
    }

    current_components = current_air["list"][0]["components"]
    current_pollutants = {
        "co": round(current_components.get("co", 0.0) / 1000.0, 3),
        "no2": round(current_components.get("no2", 0.0), 2),
        "so2": round(current_components.get("so2", 0.0), 2),
        "o3": round(current_components.get("o3", 0.0), 2),
        "nh3": round(current_components.get("nh3", 0.0), 2),
    }

    emissions = infer_emission_indices(resolved_name, weather, current_pollutants)
    current_pollutants["voc"] = build_voc_estimate(
        co_mg=current_pollutants["co"],
        no2=current_pollutants["no2"],
        nh3=current_pollutants["nh3"],
        traffic_index=emissions["traffic_index"],
        industrial_index=emissions["industrial_index"],
        temperature_c=weather["temperature_c"],
    )

    by_hour = {}
    for entry in forecast_air.get("list", []):
        timestamp = int(entry["dt"])
        by_hour[timestamp] = entry["components"]

    base_timestamp = int(current_air["list"][0]["dt"])
    live_results: List[Dict[str, object]] = []

    for pollutant_key in ["co", "no2", "so2", "o3", "nh3"]:
        forecasts = []
        for hours in HORIZONS:
            target = base_timestamp + hours * 3600
            nearest = min(by_hour.keys(), key=lambda ts: abs(ts - target)) if by_hour else base_timestamp
            components = by_hour.get(nearest, current_components)
            raw_value = components.get(pollutant_key, current_components.get(pollutant_key, 0.0))
            value = raw_value / 1000.0 if pollutant_key == "co" else raw_value
            if pollutant_key == "o3":
                current_o3 = current_pollutants["o3"]
                value = current_o3 + (value - current_o3) * 0.82
            forecasts.append({"hours_ahead": hours, "value": round(value, 2)})

        limit = POLLUTANT_LIMITS[pollutant_key]
        peak_value = max(item["value"] for item in forecasts)
        ratio = peak_value / limit if limit else 0.0
        live_results.append(
            {
                "pollutant_key": pollutant_key,
                "pollutant": POLLUTANT_NAMES[pollutant_key],
                "unit": POLLUTANT_UNITS[pollutant_key],
                "current": round(current_pollutants[pollutant_key], 2),
                "forecasts": forecasts,
                "peak_forecast": round(peak_value, 2),
                "risk_level": risk_level(ratio),
                "exceeds_reference_limit": peak_value > limit,
                "reference_limit": limit,
                "dominant_driver": dominant_driver(
                    {
                        "traffic emissions": emissions["traffic_index"],
                        "industrial emissions": emissions["industrial_index"],
                        "residential fuel use": emissions["residential_fuel_index"],
                        "live atmospheric conditions": 0.7,
                    }
                ),
                **(
                    {"calibration_status": "live ozone forecast lightly damped against current reading"}
                    if pollutant_key == "o3"
                    else {}
                ),
            }
        )

    voc_result = compute_pollutant_forecast("voc", current_pollutants["voc"], weather, emissions)
    live_results.append(voc_result)

    severe_count = sum(1 for item in live_results if item["risk_level"] == "Severe")
    high_count = sum(1 for item in live_results if item["risk_level"] == "High")

    if severe_count:
        site_risk = "Severe"
    elif high_count >= 2:
        site_risk = "High"
    elif high_count == 1:
        site_risk = "Elevated"
    else:
        site_risk = "Moderate"

    alerts = [
        f"{item['pollutant']} may exceed the reference limit within 24 hours."
        for item in live_results
        if item["exceeds_reference_limit"]
    ]

    return {
        "source": "openweather-live",
        "location": resolved_name,
        "coordinates": {"latitude": lat, "longitude": lon},
        "site_risk": site_risk,
        "forecast_basis": {"weather": weather, "emissions": emissions},
        "pollutants": live_results,
        "alerts": alerts,
        "note": (
            "Measured pollutant values come from OpenWeather current and forecast air-pollution data. "
            "VOC is estimated from the live pollutant and emission context because OpenWeather does not provide VOC directly."
        ),
    }


def fetch_openweather_location_forecast(place: str, api_key: Optional[str] = None) -> Dict[str, object]:
    key = get_openweather_api_key(api_key)
    if not key:
        raise ValueError("OpenWeather API key is required.")

    with httpx.Client(timeout=15.0) as client:
        location = _resolve_location(client, place, key)

    lat = float(location["lat"])
    lon = float(location["lon"])
    resolved_name = str(location.get("display_name") or ", ".join(
        part
        for part in [location.get("name"), location.get("state"), location.get("country")]
        if part
    ))
    return _build_openweather_forecast(lat, lon, resolved_name, key)


def fetch_openweather_coordinate_forecast(
    latitude: float,
    longitude: float,
    label: Optional[str] = None,
    api_key: Optional[str] = None,
) -> Dict[str, object]:
    key = get_openweather_api_key(api_key)
    if not key:
        raise ValueError("OpenWeather API key is required.")

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90.")
    if not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    resolved_name = label or f"Map point {latitude:.4f}, {longitude:.4f}"
    return _build_openweather_forecast(latitude, longitude, resolved_name, key)
