"""
Timeline Map Engine for URBAN SCOPE: Bengaluru Urban Growth Platform
Generates an interactive, 60fps Leaflet-powered time machine interface.
Enables continuous scrubbing from 2015 to 2027 with zero page reloads.
"""

import base64
import json
from pathlib import Path
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent


@st.cache_data
def get_encoded_overlays(v=2):
    """Load and base64-encode all web overlay PNGs."""
    overlay_dir = ROOT_DIR / "outputs/phase5/web_overlays"
    overlays = {}
    keys = [
        "urban_2015",
        "urban_2017",
        "urban_2019",
        "urban_2021",
        "urban_2023",
        "urban_2025",
        "forecast_2027_035",
        "forecast_2027_050",
        "newly_urbanized_2015_2025",
        "sensitive_interval",
    ]
    for k in keys:
        p = overlay_dir / f"{k}.png"
        if p.exists():
            with open(p, "rb") as fp:
                overlays[k] = base64.b64encode(fp.read()).decode("utf-8")
        else:
            overlays[k] = ""
    return overlays


@st.cache_data
def get_boundary_geojson_str():
    """Load boundary GeoJSON string."""
    p = ROOT_DIR / "data/raw/bengaluru_boundary.geojson"
    if p.exists():
        with open(p, "r", encoding="utf-8") as f:
            return f.read()
    return "{}"


def generate_timeline_map_html(initial_year=2025.0, initial_threshold=0.35):
    """
    Generate the complete, responsive Leaflet Time-Machine HTML component.
    All layer transitions, opacity interpolations, HUD updates, and playback
    run client-side in JavaScript at 60 FPS with zero server roundtrips.
    """
    overlays = get_encoded_overlays()
    geojson_str = get_boundary_geojson_str()

    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Urban Scope Time Machine</title>
    <!-- Leaflet CSS & JS -->
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            -webkit-font-smoothing: antialiased;
        }}
        html, body {{
            height: 100%;
            width: 100%;
            overflow: hidden;
            background: #F7F7F5;
            color: #212529;
        }}
        #map-container {{
            position: relative;
            width: 100%;
            height: 100%;
        }}
        #map {{
            width: 100%;
            height: 100%;
            background: #EFEFEA;
        }}
        
        /* Floating Heads-Up Display (HUD) */
        .hud-card {{
            position: absolute;
            background: rgba(255, 255, 255, 0.94);
            backdrop-filter: blur(8px);
            border: 1px solid #E2E4DE;
            border-radius: 8px;
            box-shadow: 0 4px 14px rgba(0,0,0,0.08);
            z-index: 1000;
            pointer-events: auto;
        }}
        
        #stats-hud {{
            top: 14px;
            left: 14px;
            padding: 16px 20px;
            width: 320px;
        }}
        
        .year-display-row {{
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            margin-bottom: 6px;
        }}
        .current-year {{
            font-size: 2.3rem;
            font-weight: 850;
            color: #1F3A2B;
            letter-spacing: -0.04em;
            line-height: 1;
        }}
        .fraction-tag {{
            font-size: 0.82rem;
            font-weight: 600;
            color: #5C675E;
        }}
        
        .status-badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 750;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 12px;
            transition: all 0.25s ease;
        }}
        .status-observed {{
            background: #E8EFEA;
            color: #1F3A2B;
            border: 1px solid #BDD1C4;
        }}
        .status-predicted {{
            background: #FFF9ED;
            color: #854D0E;
            border: 1px solid #F1D49B;
        }}
        
        .metric-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin-bottom: 12px;
        }}
        .metric-box {{
            background: #F7F7F5;
            padding: 8px 10px;
            border-radius: 6px;
            border: 1px solid #EAECE6;
        }}
        .metric-lbl {{
            font-size: 0.72rem;
            color: #6C7A70;
            font-weight: 600;
            text-transform: uppercase;
        }}
        .metric-val {{
            font-size: 1.15rem;
            color: #1F3A2B;
            font-weight: 750;
            margin-top: 2px;
        }}
        .metric-delta {{
            font-size: 0.72rem;
            color: #4A6B56;
            font-weight: 600;
        }}
        
        .explanation-text {{
            font-size: 0.78rem;
            color: #5C675E;
            line-height: 1.45;
            border-top: 1px solid #EAECE6;
            padding-top: 8px;
        }}
        
        /* Floating Controls & Corridors (Top Right) */
        #controls-hud {{
            top: 14px;
            right: 14px;
            padding: 12px 16px;
            width: 250px;
        }}
        .ctrl-title {{
            font-size: 0.75rem;
            font-weight: 700;
            color: #1F3A2B;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 8px;
        }}
        .ctrl-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 8px;
            font-size: 0.8rem;
        }}
        .ctrl-select, .ctrl-btn {{
            background: #FFFFFF;
            border: 1px solid #D1D5DB;
            border-radius: 4px;
            padding: 4px 8px;
            font-size: 0.78rem;
            color: #212529;
            cursor: pointer;
        }}
        
        .corridor-btn-row {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 5px;
            margin-top: 8px;
        }}
        .corridor-btn {{
            background: #F4F6F3;
            border: 1px solid #D5DBD3;
            border-radius: 4px;
            padding: 5px 6px;
            font-size: 0.72rem;
            font-weight: 600;
            color: #1F3A2B;
            text-align: center;
            cursor: pointer;
            transition: all 0.2s;
        }}
        .corridor-btn:hover {{
            background: #E8EFEA;
            border-color: #4A6B56;
        }}
        
        /* Integrated Timeline Bottom Tray */
        #timeline-tray {{
            position: absolute;
            bottom: 18px;
            left: 50%;
            transform: translateX(-50%);
            width: calc(100% - 40px);
            max-width: 980px;
            background: rgba(255, 255, 255, 0.96);
            backdrop-filter: blur(10px);
            border: 1px solid #DCE0D9;
            border-radius: 10px;
            box-shadow: 0 6px 20px rgba(0,0,0,0.12);
            padding: 14px 22px;
            z-index: 1000;
        }}
        
        .timeline-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 10px;
        }}
        .timeline-title-wrap {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .play-btn {{
            background: #1F3A2B;
            color: #FFFFFF;
            border: none;
            border-radius: 50px;
            width: 32px;
            height: 32px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            font-size: 0.9rem;
            transition: background 0.2s;
        }}
        .play-btn:hover {{
            background: #2D543E;
        }}
        .timeline-label {{
            font-size: 0.84rem;
            font-weight: 750;
            color: #1F3A2B;
            letter-spacing: 0.05em;
            text-transform: uppercase;
        }}
        .epoch-nav-btn {{
            background: #F0F2EE;
            border: 1px solid #D5DBD3;
            border-radius: 4px;
            padding: 3px 8px;
            font-size: 0.74rem;
            font-weight: 600;
            color: #1F3A2B;
            cursor: pointer;
            margin-left: 4px;
        }}
        
        /* Draggable Range Slider */
        .slider-wrap {{
            position: relative;
            margin: 10px 0 6px 0;
            width: 100%;
        }}
        input[type="range"] {{
            -webkit-appearance: none;
            width: 100%;
            height: 7px;
            border-radius: 5px;
            background: linear-gradient(to right, #4A6B56 0%, #4A6B56 83.33%, #D97706 83.33%, #D97706 100%);
            outline: none;
            cursor: pointer;
            margin: 0;
        }}
        input[type="range"]::-webkit-slider-thumb {{
            -webkit-appearance: none;
            width: 22px;
            height: 22px;
            border-radius: 50%;
            background: #FFFFFF;
            border: 3px solid #1F3A2B;
            box-shadow: 0 2px 6px rgba(0,0,0,0.3);
            cursor: grab;
            transition: transform 0.1s, border-color 0.2s;
        }}
        input[type="range"]::-webkit-slider-thumb:active {{
            cursor: grabbing;
            transform: scale(1.18);
            border-color: #D97706;
        }}
        
        /* Timeline Ticks */
        .timeline-ticks {{
            display: flex;
            justify-content: space-between;
            position: relative;
            padding: 0 2px;
            font-size: 0.72rem;
            font-weight: 700;
            color: #5C675E;
        }}
        .tick-item {{
            cursor: pointer;
            text-align: center;
            transition: color 0.2s;
        }}
        .tick-item:hover {{
            color: #1F3A2B;
        }}
        .tick-predicted {{
            color: #B45309;
        }}
        .tick-predicted::after {{
            content: " [AI]";
            font-size: 0.65rem;
            font-weight: 800;
        }}
    </style>
</head>
<body>
    <div id="map-container">
        <!-- Interactive Map -->
        <div id="map"></div>

        <!-- Floating Heads-Up Display (Live Statistics HUD) -->
        <div id="stats-hud" class="hud-card">
            <div class="year-display-row">
                <span id="disp-year" class="current-year">2025.0</span>
                <span id="disp-fraction" class="fraction-tag">SATELLITE EPOCH</span>
            </div>
            
            <div id="disp-badge" class="status-badge status-observed">
                🛰️ OBSERVED SATELLITE DATA
            </div>
            
            <div class="metric-grid">
                <div class="metric-box">
                    <div class="metric-lbl">Built-up Area</div>
                    <div id="disp-area" class="metric-val">1,066.69 km²</div>
                    <div id="disp-delta-km2" class="metric-delta">+310.45 km² (10-Yr)</div>
                </div>
                <div class="metric-box">
                    <div class="metric-lbl">Urban Share</div>
                    <div id="disp-pct" class="metric-val">48.39%</div>
                    <div id="disp-pct-pts" class="metric-delta">+14.08% Points</div>
                </div>
            </div>
            
            <div id="disp-explanation" class="explanation-text">
                Dynamic World & Landsat 8/9 consensus classification of built-up surfaces across Bengaluru Urban District.
            </div>
            
            <div style="margin-top: 10px; padding: 8px 10px; background: #F2F5F1; border-left: 3px solid #1F3A2B; border-radius: 4px; font-size: 0.73rem; color: #1F3A2B; line-height: 1.45;">
                <b>💡 What is actually changing?</b><br/>
                • <b>Red Area (🟥):</b> Concrete city (houses, roads, IT parks).<br/>
                • <b>When you drag forward:</b> The red area physically expands outward into the surrounding countryside as farmland converts to buildings.<br/>
                • <b>Beyond 2025 (🟧 Amber):</b> Shows the ConvLSTM AI predicted future expansion for 2027.
            </div>
        </div>

        <!-- Floating Layer & Corridor Controls (Top-Right) -->
        <div id="controls-hud" class="hud-card">
            <div class="ctrl-title">Map Controls</div>
            
            <div class="ctrl-row">
                <span>Base Map:</span>
                <select id="sel-basemap" class="ctrl-select" onchange="changeBaseMap(this.value)">
                    <option value="osm">OpenStreetMap</option>
                    <option value="gray" selected>Minimal Gray</option>
                    <option value="satellite">Satellite (Esri)</option>
                </select>
            </div>
            
            <div class="ctrl-row">
                <span>2027 Scenario:</span>
                <select id="sel-threshold" class="ctrl-select" onchange="setThreshold(parseFloat(this.value))">
                    <option value="0.35" selected>θ = 0.35 (Calibrated)</option>
                    <option value="0.50">θ = 0.50 (Conservative)</option>
                </select>
            </div>

            <div class="ctrl-row">
                <span>Layer Opacity:</span>
                <input type="range" id="layer-opacity" min="0.3" max="1.0" step="0.05" value="0.82" style="width: 100px; height: 5px;" oninput="updateMasterOpacity(parseFloat(this.value))">
            </div>

            <div class="ctrl-title" style="margin-top: 10px;">Visual Map Legend</div>
            <div style="font-size: 0.77rem; line-height: 1.6; margin-bottom: 8px; background: #F8F9FA; padding: 6px 10px; border-radius: 4px; border: 1px solid #EAECE6;">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="display: inline-block; width: 14px; height: 14px; background: #C0392B; border-radius: 3px;"></span>
                    <span><b>Observed Built-up</b> (2015–2025)</span>
                </div>
                <div style="display: flex; align-items: center; gap: 8px; margin-top: 4px;">
                    <span style="display: inline-block; width: 14px; height: 14px; background: #D97706; border-radius: 3px;"></span>
                    <span><b>Predicted Sprawl</b> (2027 AI)</span>
                </div>
                <div style="display: flex; align-items: center; gap: 8px; margin-top: 4px;">
                    <span style="display: inline-block; width: 14px; height: 14px; background: #E2E4DE; border: 1px solid #AAA; border-radius: 3px;"></span>
                    <span><b>Rural / Farmland</b> (Base Map)</span>
                </div>
            </div>

            <div class="ctrl-title" style="margin-top: 8px;">Quick Corridor Zoom</div>
            <div class="corridor-btn-row">
                <div class="corridor-btn" onclick="zoomCorridor('all')">Citywide</div>
                <div class="corridor-btn" onclick="zoomCorridor('whitefield')">Whitefield (E)</div>
                <div class="corridor-btn" onclick="zoomCorridor('ecity')">E-City (S)</div>
                <div class="corridor-btn" onclick="zoomCorridor('airport')">Airport (N)</div>
            </div>
        </div>

        <!-- Bottom Timeline Slider & Scrubbing Tray -->
        <div id="timeline-tray">
            <div class="timeline-header">
                <div class="timeline-title-wrap">
                    <button id="btn-play" class="play-btn" onclick="togglePlay()" title="Play / Pause Timeline">▶</button>
                    <span class="timeline-label">DRAG TO SCRUB URBAN TIME MACHINE</span>
                </div>
                <div>
                    <button class="epoch-nav-btn" onclick="stepEpoch(-1)">⏮ Prev Epoch</button>
                    <button class="epoch-nav-btn" onclick="stepEpoch(1)">Next Epoch ⏭</button>
                    <button class="epoch-nav-btn" onclick="toggleSpeed()" id="btn-speed">1.0x</button>
                </div>
            </div>
            
            <div class="slider-wrap">
                <input type="range" id="time-slider" min="2015.0" max="2027.0" step="0.05" value="{initial_year}" oninput="onSliderMove(parseFloat(this.value))" />
            </div>
            
            <div class="timeline-ticks">
                <span class="tick-item" onclick="jumpTo(2015.0)">2015</span>
                <span class="tick-item" onclick="jumpTo(2017.0)">2017</span>
                <span class="tick-item" onclick="jumpTo(2019.0)">2019</span>
                <span class="tick-item" onclick="jumpTo(2021.0)">2021</span>
                <span class="tick-item" onclick="jumpTo(2023.0)">2023</span>
                <span class="tick-item" onclick="jumpTo(2025.0)" style="font-weight: 850; color: #1F3A2B;">2025 (Observed)</span>
                <span class="tick-item tick-predicted" onclick="jumpTo(2027.0)">2027 Forecast</span>
            </div>
        </div>
    </div>

    <!-- Application Script -->
    <script>
        // Official Validated Checkpoint Statistics
        const MILESTONES = [
            {{ year: 2015.0, area: 756.24, pct: 34.31, status: "observed", key: "urban_2015" }},
            {{ year: 2017.0, area: 802.01, pct: 36.39, status: "observed", key: "urban_2017" }},
            {{ year: 2019.0, area: 860.18, pct: 39.03, status: "observed", key: "urban_2019" }},
            {{ year: 2021.0, area: 904.89, pct: 41.05, status: "observed", key: "urban_2021" }},
            {{ year: 2023.0, area: 973.85, pct: 44.18, status: "observed", key: "urban_2023" }},
            {{ year: 2025.0, area: 1066.69, pct: 48.39, status: "observed", key: "urban_2025" }},
            {{ year: 2027.0, area_035: 1097.41, pct_035: 49.79, area_050: 1005.09, pct_050: 45.60, status: "predicted" }}
        ];

        // Base64 Overlays
        const OVERLAYS_B64 = {json.dumps(overlays)};
        const GEOJSON_DATA = {geojson_str};
        const BOUNDS = [[12.654884, 77.322716], [13.235021, 77.840358]];

        // State Variables
        let currentYear = {initial_year};
        let activeThreshold = {initial_threshold};
        let masterOpacity = 0.82;
        let isPlaying = false;
        let playInterval = null;
        let playSpeed = 1.0;

        // Initialize Map
        const map = L.map('map', {{
            center: [12.9716, 77.5946],
            zoom: 11,
            zoomControl: false,
            attributionControl: false
        }});
        L.control.zoom({{ position: 'topleft' }}).addTo(map);

        // Base Map Tile Layers
        const baseLayers = {{
            osm: L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{ maxZoom: 18 }}),
            gray: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ maxZoom: 18 }}),
            satellite: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ maxZoom: 18 }})
        }};
        baseLayers.gray.addTo(map);

        function changeBaseMap(type) {{
            Object.values(baseLayers).forEach(l => map.removeLayer(l));
            if (baseLayers[type]) baseLayers[type].addTo(map);
        }}

        // Add Boundary GeoJSON
        if (GEOJSON_DATA && GEOJSON_DATA.features) {{
            L.geoJSON(GEOJSON_DATA, {{
                style: {{
                    color: '#1F3A2B',
                    weight: 2.2,
                    fillColor: 'transparent'
                }}
            }}).addTo(map);
        }}

        // Instantiate Image Overlays
        const overlayLayers = {{}};
        const layerKeys = ['urban_2015', 'urban_2017', 'urban_2019', 'urban_2021', 'urban_2023', 'urban_2025', 'forecast_2027_035', 'forecast_2027_050'];
        
        layerKeys.forEach(k => {{
            if (OVERLAYS_B64[k]) {{
                overlayLayers[k] = L.imageOverlay('data:image/png;base64,' + OVERLAYS_B64[k], BOUNDS, {{
                    opacity: 0,
                    interactive: false
                }}).addTo(map);
            }}
        }});

        // Corridor Coordinates for Quick Zoom
        const CORRIDORS = {{
            all: {{ center: [12.9716, 77.5946], zoom: 11 }},
            whitefield: {{ center: [12.9750, 77.7350], zoom: 13 }},
            ecity: {{ center: [12.8450, 77.6700], zoom: 13 }},
            airport: {{ center: [13.1400, 77.6300], zoom: 12 }}
        }};

        function zoomCorridor(name) {{
            const c = CORRIDORS[name];
            if (c) map.flyTo(c.center, c.zoom, {{ duration: 1.2 }});
        }}

        // Master Opacity Control
        function updateMasterOpacity(val) {{
            masterOpacity = val;
            updateMapForYear(currentYear);
        }}

        // Scenario Threshold Control
        function setThreshold(th) {{
            activeThreshold = th;
            updateMapForYear(currentYear);
        }}

        // Year Change / Slider Move
        function onSliderMove(yr) {{
            currentYear = yr;
            updateMapForYear(yr);
        }}

        function jumpTo(yr) {{
            currentYear = yr;
            document.getElementById('time-slider').value = yr;
            updateMapForYear(yr);
        }}

        function stepEpoch(direction) {{
            const epochYears = [2015, 2017, 2019, 2021, 2023, 2025, 2027];
            let target;
            if (direction > 0) {{
                target = epochYears.find(y => y > currentYear + 0.05);
                if (!target) target = 2027;
            }} else {{
                target = [...epochYears].reverse().find(y => y < currentYear - 0.05);
                if (!target) target = 2015;
            }}
            jumpTo(target);
        }}

        // Core 60fps Continuous Map & HUD Transformation Engine
        function updateMapForYear(yr) {{
            // 1. Reset all overlay opacities
            Object.values(overlayLayers).forEach(l => l.setOpacity(0));

            const years = [2015, 2017, 2019, 2021, 2023, 2025, 2027];
            let prevYear = 2015;
            let nextYear = 2017;
            let prevIdx = 0;

            for (let i = 0; i < years.length - 1; i++) {{
                if (yr >= years[i] && yr <= years[i + 1]) {{
                    prevYear = years[i];
                    nextYear = years[i + 1];
                    prevIdx = i;
                    break;
                }}
            }}

            const fraction = (yr - prevYear) / (nextYear - prevYear);

            // Determine active forecast key based on threshold
            const forecastKey = activeThreshold === 0.35 ? 'forecast_2027_035' : 'forecast_2027_050';

            // Key mapping helper
            function getKey(y) {{
                if (y === 2027) return forecastKey;
                return 'urban_' + y;
            }}

            const kPrev = getKey(prevYear);
            const kNext = getKey(nextYear);

            // Smooth cumulative rendering
            // Keep base layer solid, smoothly crossfade newly urbanizing expansion
            if (overlayLayers[kPrev]) {{
                overlayLayers[kPrev].setOpacity(masterOpacity);
            }}
            if (overlayLayers[kNext] && fraction > 0) {{
                overlayLayers[kNext].setOpacity(masterOpacity * fraction);
            }}

            // 2. Interpolate Statistics
            let prevArea, nextArea, prevPct, nextPct;
            const mPrev = MILESTONES[prevIdx];
            const mNext = MILESTONES[prevIdx + 1];

            prevArea = prevYear === 2027 ? (activeThreshold === 0.35 ? mPrev.area_035 : mPrev.area_050) : mPrev.area;
            prevPct = prevYear === 2027 ? (activeThreshold === 0.35 ? mPrev.pct_035 : mPrev.pct_050) : mPrev.pct;

            nextArea = nextYear === 2027 ? (activeThreshold === 0.35 ? mNext.area_035 : mNext.area_050) : mNext.area;
            nextPct = nextYear === 2027 ? (activeThreshold === 0.35 ? mNext.pct_035 : mNext.pct_050) : mNext.pct;

            const currArea = prevArea + (nextArea - prevArea) * fraction;
            const currPct = prevPct + (nextPct - prevPct) * fraction;
            const delta2015 = currArea - 756.24;
            const pctPts2015 = currPct - 34.31;

            // 3. Update HUD Elements
            const isExact = (yr % 2 === 1 && yr <= 2025) || yr === 2027;
            const isFuture = yr > 2025.0;

            document.getElementById('disp-year').innerText = isExact ? yr.toFixed(0) : yr.toFixed(1);
            document.getElementById('disp-fraction').innerText = isExact ? (isFuture ? "PREDICTION CHECKPOINT" : "OBSERVED SATELLITE EPOCH") : "INTERPOLATED TRANSITION";
            document.getElementById('disp-area').innerText = currArea.toFixed(2) + " km²";
            document.getElementById('disp-pct').innerText = currPct.toFixed(2) + "%";
            document.getElementById('disp-delta-km2').innerText = "+" + delta2015.toFixed(2) + " km² (vs 2015)";
            document.getElementById('disp-pct-pts').innerText = "+" + pctPts2015.toFixed(2) + "% Points";

            const badge = document.getElementById('disp-badge');
            const explanation = document.getElementById('disp-explanation');

            if (isFuture) {{
                badge.className = "status-badge status-predicted";
                badge.innerText = "⚠️ MODEL PREDICTION — NOT OBSERVED GROUND TRUTH";
                if (yr === 2027) {{
                    explanation.innerText = "ConvLSTM neural network forecast for 2027 at threshold θ = " + activeThreshold + ". Fully extrapolated future urban footprint.";
                }} else {{
                    explanation.innerText = "Interpolated visual transition from 2025 observed satellite baseline to 2027 ConvLSTM deep learning forecast.";
                }}
            }} else {{
                badge.className = "status-badge status-observed";
                badge.innerText = "🛰️ OBSERVED SATELLITE DATA";
                if (isExact) {{
                    explanation.innerText = "Measured ground classification derived from Landsat 8/9 surface reflectance and Dynamic World built-up consensus.";
                }} else {{
                    explanation.innerText = "Smooth visual interpolation between observed " + prevYear + " and " + nextYear + " satellite composites.";
                }}
            }}
        }}

        // Play / Pause Animation Loop
        function togglePlay() {{
            isPlaying = !isPlaying;
            const btn = document.getElementById('btn-play');
            if (isPlaying) {{
                btn.innerText = "⏸";
                startPlayback();
            }} else {{
                btn.innerText = "▶";
                stopPlayback();
            }}
        }}

        function startPlayback() {{
            stopPlayback();
            const step = 0.04 * playSpeed;
            playInterval = setInterval(() => {{
                currentYear += step;
                if (currentYear > 2027.0) {{
                    currentYear = 2015.0; // Loop back
                }}
                document.getElementById('time-slider').value = currentYear;
                updateMapForYear(currentYear);
            }}, 50);
        }}

        function stopPlayback() {{
            if (playInterval) {{
                clearInterval(playInterval);
                playInterval = null;
            }}
        }}

        function toggleSpeed() {{
            if (playSpeed === 1.0) playSpeed = 2.0;
            else if (playSpeed === 2.0) playSpeed = 0.5;
            else playSpeed = 1.0;
            document.getElementById('btn-speed').innerText = playSpeed.toFixed(1) + "x";
            if (isPlaying) startPlayback();
        }}

        // Initial trigger
        updateMapForYear({initial_year});
    </script>
</body>
</html>
"""
    return html

