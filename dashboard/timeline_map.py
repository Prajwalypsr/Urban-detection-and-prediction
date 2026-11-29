"""
Timeline Map Engine for URBAN SCOPE: Bengaluru Urban Growth Platform
Generates an interactive, 60fps Leaflet-powered time machine interface.
Elevated to enterprise-grade dark command-center aesthetic inspired by Mapbox & Kepler.gl.
"""

import base64
import json
from pathlib import Path
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent


@st.cache_data
def get_encoded_overlays(v=3):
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
    Generate the responsive Leaflet Time-Machine HTML component.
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
    <title>Urban Scope Geospatial Time Machine</title>
    <!-- Fonts -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
    <!-- Leaflet CSS & JS -->
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            -webkit-font-smoothing: antialiased;
        }}
        html, body {{
            height: 100%;
            width: 100%;
            overflow: hidden;
            background: #080B11;
            color: #F8FAFC;
        }}
        #map-container {{
            position: relative;
            width: 100%;
            height: 100%;
            background: #080B11;
        }}
        #map {{
            width: 100%;
            height: 100%;
            background: #0B0F19;
        }}

        /* Custom Leaflet Controls */
        .leaflet-control-zoom {{
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            box-shadow: 0 4px 16px rgba(0,0,0,0.4) !important;
            border-radius: 8px !important;
            overflow: hidden;
        }}
        .leaflet-control-zoom a {{
            background-color: rgba(15, 21, 35, 0.85) !important;
            color: #00F2FE !important;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
            backdrop-filter: blur(8px);
        }}
        .leaflet-control-zoom a:hover {{
            background-color: rgba(25, 35, 55, 0.95) !important;
            color: #FFFFFF !important;
        }}
        
        /* Floating Glass HUD Panels */
        .hud-card {{
            position: absolute;
            background: rgba(11, 15, 25, 0.85);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            box-shadow: 0 12px 36px rgba(0, 0, 0, 0.5);
            z-index: 1000;
            pointer-events: auto;
            color: #F8FAFC;
        }}
        
        /* Left Telemetry HUD */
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
            font-size: 2.2rem;
            font-weight: 800;
            color: #00F2FE;
            letter-spacing: -0.03em;
            line-height: 1;
            font-family: 'JetBrains Mono', monospace;
            text-shadow: 0 0 16px rgba(0, 242, 254, 0.35);
        }}
        .current-year.predicted {{
            color: #F59E0B;
            text-shadow: 0 0 16px rgba(245, 158, 11, 0.35);
        }}
        .fraction-tag {{
            font-size: 0.72rem;
            font-weight: 700;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }}
        
        .status-badge {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 10px;
            border-radius: 9999px;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 12px;
            transition: all 0.25s ease;
        }}
        .status-observed {{
            background: rgba(0, 242, 254, 0.08);
            color: #00F2FE;
            border: 1px solid rgba(0, 242, 254, 0.3);
        }}
        .status-predicted {{
            background: rgba(245, 158, 11, 0.1);
            color: #F59E0B;
            border: 1px solid rgba(245, 158, 11, 0.3);
        }}
        
        .metric-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin-bottom: 12px;
        }}
        .metric-box {{
            background: rgba(255, 255, 255, 0.03);
            padding: 10px 12px;
            border-radius: 8px;
            border: 1px solid rgba(255, 255, 255, 0.06);
        }}
        .metric-lbl {{
            font-size: 0.7rem;
            color: #94A3B8;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }}
        .metric-val {{
            font-size: 1.15rem;
            color: #FFFFFF;
            font-weight: 750;
            margin-top: 2px;
            font-family: 'JetBrains Mono', monospace;
        }}
        .metric-delta {{
            font-size: 0.72rem;
            color: #10B981;
            font-weight: 600;
            margin-top: 1px;
        }}

        /* Legend Box */
        .legend-box {{
            padding: 8px 10px;
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.06);
            border-radius: 8px;
            margin-top: 6px;
        }}
        .legend-row {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.75rem;
            color: #94A3B8;
        }}
        .legend-row + .legend-row {{
            margin-top: 4px;
        }}
        .legend-dot {{
            width: 10px;
            height: 10px;
            border-radius: 3px;
        }}
        
        /* Floating Controls & Corridors (Top Right) */
        #controls-hud {{
            top: 14px;
            right: 14px;
            padding: 14px 16px;
            width: 250px;
        }}
        .ctrl-title {{
            font-size: 0.72rem;
            font-weight: 700;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 8px;
        }}
        .ctrl-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 8px;
            font-size: 0.78rem;
            color: #94A3B8;
        }}
        .ctrl-select {{
            background: #141C2E;
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 6px;
            padding: 4px 8px;
            font-size: 0.75rem;
            color: #F8FAFC;
            cursor: pointer;
            outline: none;
        }}
        .ctrl-select:focus {{
            border-color: #00F2FE;
        }}
        
        .corridor-btn-row {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 6px;
            margin-top: 6px;
        }}
        .corridor-btn {{
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 6px;
            padding: 6px 8px;
            font-size: 0.72rem;
            font-weight: 600;
            color: #CBD5E1;
            text-align: center;
            cursor: pointer;
            transition: all 0.2s;
        }}
        .corridor-btn:hover {{
            background: rgba(0, 242, 254, 0.08);
            border-color: rgba(0, 242, 254, 0.4);
            color: #00F2FE;
        }}
        
        /* Integrated Timeline Bottom Tray */
        #timeline-tray {{
            position: absolute;
            bottom: 16px;
            left: 50%;
            transform: translateX(-50%);
            width: calc(100% - 40px);
            max-width: 960px;
            background: rgba(11, 15, 25, 0.9);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 14px;
            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.6);
            padding: 12px 20px;
            z-index: 1000;
        }}
        
        .timeline-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 8px;
        }}
        .timeline-title-wrap {{
            display: flex;
            align-items: center;
            gap: 12px;
        }}
        .play-btn {{
            background: #00F2FE;
            color: #080B11;
            border: none;
            border-radius: 50%;
            width: 32px;
            height: 32px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            font-size: 0.85rem;
            font-weight: 800;
            transition: all 0.2s;
            box-shadow: 0 0 12px rgba(0, 242, 254, 0.4);
        }}
        .play-btn:hover {{
            transform: scale(1.08);
            box-shadow: 0 0 18px rgba(0, 242, 254, 0.6);
        }}
        .timeline-label {{
            font-size: 0.76rem;
            font-weight: 700;
            color: #94A3B8;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }}
        .epoch-nav-btn {{
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 6px;
            padding: 4px 10px;
            font-size: 0.72rem;
            font-weight: 600;
            color: #CBD5E1;
            cursor: pointer;
            margin-left: 4px;
            transition: all 0.2s;
        }}
        .epoch-nav-btn:hover {{
            background: rgba(255, 255, 255, 0.08);
            color: #FFFFFF;
        }}
        
        /* Draggable Range Slider */
        .slider-wrap {{
            position: relative;
            margin: 8px 0 6px 0;
            width: 100%;
        }}
        input[type="range"] {{
            -webkit-appearance: none;
            width: 100%;
            height: 6px;
            border-radius: 4px;
            background: linear-gradient(to right, #00F2FE 0%, #00F2FE 83.33%, #F59E0B 83.33%, #F59E0B 100%);
            outline: none;
            cursor: pointer;
            margin: 0;
        }}
        input[type="range"]::-webkit-slider-thumb {{
            -webkit-appearance: none;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: #FFFFFF;
            border: 3px solid #00F2FE;
            box-shadow: 0 0 12px rgba(0, 242, 254, 0.6);
            cursor: grab;
            transition: transform 0.1s, border-color 0.2s;
        }}
        input[type="range"]::-webkit-slider-thumb:active {{
            cursor: grabbing;
            transform: scale(1.2);
            border-color: #F59E0B;
            box-shadow: 0 0 16px rgba(245, 158, 11, 0.8);
        }}
        
        /* Timeline Ticks */
        .timeline-ticks {{
            display: flex;
            justify-content: space-between;
            position: relative;
            padding: 0 2px;
            font-size: 0.72rem;
            font-weight: 600;
            color: #64748B;
            font-family: 'JetBrains Mono', monospace;
        }}
        .tick-item {{
            cursor: pointer;
            text-align: center;
            transition: color 0.2s;
        }}
        .tick-item:hover {{
            color: #00F2FE;
        }}
        .tick-predicted {{
            color: #F59E0B;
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
        <!-- Interactive Map Canvas -->
        <div id="map"></div>

        <!-- Floating Heads-Up Display (Live Telemetry HUD) -->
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
                    <div class="metric-lbl">Built-up Footprint</div>
                    <div id="disp-area" class="metric-val">1,066.69 km²</div>
                    <div id="disp-delta-km2" class="metric-delta">+310.45 km² (10-Yr)</div>
                </div>
                <div class="metric-box">
                    <div class="metric-lbl">District Share</div>
                    <div id="disp-pct" class="metric-val">48.39%</div>
                    <div id="disp-pct-pts" class="metric-delta">+14.08% Points</div>
                </div>
            </div>

            <div class="legend-box">
                <div class="legend-row">
                    <span class="legend-dot" style="background: #FF3B69; box-shadow: 0 0 8px rgba(255, 59, 105, 0.4);"></span>
                    <span><b>Observed Built-up</b> (2015–2025)</span>
                </div>
                <div class="legend-row">
                    <span class="legend-dot" style="background: #F59E0B; box-shadow: 0 0 8px rgba(245, 158, 11, 0.4);"></span>
                    <span><b>Predicted Sprawl</b> (2027 ConvLSTM)</span>
                </div>
            </div>
        </div>

        <!-- Floating Controls & Corridors (Top-Right) -->
        <div id="controls-hud" class="hud-card">
            <div class="ctrl-title">Map Canvas</div>
            
            <div class="ctrl-row">
                <span>Base Map:</span>
                <select id="sel-basemap" class="ctrl-select" onchange="changeBaseMap(this.value)">
                    <option value="dark" selected>Carto Dark</option>
                    <option value="satellite">Satellite (Esri)</option>
                    <option value="gray">Minimal Gray</option>
                </select>
            </div>
            
            <div class="ctrl-row">
                <span>AI Scenario:</span>
                <select id="sel-threshold" class="ctrl-select" onchange="setThreshold(parseFloat(this.value))">
                    <option value="0.35" selected>θ = 0.35 (Calibrated)</option>
                    <option value="0.50">θ = 0.50 (Conservative)</option>
                </select>
            </div>

            <div class="ctrl-row">
                <span>Opacity:</span>
                <input type="range" id="layer-opacity" min="0.3" max="1.0" step="0.05" value="0.82" style="width: 90px; height: 4px;" oninput="updateMasterOpacity(parseFloat(this.value))">
            </div>

            <div class="ctrl-title" style="margin-top: 10px;">Corridor Focus</div>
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
                    <button id="btn-play" class="play-btn" onclick="togglePlay()" title="Play / Pause Timelapse">▶</button>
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
                <span class="tick-item" onclick="jumpTo(2025.0)" style="font-weight: 800; color: #00F2FE;">2025 (Observed)</span>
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
            {{ 
                year: 2027.0, 
                area_035: 1097.41, pct_035: 49.79, 
                area_050: 1005.09, pct_050: 45.60, 
                status: "predicted", 
                key_035: "forecast_2027_035", 
                key_050: "forecast_2027_050" 
            }}
        ];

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
            dark: L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png', {{ maxZoom: 19, subdomains: 'abcd' }}),
            satellite: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ maxZoom: 18 }}),
            gray: L.tileLayer('https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png', {{ maxZoom: 19, subdomains: 'abcd' }})
        }};
        baseLayers.dark.addTo(map);

        function changeBaseMap(type) {{
            Object.values(baseLayers).forEach(l => map.removeLayer(l));
            if (baseLayers[type]) baseLayers[type].addTo(map);
        }}

        // Add Boundary GeoJSON
        if (GEOJSON_DATA && GEOJSON_DATA.features) {{
            L.geoJSON(GEOJSON_DATA, {{
                style: {{
                    color: '#38BDF8',
                    weight: 1.8,
                    dashArray: '4, 4',
                    fillColor: 'transparent',
                    opacity: 0.7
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

            const dispYear = document.getElementById('disp-year');
            dispYear.innerText = isExact ? yr.toFixed(0) : yr.toFixed(1);
            if (isFuture) {{
                dispYear.className = "current-year predicted";
            }} else {{
                dispYear.className = "current-year";
            }}

            document.getElementById('disp-fraction').innerText = isExact ? (isFuture ? "AI PREDICTION" : "SATELLITE GROUND TRUTH") : "INTERPOLATED STEP";
            document.getElementById('disp-area').innerText = currArea.toFixed(2) + " km²";
            document.getElementById('disp-pct').innerText = currPct.toFixed(2) + "%";
            document.getElementById('disp-delta-km2').innerText = "+" + delta2015.toFixed(2) + " km² (vs 2015)";
            document.getElementById('disp-pct-pts').innerText = "+" + pctPts2015.toFixed(2) + "% Points";

            const badge = document.getElementById('disp-badge');

            if (isFuture) {{
                badge.className = "status-badge status-predicted";
                badge.innerHTML = "⚡ CONVLSTM AI FORECAST (2027)";
            }} else {{
                badge.className = "status-badge status-observed";
                badge.innerHTML = "🛰️ OBSERVED SATELLITE DATA";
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
