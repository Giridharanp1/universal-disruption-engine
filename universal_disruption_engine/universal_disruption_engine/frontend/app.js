const API_URL = window.API_URL || "http://localhost:8000";

const state = {
    mode: "live",
    result: null,
    visiblePollutants: new Set(),
    chartPoints: [],
    map: null,
    mapMarker: { lat: 13.0827, lng: 80.2707 },
};

const pollutantFields = [
    ["co", "CO", 0.8, 0.1],
    ["no2", "NO2", 32.0, 0.1],
    ["so2", "SO2", 18.0, 0.1],
    ["o3", "O3", 42.0, 0.1],
    ["nh3", "NH3", 24.0, 0.1],
    ["voc", "VOC", 95.0, 0.1],
];

const weatherFields = [
    ["temperature_c", "Temperature C", 29.0, 0.1],
    ["humidity_pct", "Humidity %", 62.0, 0.1],
    ["wind_speed_mps", "Wind m/s", 2.8, 0.1],
    ["rainfall_mm", "Rainfall mm", 0.0, 0.1],
    ["solar_radiation_wm2", "Solar W/m2", 420.0, 1],
    ["boundary_layer_height_m", "Boundary layer m", 850.0, 1],
];

const emissionFields = [
    ["traffic_index", "Traffic", 0.55],
    ["industrial_index", "Industrial", 0.45],
    ["residential_fuel_index", "Residential fuel", 0.35],
];

const quickPlaces = [
    "Coimbatore Gandhipuram",
    "Delhi India",
    "London UK",
    "Tokyo Japan",
];

const scenarios = {
    balanced: {
        label: "Balanced",
        pollutants: { co: 0.8, no2: 32, so2: 18, o3: 42, nh3: 24, voc: 95 },
        weather: { temperature_c: 29, humidity_pct: 62, wind_speed_mps: 2.8, rainfall_mm: 0, solar_radiation_wm2: 420, boundary_layer_height_m: 850 },
        emissions: { traffic_index: 0.55, industrial_index: 0.45, residential_fuel_index: 0.35 },
    },
    rush: {
        label: "Rush hour",
        pollutants: { co: 1.4, no2: 68, so2: 24, o3: 36, nh3: 28, voc: 170 },
        weather: { temperature_c: 31, humidity_pct: 58, wind_speed_mps: 1.7, rainfall_mm: 0, solar_radiation_wm2: 510, boundary_layer_height_m: 640 },
        emissions: { traffic_index: 0.88, industrial_index: 0.42, residential_fuel_index: 0.34 },
    },
    industrial: {
        label: "Industrial",
        pollutants: { co: 1.0, no2: 45, so2: 72, o3: 40, nh3: 65, voc: 210 },
        weather: { temperature_c: 33, humidity_pct: 66, wind_speed_mps: 2.2, rainfall_mm: 0, solar_radiation_wm2: 590, boundary_layer_height_m: 760 },
        emissions: { traffic_index: 0.52, industrial_index: 0.9, residential_fuel_index: 0.38 },
    },
    rain: {
        label: "Rain washout",
        pollutants: { co: 0.7, no2: 26, so2: 15, o3: 28, nh3: 18, voc: 80 },
        weather: { temperature_c: 25, humidity_pct: 88, wind_speed_mps: 5.4, rainfall_mm: 38, solar_radiation_wm2: 160, boundary_layer_height_m: 1450 },
        emissions: { traffic_index: 0.42, industrial_index: 0.36, residential_fuel_index: 0.3 },
    },
};

const colors = ["#0f8b8d", "#2463a6", "#d78a1e", "#c2415a", "#258a50", "#5346a8"];
const mapPlaces = [
    { name: "Chennai", lat: 13.0827, lng: 80.2707 },
    { name: "T Nagar", lat: 13.0418, lng: 80.2341 },
    { name: "Coimbatore", lat: 11.0168, lng: 76.9558 },
    { name: "Madurai", lat: 9.9252, lng: 78.1198 },
    { name: "Trichy", lat: 10.7905, lng: 78.7047 },
    { name: "Salem", lat: 11.6643, lng: 78.1460 },
];

const placeCoordinates = {
    "Coimbatore Gandhipuram": { lat: 11.0168, lng: 76.9558 },
    "Delhi India": { lat: 28.7041, lng: 77.1025 },
    "London UK": { lat: 51.5074, lng: -0.1278 },
    "Tokyo Japan": { lat: 35.6762, lng: 139.6503 },
    "Chennai": { lat: 13.0827, lng: 80.2707 },
    "T Nagar": { lat: 13.0418, lng: 80.2341 },
    "Coimbatore": { lat: 11.0168, lng: 76.9558 },
    "Madurai": { lat: 9.9252, lng: 78.1198 },
    "Trichy": { lat: 10.7905, lng: 78.7047 },
    "Salem": { lat: 11.6643, lng: 78.1460 },
    "Udumalapettai": { lat: 11.3411, lng: 76.8156 },
    "Tiruppur": { lat: 11.1085, lng: 77.3411 },
    "Udumalapettai Tiruppur": { lat: 11.2248, lng: 76.9784 },
};

function qs(id) {
    return document.getElementById(id);
}

function numberValue(id) {
    const value = Number(qs(id).value);
    return Number.isFinite(value) ? value : 0;
}

function riskClass(risk) {
    return `risk-${String(risk || "moderate").toLowerCase()}`;
}

function setView(view) {
    ["emptyState", "loadingState", "errorState", "resultState"].forEach((id) => {
        qs(id).classList.toggle("hidden", id !== view);
    });
}

function setMode(mode) {
    state.mode = mode;
    qs("liveModeBtn").classList.toggle("active", mode === "live");
    qs("manualModeBtn").classList.toggle("active", mode === "manual");
    qs("liveForm").classList.toggle("hidden", mode !== "live");
    qs("manualForm").classList.toggle("hidden", mode !== "manual");
}

function renderNumberInputs(containerId, fields) {
    qs(containerId).innerHTML = fields.map(([id, label, value, step]) => `
        <label class="field">
            <span>${label}</span>
            <input id="${id}" type="number" step="${step}" value="${value}">
        </label>
    `).join("");
}

function renderEmissionInputs() {
    qs("emissionInputs").innerHTML = emissionFields.map(([id, label, value]) => `
        <label class="range-row">
            <span class="range-label">
                <span>${label}</span>
                <strong id="${id}Value">${value.toFixed(2)}</strong>
            </span>
            <input id="${id}" type="range" min="0" max="1" step="0.01" value="${value}">
        </label>
    `).join("");

    emissionFields.forEach(([id]) => {
        qs(id).addEventListener("input", (event) => {
            qs(`${id}Value`).textContent = Number(event.target.value).toFixed(2);
        });
    });
}

function renderQuickActions() {
    qs("placeChips").innerHTML = quickPlaces.map((place) => `
        <button class="chip" type="button" data-place="${place}">${place}</button>
    `).join("");

    qs("placeChips").addEventListener("click", (event) => {
        const button = event.target.closest("[data-place]");
        if (!button) {
            return;
        }
        const placeName = button.dataset.place;
        qs("place").value = placeName;
        document.querySelectorAll("[data-place]").forEach((chip) => chip.classList.toggle("active", chip === button));
        updateMapForPlace(placeName);
    });

    qs("scenarioChips").innerHTML = Object.entries(scenarios).map(([key, scenario]) => `
        <button class="chip ${key === "balanced" ? "active" : ""}" type="button" data-scenario="${key}">${scenario.label}</button>
    `).join("");

    qs("scenarioChips").addEventListener("click", (event) => {
        const button = event.target.closest("[data-scenario]");
        if (!button) {
            return;
        }
        applyScenario(button.dataset.scenario);
        document.querySelectorAll("[data-scenario]").forEach((chip) => chip.classList.toggle("active", chip === button));
    });
}

function applyScenario(key) {
    const scenario = scenarios[key];
    if (!scenario) {
        return;
    }
    Object.entries(scenario.pollutants).forEach(([id, value]) => qs(id).value = value);
    Object.entries(scenario.weather).forEach(([id, value]) => qs(id).value = value);
    Object.entries(scenario.emissions).forEach(([id, value]) => {
        qs(id).value = value;
        qs(`${id}Value`).textContent = Number(value).toFixed(2);
    });
}

async function apiFetch(path, payload) {
    const response = await fetch(`${API_URL}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });

    if (!response.ok) {
        let message = `Request failed with ${response.status}`;
        try {
            const data = await response.json();
            message = data.detail || message;
        } catch {
            message = response.statusText || message;
        }
        throw new Error(message);
    }

    return response.json();
}

async function checkApi() {
    const status = qs("apiStatus");
    try {
        const response = await fetch(`${API_URL}/health`, { cache: "no-store" });
        if (!response.ok) {
            throw new Error("unhealthy");
        }
        status.className = "api-status ok";
        status.querySelector("span:last-child").textContent = "API online";
    } catch {
        status.className = "api-status fail";
        status.querySelector("span:last-child").textContent = "API offline";
    }
}

async function submitLive(event) {
    event.preventDefault();
    setView("loadingState");
    setControlsDisabled(true);
    try {
        const apiKey = qs("apiKey").value.trim();
        const payload = { place: qs("place").value.trim() };
        if (apiKey) {
            payload.api_key = apiKey;
        }
        renderResult(await apiFetch("/forecast/by-location", payload));
    } catch (error) {
        renderError(error);
    } finally {
        setControlsDisabled(false);
    }
}

async function submitMapPoint(latitude, longitude) {
    setView("loadingState");
    setControlsDisabled(true);
    qs("mapStatus").textContent = "Loading";
    qs("mapPoint").textContent = `${latitude.toFixed(4)}, ${longitude.toFixed(4)}`;
    try {
        const apiKey = qs("apiKey").value.trim();
        const payload = {
            latitude,
            longitude,
            label: `Map point ${latitude.toFixed(4)}, ${longitude.toFixed(4)}`,
        };
        if (apiKey) {
            payload.api_key = apiKey;
        }
        renderResult(await apiFetch("/forecast/by-coordinates", payload));
        qs("mapStatus").textContent = "Forecast ready";
    } catch (error) {
        qs("mapStatus").textContent = "Failed";
        renderError(error);
    } finally {
        setControlsDisabled(false);
    }
}

async function submitManual(event) {
    event.preventDefault();
    setView("loadingState");
    setControlsDisabled(true);
    try {
        const payload = {
            location_name: qs("locationName").value.trim(),
            latitude: numberValue("latitude"),
            longitude: numberValue("longitude"),
            pollutants: Object.fromEntries(pollutantFields.map(([id]) => [id, numberValue(id)])),
            weather: Object.fromEntries(weatherFields.map(([id]) => [id, numberValue(id)])),
            emissions: Object.fromEntries(emissionFields.map(([id]) => [id, numberValue(id)])),
        };
        renderResult(await apiFetch("/forecast", payload));
    } catch (error) {
        renderError(error);
    } finally {
        setControlsDisabled(false);
    }
}

function setControlsDisabled(disabled) {
    document.querySelectorAll("button, input").forEach((element) => {
        if (element.id !== "copySummaryBtn" && element.id !== "exportJsonBtn") {
            element.disabled = disabled;
        }
    });
}

function renderError(error) {
    const message = error.message || "Unable to complete the forecast request.";
    let suggestion = "";
    
    if (message.includes("Location") && message.includes("not found")) {
        suggestion = `<p style="margin-top: 12px; font-size: 0.9rem; color: var(--muted);">💡 Try: Click on the map to select a location, use the quick place chips, or switch to Manual mode to test with custom data.</p>`;
    } else if (message.includes("API key")) {
        suggestion = `<p style="margin-top: 12px; font-size: 0.9rem; color: var(--muted);">💡 The OpenWeather API key is invalid or not set. Leave it blank to use the default key.</p>`;
    } else if (message.includes("rate limit")) {
        suggestion = `<p style="margin-top: 12px; font-size: 0.9rem; color: var(--muted);">💡 Rate limit reached. Please try again in a few moments or switch to Manual mode.</p>`;
    } else if (message.includes("OpenWeather")) {
        suggestion = `<p style="margin-top: 12px; font-size: 0.9rem; color: var(--muted);">💡 OpenWeather service is temporarily unavailable. Try again shortly or use Manual mode.</p>`;
    }
    
    qs("errorState").innerHTML = `
        <div class="alert">
            <strong>Forecast Error</strong>
            <p>${escapeHtml(message)}</p>
            ${suggestion}
        </div>
    `;
    setView("errorState");
}

function renderResult(result) {
    state.result = result;
    state.visiblePollutants = new Set((result.pollutants || []).map((pollutant) => pollutant.pollutant_key));

    qs("resultLocation").textContent = result.location || "-";
    qs("resultSource").textContent = result.source || "-";
    qs("resultCoordinates").textContent = formatCoordinates(result.coordinates);
    qs("alertCount").textContent = String(result.alerts?.length || 0);
    qs("resultNote").textContent = result.note || "";
    qs("basisJson").textContent = JSON.stringify(result.forecast_basis || {}, null, 2);
    qs("copySummaryBtn").disabled = false;

    const siteRiskOrb = qs("siteRiskOrb");
    qs("siteRisk").textContent = result.site_risk || "Moderate";
    siteRiskOrb.className = `risk-orb ${riskClass(result.site_risk)}`;

    const peak = findPeakPollutant(result.pollutants || []);
    qs("peakPollutant").textContent = peak ? `${peak.pollutant} ${peak.peak_forecast} ${peak.unit}` : "-";

    renderAlerts(result.alerts || []);
    renderPollutantFilters(result.pollutants || []);
    renderPredictionTable(result.pollutants || []);
    renderPollutants(result.pollutants || []);
    drawChart(result.pollutants || []);
    qs("chartCaption").textContent = `${(result.pollutants || []).length} pollutants, ${(result.pollutants?.[0]?.forecasts || []).length} horizons`;
    setView("resultState");
}

function findPeakPollutant(pollutants) {
    return pollutants.reduce((winner, item) => {
        if (!winner) {
            return item;
        }
        return item.peak_forecast / item.reference_limit > winner.peak_forecast / winner.reference_limit ? item : winner;
    }, null);
}

function formatCoordinates(coordinates = {}) {
    const lat = coordinates.latitude;
    const lon = coordinates.longitude;
    if (lat === null || lon === null || lat === undefined || lon === undefined) {
        return "Not provided";
    }
    return `${Number(lat).toFixed(4)}, ${Number(lon).toFixed(4)}`;
}

function renderAlerts(alerts) {
    if (!alerts.length) {
        qs("alertsSection").innerHTML = `<div class="alert success">No pollutant is projected to exceed its reference limit.</div>`;
        return;
    }

    qs("alertsSection").innerHTML = alerts.map((alert) => `<div class="alert">${escapeHtml(alert)}</div>`).join("");
}

function renderPollutantFilters(pollutants) {
    qs("pollutantFilters").innerHTML = pollutants.map((pollutant, index) => `
        <button class="filter-chip active" type="button" data-filter="${pollutant.pollutant_key}">
            <span class="filter-dot" style="background:${colors[index % colors.length]}"></span> ${pollutant.pollutant_key.toUpperCase()}
        </button>
    `).join("");
}

function renderPredictionTable(pollutants) {
    const table = qs("predictionTable");
    if (!pollutants.length) {
        table.innerHTML = "";
        return;
    }

    const horizons = pollutants[0].forecasts.map((item) => item.hours_ahead);
    const body = pollutants.map((pollutant) => `
        <tr>
            <td class="component-cell">${escapeHtml(pollutant.pollutant_key.toUpperCase())}</td>
            ${horizons.map((hour) => {
                const match = pollutant.forecasts.find((item) => item.hours_ahead === hour);
                return `<td>${match ? `${match.value} ${escapeHtml(pollutant.unit)}` : "-"}</td>`;
            }).join("")}
        </tr>
    `).join("");

    table.innerHTML = `
        <thead>
            <tr>
                <th>Component</th>
                ${horizons.map((hour) => `<th>${hour} hr</th>`).join("")}
            </tr>
        </thead>
        <tbody>${body}</tbody>
    `;
}

function renderPollutants(pollutants) {
    qs("pollutantGrid").innerHTML = pollutants.map((pollutant) => {
        const ratio = Math.min(1.4, pollutant.peak_forecast / pollutant.reference_limit);
        const width = Math.min(100, Math.max(5, ratio * 100));
        const color = meterColor(pollutant.risk_level);
        return `
            <article class="pollutant-card">
                <div class="pollutant-head">
                    <h3>${escapeHtml(pollutant.pollutant)}</h3>
                    <span class="small-pill ${riskClass(pollutant.risk_level)}">${escapeHtml(pollutant.risk_level)}</span>
                </div>
                <div class="risk-meter" title="Peak versus reference limit">
                    <span style="--meter-width:${width}%; --meter-color:${color}"></span>
                </div>
                <div class="stat-list">
                    <div class="stat-row"><span>Current</span><strong>${pollutant.current} ${pollutant.unit}</strong></div>
                    <div class="stat-row"><span>Peak</span><strong>${pollutant.peak_forecast} ${pollutant.unit}</strong></div>
                    <div class="stat-row"><span>Reference</span><strong>${pollutant.reference_limit} ${pollutant.unit}</strong></div>
                    <div class="stat-row"><span>Driver</span><strong>${escapeHtml(pollutant.dominant_driver)}</strong></div>
                    ${pollutant.calibration_status ? `<div class="stat-row calibration-row"><span>Calibration</span><strong>${escapeHtml(pollutant.calibration_status)}</strong></div>` : ""}
                </div>
                <div class="forecast-mini">
                    ${pollutant.forecasts.map((item) => `<span>${item.hours_ahead}h ${item.value}</span>`).join("")}
                </div>
            </article>
        `;
    }).join("");
}

function meterColor(risk) {
    const value = String(risk).toLowerCase();
    if (value === "good") {
        return "#258a50";
    }
    if (value === "moderate" || value === "elevated") {
        return "#d78a1e";
    }
    return "#c2415a";
}

function drawChart(pollutants) {
    const selected = pollutants.filter((pollutant) => state.visiblePollutants.has(pollutant.pollutant_key));
    const canvas = qs("forecastChart");
    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;
    const padding = { left: 68, right: 34, top: 36, bottom: 60 };
    const plotWidth = width - padding.left - padding.right;
    const plotHeight = height - padding.top - padding.bottom;
    const horizons = selected[0]?.forecasts.map((item) => item.hours_ahead) || [1, 3, 6, 12, 24];
    const values = selected.flatMap((pollutant) => pollutant.forecasts.map((item) => item.value));
    const maxValue = Math.max(1, ...values) * 1.15;
    state.chartPoints = [];

    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = "#f9fcfe";
    ctx.fillRect(0, 0, width, height);

    ctx.strokeStyle = "#d9e2ec";
    ctx.lineWidth = 1;
    ctx.fillStyle = "#64748b";
    ctx.font = "14px system-ui, sans-serif";

    for (let i = 0; i <= 4; i += 1) {
        const y = padding.top + (plotHeight / 4) * i;
        const label = Math.round(maxValue - (maxValue / 4) * i);
        ctx.beginPath();
        ctx.moveTo(padding.left, y);
        ctx.lineTo(width - padding.right, y);
        ctx.stroke();
        ctx.fillText(String(label), 20, y + 5);
    }

    horizons.forEach((hour, index) => {
        const x = padding.left + (plotWidth / Math.max(1, horizons.length - 1)) * index;
        ctx.fillText(`${hour}h`, x - 12, height - 24);
    });

    selected.forEach((pollutant) => {
        const sourceIndex = pollutants.findIndex((item) => item.pollutant_key === pollutant.pollutant_key);
        const color = colors[sourceIndex % colors.length];
        ctx.strokeStyle = color;
        ctx.lineWidth = 3;
        ctx.beginPath();
        pollutant.forecasts.forEach((item, pointIndex) => {
            const x = padding.left + (plotWidth / Math.max(1, horizons.length - 1)) * pointIndex;
            const y = padding.top + plotHeight - (item.value / maxValue) * plotHeight;
            if (pointIndex === 0) {
                ctx.moveTo(x, y);
            } else {
                ctx.lineTo(x, y);
            }
            state.chartPoints.push({ x, y, item, pollutant, color });
        });
        ctx.stroke();

        pollutant.forecasts.forEach((item, pointIndex) => {
            const x = padding.left + (plotWidth / Math.max(1, horizons.length - 1)) * pointIndex;
            const y = padding.top + plotHeight - (item.value / maxValue) * plotHeight;
            ctx.fillStyle = "#ffffff";
            ctx.beginPath();
            ctx.arc(x, y, 5, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = color;
            ctx.lineWidth = 2;
            ctx.stroke();
        });
    });

    selected.forEach((pollutant, index) => {
        const sourceIndex = pollutants.findIndex((item) => item.pollutant_key === pollutant.pollutant_key);
        const legendX = padding.left + (index % 3) * 250;
        const legendY = 22 + Math.floor(index / 3) * 22;
        ctx.fillStyle = colors[sourceIndex % colors.length];
        ctx.fillRect(legendX, legendY - 10, 24, 4);
        ctx.fillStyle = "#101820";
        ctx.fillText(pollutant.pollutant, legendX + 32, legendY - 4);
    });
}

function handleChartMove(event) {
    if (!state.chartPoints.length) {
        return;
    }
    const canvas = qs("forecastChart");
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    const x = (event.clientX - rect.left) * scaleX;
    const y = (event.clientY - rect.top) * scaleY;
    const nearest = state.chartPoints.reduce((winner, point) => {
        const distance = Math.hypot(point.x - x, point.y - y);
        if (!winner || distance < winner.distance) {
            return { ...point, distance };
        }
        return winner;
    }, null);

    const tooltip = qs("chartTooltip");
    if (!nearest || nearest.distance > 42) {
        tooltip.classList.add("hidden");
        return;
    }

    tooltip.innerHTML = `
        <strong>${escapeHtml(nearest.pollutant.pollutant)}</strong>
        ${nearest.item.hours_ahead}h forecast: ${nearest.item.value} ${nearest.pollutant.unit}
    `;
    tooltip.style.left = `${nearest.x / scaleX}px`;
    tooltip.style.top = `${nearest.y / scaleY}px`;
    tooltip.classList.remove("hidden");
}

function hideTooltip() {
    qs("chartTooltip").classList.add("hidden");
}

function copySummary() {
    if (!state.result) {
        return;
    }
    const peak = findPeakPollutant(state.result.pollutants || []);
    const summary = [
        `Location: ${state.result.location}`,
        `Site risk: ${state.result.site_risk}`,
        `Peak pollutant: ${peak ? `${peak.pollutant} ${peak.peak_forecast} ${peak.unit}` : "N/A"}`,
        `Alerts: ${(state.result.alerts || []).length}`,
    ].join("\n");

    navigator.clipboard?.writeText(summary);
    qs("copySummaryBtn").textContent = "Copied";
    window.setTimeout(() => qs("copySummaryBtn").textContent = "Copy summary", 1200);
}

function exportJson() {
    if (!state.result) {
        return;
    }
    const blob = new Blob([JSON.stringify(state.result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `atmos-forecast-${Date.now()}.json`;
    link.click();
    URL.revokeObjectURL(url);
}

function projectLatLng(lat, lng, zoom) {
    const scale = 256 * 2 ** zoom;
    const sinLat = Math.sin((lat * Math.PI) / 180);
    const x = ((lng + 180) / 360) * scale;
    const y = (0.5 - Math.log((1 + sinLat) / (1 - sinLat)) / (4 * Math.PI)) * scale;
    return { x, y };
}

function unprojectPoint(x, y, zoom) {
    const scale = 256 * 2 ** zoom;
    const lng = (x / scale) * 360 - 180;
    const n = Math.PI - (2 * Math.PI * y) / scale;
    const lat = (180 / Math.PI) * Math.atan(0.5 * (Math.exp(n) - Math.exp(-n)));
    return { lat, lng };
}

function renderMap() {
    const mapEl = qs("forecastMap");
    if (!state.map || !mapEl) {
        return;
    }

    const rect = mapEl.getBoundingClientRect();
    let width = rect.width || mapEl.clientWidth || 0;
    let height = rect.height || mapEl.clientHeight || 0;
    
    // Ensure minimum dimensions
    if (width < 280) width = 320;
    if (height < 260) height = 280;
    
    const { center, zoom } = state.map;
    const centerPoint = projectLatLng(center.lat, center.lng, zoom);
    const topLeftX = centerPoint.x - width / 2;
    const topLeftY = centerPoint.y - height / 2;
    const markerPoint = projectLatLng(state.mapMarker.lat, state.mapMarker.lng, zoom);
    const markerLeft = markerPoint.x - topLeftX;
    const markerTop = markerPoint.y - topLeftY;
    const latLines = [8, 10, 12, 14, 16];
    const lngLines = [76, 78, 80, 82];
    const cityPins = mapPlaces.map((place) => {
        const point = projectLatLng(place.lat, place.lng, zoom);
        const left = point.x - topLeftX;
        const top = point.y - topLeftY;
        return `
            <button
                class="map-city"
                type="button"
                style="left:${left}px; top:${top}px;"
                data-lat="${place.lat}"
                data-lng="${place.lng}"
                aria-label="Forecast ${escapeHtml(place.name)}"
            >
                <span></span>${escapeHtml(place.name)}
            </button>
        `;
    }).join("");
    const gridLines = [
        ...latLines.map((lat) => {
            const point = projectLatLng(lat, center.lng, zoom);
            return `<span class="map-grid-line lat-line" style="top:${point.y - topLeftY}px;">${lat}N</span>`;
        }),
        ...lngLines.map((lng) => {
            const point = projectLatLng(center.lat, lng, zoom);
            return `<span class="map-grid-line lng-line" style="left:${point.x - topLeftX}px;">${lng}E</span>`;
        }),
    ].join("");

    mapEl.innerHTML = `
        <div class="map-canvas">
            <div class="map-water"></div>
            <div class="map-land land-main"></div>
            <div class="map-land land-south"></div>
            <div class="map-road road-one"></div>
            <div class="map-road road-two"></div>
            ${gridLines}
            ${cityPins}
            <button class="map-zoom zoom-in" type="button" aria-label="Zoom in">+</button>
            <button class="map-zoom zoom-out" type="button" aria-label="Zoom out">-</button>
            <span class="map-marker" style="left:${markerLeft}px; top:${markerTop}px;"></span>
            <span class="map-credit">Local selectable map</span>
        </div>
    `;

    mapEl.querySelector(".zoom-in").addEventListener("click", (event) => {
        event.stopPropagation();
        state.map.zoom = Math.min(17, state.map.zoom + 1);
        renderMap();
    });
    mapEl.querySelector(".zoom-out").addEventListener("click", (event) => {
        event.stopPropagation();
        state.map.zoom = Math.max(4, state.map.zoom - 1);
        renderMap();
    });
    mapEl.querySelectorAll(".map-city").forEach((button) => {
        button.addEventListener("click", (event) => {
            event.stopPropagation();
            const lat = Number(button.dataset.lat);
            const lng = Number(button.dataset.lng);
            state.mapMarker = { lat, lng };
            state.map.center = { lat, lng };
            renderMap();
            submitMapPoint(lat, lng);
        });
    });
}

function initMap() {
    const mapEl = qs("forecastMap");
    if (!mapEl) {
        qs("mapStatus").textContent = "Map unavailable";
        return;
    }

    state.map = {
        center: { lat: 13.0827, lng: 80.2707 },
        zoom: 11,
    };

    mapEl.addEventListener("click", (event) => {
        if (event.target.closest(".map-zoom")) {
            return;
        }
        const rect = mapEl.getBoundingClientRect();
        const centerPoint = projectLatLng(state.map.center.lat, state.map.center.lng, state.map.zoom);
        const pointX = centerPoint.x - rect.width / 2 + (event.clientX - rect.left);
        const pointY = centerPoint.y - rect.height / 2 + (event.clientY - rect.top);
        const { lat, lng } = unprojectPoint(pointX, pointY, state.map.zoom);
        state.mapMarker = { lat, lng };
        state.map.center = { lat, lng };
        renderMap();
        submitMapPoint(lat, lng);
    });

    window.addEventListener("resize", renderMap);
    renderMap();
}

function updateMapForPlace(placeName) {
    const coords = placeCoordinates[placeName];
    if (coords && state.map) {
        state.mapMarker = { lat: coords.lat, lng: coords.lng };
        state.map.center = { lat: coords.lat, lng: coords.lng };
        state.map.zoom = 11;
        renderMap();
    }
}

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function init() {
    renderNumberInputs("pollutantInputs", pollutantFields);
    renderNumberInputs("weatherInputs", weatherFields);
    renderEmissionInputs();
    renderQuickActions();
    initMap();

    qs("liveModeBtn").addEventListener("click", () => setMode("live"));
    qs("manualModeBtn").addEventListener("click", () => setMode("manual"));
    qs("liveForm").addEventListener("submit", submitLive);
    qs("manualForm").addEventListener("submit", submitManual);
    qs("copySummaryBtn").addEventListener("click", copySummary);
    qs("exportJsonBtn").addEventListener("click", exportJson);
    qs("forecastChart").addEventListener("mousemove", handleChartMove);
    qs("forecastChart").addEventListener("mouseleave", hideTooltip);
    qs("place").addEventListener("change", (event) => {
        updateMapForPlace(event.target.value.trim());
    });
    qs("pollutantFilters").addEventListener("click", (event) => {
        const button = event.target.closest("[data-filter]");
        if (!button || !state.result) {
            return;
        }
        const key = button.dataset.filter;
        if (state.visiblePollutants.has(key) && state.visiblePollutants.size > 1) {
            state.visiblePollutants.delete(key);
        } else {
            state.visiblePollutants.add(key);
        }
        button.classList.toggle("active", state.visiblePollutants.has(key));
        drawChart(state.result.pollutants || []);
    });

    checkApi();
    window.setInterval(checkApi, 15000);
}

init();
