"""
Timeline Map Engine for URBAN SCOPE: Bengaluru Urban Growth Platform
Generates a 60fps Leaflet-powered time machine interface with:
1. Zero API key requirement (Esri Dark Gray & World Imagery).
2. Boundary-clipped spatial mask: ONLY Bengaluru is visible, outside territory is completely masked.
3. YouTube-style video scrubber timeline with hover time tooltips, click-to-seek, and play/pause.
4. Collapsible floating HUD boxes with '-' / '+' minimize buttons.
5. Fullscreen toggle button with HTML5 Fullscreen API support.
"""

import base64
import io
import json
from pathlib import Path
import numpy as np
from PIL import Image
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent


def _mask_to_b64_png(mask: np.ndarray, rgb: tuple[int, int, int]) -> str:
    """Encode a boolean 2D mask into a crisp RGBA PNG base64 string."""
    h, w = mask.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[mask, 0] = rgb[0]
    rgba[mask, 1] = rgb[1]
    rgba[mask, 2] = rgb[2]
    rgba[mask, 3] = 230
    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


@st.cache_data
def get_encoded_overlays(v=5):
    """
    Build disjoint, non-overlapping urban growth overlay PNGs:
    - core_2015: 2015 baseline urban core (steady Coral-Red #E11D48)
    - delta_2017..delta_2025: Only newly urbanized pixels per epoch (Electric Cyan #00F2FE)
    - delta_2027_035 / delta_2027_050: Only newly predicted 2027 expansion beyond 2025 (Solar Amber #F59E0B)
    Disjoint layers eliminate double-blending and keep existing city colors constant.
    """
    overlay_dir = ROOT_DIR / "outputs/phase5/web_overlays"

    def load_mask(name: str) -> np.ndarray | None:
        p = overlay_dir / f"{name}.png"
        if not p.exists():
            return None
        arr = np.array(Image.open(p).convert("RGBA"))
        return arr[:, :, 3] > 0

    m2015 = load_mask("urban_2015")
    if m2015 is None:
        return {}

    CORAL_CORE = (225, 29, 72)   # #E11D48 - 2015 Baseline Urban Core
    CYAN_NEW = (0, 242, 254)     # #00F2FE - Observed New Growth (2015-2025)
    AMBER_AI = (245, 158, 11)    # #F59E0B - AI Predicted New Expansion (2027)

    overlays = {"core_2015": _mask_to_b64_png(m2015, CORAL_CORE)}
    cumulative = m2015.copy()

    for yr in (2017, 2019, 2021, 2023, 2025):
        m_yr = load_mask(f"urban_{yr}")
        if m_yr is not None:
            delta = m_yr & (~cumulative)
            overlays[f"delta_{yr}"] = _mask_to_b64_png(delta, CYAN_NEW)
            cumulative |= m_yr
        else:
            overlays[f"delta_{yr}"] = ""

    for tag in ("035", "050"):
        m_fc = load_mask(f"forecast_2027_{tag}")
        if m_fc is not None:
            delta_fc = m_fc & (~cumulative)
            overlays[f"delta_2027_{tag}"] = _mask_to_b64_png(delta_fc, AMBER_AI)
        else:
            overlays[f"delta_2027_{tag}"] = ""

    return overlays


@st.cache_data
def get_boundary_and_mask_geojson():
    """
    Load Bengaluru boundary and generate an inverted world-clipping mask.
    The outer world ring covers the globe, while the inner hole is the exact
    Bengaluru polygon. This completely masks everything outside Bengaluru.
    """
    p = ROOT_DIR / "data/raw/bengaluru_boundary.geojson"
    if p.exists():
        with open(p, "r", encoding="utf-8") as f:
            boundary_data = json.load(f)
        
        # Extract coordinates of the primary polygon ring
        geom = boundary_data['features'][0]['geometry']
        beng_ring = geom['coordinates'][0]

        # Inverted World polygon (covers entire globe with a hole for Bengaluru)
        world_ring = [
            [-180.0, -90.0],
            [180.0, -90.0],
            [180.0, 90.0],
            [-180.0, 90.0],
            [-180.0, -90.0]
        ]

        mask_geojson = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"name": "Bengaluru_Exterior_Mask"},
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [world_ring, beng_ring]
                    }
                }
            ]
        }

        return json.dumps(boundary_data), json.dumps(mask_geojson)
    
    return "{}", "{}"


def generate_timeline_map_html(initial_year=2025.0, initial_threshold=0.35):
    """
    Generate the responsive Leaflet Time-Machine HTML component.
    """
    overlays = get_encoded_overlays()
    geojson_boundary_str, geojson_mask_str = get_boundary_and_mask_geojson()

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
            user-select: none;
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
            background: #080B11;
        }}

        /* Fullscreen styles */
        #map-container:fullscreen {{
            width: 100vw !important;
            height: 100vh !important;
        }}
        #map-container:-webkit-full-screen {{
            width: 100vw !important;
            height: 100vh !important;
        }}

        /* Custom Leaflet Controls */
        .leaflet-control-zoom {{
            border: 1px solid rgba(255, 255, 255, 0.12) !important;
            box-shadow: 0 4px 16px rgba(0,0,0,0.5) !important;
            border-radius: 8px !important;
            overflow: hidden;
        }}
        .leaflet-control-zoom a {{
            background-color: rgba(15, 21, 35, 0.9) !important;
            color: #00F2FE !important;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
            backdrop-filter: blur(10px);
        }}
        .leaflet-control-zoom a:hover {{
            background-color: rgba(30, 42, 65, 0.95) !important;
            color: #FFFFFF !important;
        }}
        
        /* Floating Glass HUD Panels */
        .hud-card {{
            position: absolute;
            background: rgba(11, 15, 25, 0.9);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 12px;
            box-shadow: 0 12px 36px rgba(0, 0, 0, 0.55);
            z-index: 1000;
            pointer-events: auto;
            color: #F8FAFC;
            transition: all 0.25s ease;
        }}
        
        /* Header bar with title and '-' minimize button */
        .hud-header-bar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding-bottom: 8px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            margin-bottom: 10px;
        }}
        .hud-title-text {{
            font-size: 0.72rem;
            font-weight: 700;
            color: #94A3B8;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            display: flex;
            align-items: center;
            gap: 6px;
        }}
        .hud-collapse-btn {{
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(255, 255, 255, 0.12);
            color: #CBD5E1;
            width: 22px;
            height: 22px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 13px;
            font-weight: 700;
            cursor: pointer;
            line-height: 1;
            transition: all 0.2s ease;
        }}
        .hud-collapse-btn:hover {{
            background: rgba(0, 242, 254, 0.15);
            border-color: #00F2FE;
            color: #00F2FE;
            transform: scale(1.08);
        }}

        /* Collapsed state */
        .hud-card.collapsed {{
            padding: 8px 12px !important;
            width: auto !important;
        }}
        .hud-card.collapsed .hud-header-bar {{
            border-bottom: none;
            margin-bottom: 0;
            padding-bottom: 0;
        }}
        .hud-card.collapsed .hud-collapsible-body {{
            display: none !important;
        }}

        /* Left Telemetry HUD */
        #stats-hud {{
            top: 14px;
            left: 14px;
            padding: 14px 18px;
            width: 310px;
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
            margin-bottom: 10px;
        }}
        .metric-box {{
            background: rgba(255, 255, 255, 0.03);
            padding: 8px 10px;
            border-radius: 8px;
            border: 1px solid rgba(255, 255, 255, 0.06);
        }}
        .metric-lbl {{
            font-size: 0.68rem;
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
            font-size: 0.7rem;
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
        }}
        .legend-row {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.74rem;
            color: #CBD5E1;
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

        /* ======================================================== */
        /* YOUTUBE-STYLE BOTTOM VIDEO SCRUBBER TIMELINE TRAY        */
        /* ======================================================== */
        #yt-player-tray {{
            position: absolute;
            bottom: 14px;
            left: 50%;
            transform: translateX(-50%);
            width: calc(100% - 36px);
            max-width: 980px;
            background: rgba(11, 15, 25, 0.94);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 12px;
            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.65);
            padding: 8px 18px 8px 18px;
            z-index: 1000;
        }}

        /* YouTube Progress Bar Track */
        .yt-progress-container {{
            position: relative;
            width: 100%;
            height: 18px;
            cursor: pointer;
            display: flex;
            align-items: center;
        }}
        
        .yt-progress-rail {{
            position: relative;
            width: 100%;
            height: 5px;
            background: rgba(255, 255, 255, 0.18);
            border-radius: 3px;
            transition: height 0.15s ease;
        }}
        .yt-progress-container:hover .yt-progress-rail {{
            height: 8px;
        }}

        .yt-progress-played {{
            position: absolute;
            left: 0;
            top: 0;
            height: 100%;
            width: 83.33%;
            background: linear-gradient(90deg, #FF3B69 0%, #FF3B69 83.33%, #F59E0B 100%);
            border-radius: 3px;
            box-shadow: 0 0 10px rgba(255, 59, 105, 0.5);
            pointer-events: none;
        }}

        /* Scrubber Head (Playhead dot) */
        .yt-scrubber-dot {{
            position: absolute;
            top: 50%;
            left: 83.33%;
            transform: translate(-50%, -50%);
            width: 13px;
            height: 13px;
            background: #FFFFFF;
            border-radius: 50%;
            border: 2px solid #FF3B69;
            box-shadow: 0 0 10px rgba(255, 59, 105, 0.8);
            pointer-events: none;
            transition: transform 0.1s ease, width 0.15s, height 0.15s;
        }}
        .yt-progress-container:hover .yt-scrubber-dot {{
            width: 16px;
            height: 16px;
            transform: translate(-50%, -50%) scale(1.15);
        }}

        /* Chapter Notches */
        .yt-notches {{
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
        }}
        .yt-notch {{
            position: absolute;
            top: 0;
            width: 2px;
            height: 100%;
            background: rgba(8, 11, 17, 0.85);
            z-index: 2;
        }}

        /* Hover Tooltip (Time Preview) */
        .yt-hover-tooltip {{
            position: absolute;
            bottom: 22px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(0, 0, 0, 0.9);
            color: #FFFFFF;
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.72rem;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            pointer-events: none;
            white-space: nowrap;
            opacity: 0;
            transition: opacity 0.1s ease;
            box-shadow: 0 2px 8px rgba(0,0,0,0.5);
            border: 1px solid rgba(255,255,255,0.15);
            z-index: 10;
        }}
        .yt-hover-tooltip.visible {{
            opacity: 1;
        }}

        /* YouTube Control Bar (Buttons & Time) */
        .yt-controls-bar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-top: 4px;
        }}
        .yt-left-group {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .yt-btn {{
            background: transparent;
            border: none;
            color: #CBD5E1;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.95rem;
            padding: 4px 6px;
            border-radius: 4px;
            transition: color 0.15s, transform 0.15s;
        }}
        .yt-btn:hover {{
            color: #00F2FE;
            transform: scale(1.1);
        }}
        .yt-play-btn {{
            font-size: 1.15rem;
            color: #FFFFFF;
        }}
        .yt-play-btn:hover {{
            color: #00F2FE;
        }}

        .yt-time-display {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 0.76rem;
            color: #94A3B8;
            font-family: 'JetBrains Mono', monospace;
            margin-left: 4px;
        }}
        .yt-time-current {{
            color: #FFFFFF;
            font-weight: 700;
        }}
        .yt-time-tag {{
            font-size: 0.65rem;
            padding: 2px 6px;
            border-radius: 4px;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
        }}
        .tag-observed {{
            background: rgba(0, 242, 254, 0.12);
            color: #00F2FE;
        }}
        .tag-forecast {{
            background: rgba(245, 158, 11, 0.15);
            color: #F59E0B;
        }}

        /* Chapter ticks below bar */
        .yt-ticks-row {{
            display: flex;
            justify-content: space-between;
            padding: 0 2px;
            font-size: 0.68rem;
            font-weight: 600;
            color: #64748B;
            font-family: 'JetBrains Mono', monospace;
            margin-top: 2px;
        }}
        .yt-tick-click {{
            cursor: pointer;
            transition: color 0.15s;
        }}
        .yt-tick-click:hover {{
            color: #00F2FE;
        }}
        .yt-tick-forecast {{
            color: #F59E0B;
        }}

        .yt-right-group {{
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .yt-speed-btn {{
            font-size: 0.74rem;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            padding: 2px 6px;
            background: rgba(255,255,255,0.06);
            border-radius: 4px;
        }}
        .yt-fs-btn {{
            font-size: 1.05rem;
        }}
    </style>
</head>
<body>
    <div id="map-container">
        <!-- Interactive Map Canvas -->
        <div id="map"></div>

        <!-- Floating Left Box: Telemetry HUD (Collapsible with '-' button) -->
        <div id="stats-hud" class="hud-card">
            <div class="hud-header-bar">
                <div class="hud-title-text" id="stats-full-title">
                    <span>🛰️</span> URBAN TELEMETRY
                </div>
                <div class="hud-title-text" id="stats-min-title" style="display: none;">
                    <span id="min-year-text" style="color: #00F2FE; font-family: 'JetBrains Mono';">2025.0</span> · <span id="min-area-text">1,066.7 km²</span>
                </div>
                <button class="hud-collapse-btn" id="btn-stats-collapse" onclick="toggleStatsHud()" title="Minimize / Expand Box">−</button>
            </div>
            
            <div id="stats-hud-body" class="hud-collapsible-body">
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
                        <span class="legend-dot" style="background: #E11D48; box-shadow: 0 0 8px rgba(225, 29, 72, 0.4);"></span>
                        <span><b>2015 Urban Core</b> (Baseline Concrete)</span>
                    </div>
                    <div class="legend-row">
                        <span class="legend-dot" style="background: #00F2FE; box-shadow: 0 0 8px rgba(0, 242, 254, 0.4);"></span>
                        <span><b>New Growth</b> (2015–2025 Observed)</span>
                    </div>
                    <div class="legend-row">
                        <span class="legend-dot" style="background: #F59E0B; box-shadow: 0 0 8px rgba(245, 158, 11, 0.4);"></span>
                        <span><b>AI Predicted Growth</b> (2027 New Sprawl)</span>
                    </div>
                </div>
            </div>
        </div>

        <!-- Floating Right Box: Map Controls & Corridors (Collapsible with '-' button) -->
        <div id="controls-hud" class="hud-card">
            <div class="hud-header-bar">
                <div class="hud-title-text" id="ctrl-full-title">
                    <span>⚙️</span> MAP CONTROLS
                </div>
                <div class="hud-title-text" id="ctrl-min-title" style="display: none;">
                    <span>⚙️</span> CONTROLS
                </div>
                <button class="hud-collapse-btn" id="btn-ctrl-collapse" onclick="toggleControlsHud()" title="Minimize / Expand Box">−</button>
            </div>
            
            <div id="controls-hud-body" class="hud-collapsible-body">
                <div class="ctrl-row">
                    <span>Base Map:</span>
                    <select id="sel-basemap" class="ctrl-select" onchange="changeBaseMap(this.value)">
                        <option value="dark" selected>Esri Dark Gray</option>
                        <option value="satellite">Esri Satellite</option>
                        <option value="gray">Minimal Light Gray</option>
                        <option value="osm">OpenStreetMap</option>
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

                <div class="hud-title-text" style="margin-top: 8px; margin-bottom: 4px;">Corridor Focus</div>
                <div class="corridor-btn-row">
                    <div class="corridor-btn" onclick="zoomCorridor('all')">Citywide</div>
                    <div class="corridor-btn" onclick="zoomCorridor('whitefield')">Whitefield (E)</div>
                    <div class="corridor-btn" onclick="zoomCorridor('ecity')">E-City (S)</div>
                    <div class="corridor-btn" onclick="zoomCorridor('airport')">Airport (N)</div>
                </div>
            </div>
        </div>

        <!-- YouTube-Style Video Player Timeline Scrubber Tray -->
        <div id="yt-player-tray">
            <!-- Progress Bar with Scrubbing & Tooltip -->
            <div class="yt-progress-container" id="yt-progress-container">
                <div id="yt-tooltip" class="yt-hover-tooltip">2025.0</div>
                <div class="yt-progress-rail">
                    <div id="yt-played-bar" class="yt-progress-played"></div>
                    <div id="yt-scrubber-dot" class="yt-scrubber-dot"></div>
                    <div class="yt-notches">
                        <span class="yt-notch" style="left: 0%;"></span>
                        <span class="yt-notch" style="left: 16.66%;"></span>
                        <span class="yt-notch" style="left: 33.33%;"></span>
                        <span class="yt-notch" style="left: 50.0%;"></span>
                        <span class="yt-notch" style="left: 66.66%;"></span>
                        <span class="yt-notch" style="left: 83.33%;"></span>
                        <span class="yt-notch" style="left: 100%;"></span>
                    </div>
                </div>
            </div>

            <!-- Chapter Ticks Row -->
            <div class="yt-ticks-row">
                <span class="yt-tick-click" onclick="jumpTo(2015.0)">2015</span>
                <span class="yt-tick-click" onclick="jumpTo(2017.0)">2017</span>
                <span class="yt-tick-click" onclick="jumpTo(2019.0)">2019</span>
                <span class="yt-tick-click" onclick="jumpTo(2021.0)">2021</span>
                <span class="yt-tick-click" onclick="jumpTo(2023.0)">2023</span>
                <span class="yt-tick-click" onclick="jumpTo(2025.0)" style="font-weight: 800; color: #00F2FE;">2025 (Observed)</span>
                <span class="yt-tick-click yt-tick-forecast" onclick="jumpTo(2027.0)">2027 [AI Forecast]</span>
            </div>

            <!-- YouTube Controls Row -->
            <div class="yt-controls-bar">
                <div class="yt-left-group">
                    <button id="btn-play" class="yt-btn yt-play-btn" onclick="togglePlay()" title="Play / Pause (Space)">▶</button>
                    <button class="yt-btn" onclick="stepEpoch(-1)" title="Previous Milestone">⏮</button>
                    <button class="yt-btn" onclick="stepEpoch(1)" title="Next Milestone">⏭</button>
                    
                    <div class="yt-time-display">
                        <span id="yt-time-cur" class="yt-time-current">2025.0</span>
                        <span>/</span>
                        <span>2027.0</span>
                        <span id="yt-badge" class="yt-time-tag tag-observed">OBSERVED</span>
                    </div>
                </div>

                <div class="yt-right-group">
                    <button class="yt-btn yt-speed-btn" onclick="toggleSpeed()" id="btn-speed" title="Playback Speed">1.0x</button>
                    <button class="yt-btn yt-fs-btn" onclick="toggleFullscreen()" title="Fullscreen Mode (F)">⛶</button>
                </div>
            </div>
        </div>
    </div>

    <!-- Application Script -->
    <script>
        // Checkpoint Milestones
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
        const GEOJSON_BOUNDARY = {geojson_boundary_str};
        const GEOJSON_MASK = {geojson_mask_str};
        
        // Exact Bengaluru bounding box (EPSG:4326)
        const BOUNDS = [[12.654884, 77.322716], [13.235021, 77.840358]];
        // Slightly buffered hard panning clamp so map is strictly locked to Bengaluru
        const MAX_BOUNDS = [[12.56, 77.20], [13.34, 77.96]];

        // State Variables
        let currentYear = {initial_year};
        let activeThreshold = {initial_threshold};
        let masterOpacity = 0.82;
        let isPlaying = false;
        let playInterval = null;
        let playSpeed = 1.0;
        let isDraggingProgress = false;

        // Initialize Map locked to Bengaluru
        const map = L.map('map', {{
            center: [12.9716, 77.5946],
            zoom: 11,
            minZoom: 10,
            maxZoom: 15,
            maxBounds: MAX_BOUNDS,
            maxBoundsViscosity: 1.0,
            zoomControl: false,
            attributionControl: false
        }});
        L.control.zoom({{ position: 'topleft' }}).addTo(map);

        // 100% Free, NO API Key Tile Providers (Zero Watermarks)
        const baseLayers = {{
            dark: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ maxZoom: 16 }}),
            satellite: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ maxZoom: 17 }}),
            gray: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ maxZoom: 16 }}),
            osm: L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{ maxZoom: 18 }})
        }};
        baseLayers.dark.addTo(map);

        function changeBaseMap(type) {{
            Object.values(baseLayers).forEach(l => map.removeLayer(l));
            if (baseLayers[type]) baseLayers[type].addTo(map);
        }}

        // Add Image Overlays (Disjoint Urban Core + Incremental Growth Delta layers)
        const overlayLayers = {{}};
        const layerKeys = ['core_2015', 'delta_2017', 'delta_2019', 'delta_2021', 'delta_2023', 'delta_2025', 'delta_2027_035', 'delta_2027_050'];
        
        layerKeys.forEach(k => {{
            if (OVERLAYS_B64[k]) {{
                overlayLayers[k] = L.imageOverlay('data:image/png;base64,' + OVERLAYS_B64[k], BOUNDS, {{
                    opacity: 0,
                    interactive: false
                }}).addTo(map);
            }}
        }});

        // SPATIAL CLIPPING MASK: Inverted Polygon covering the world with a hole for Bengaluru
        // Ensures ONLY Bengaluru is visible; everything outside is masked with solid #080B11
        if (GEOJSON_MASK && GEOJSON_MASK.features) {{
            L.geoJSON(GEOJSON_MASK, {{
                style: {{
                    fillColor: '#080B11',
                    fillOpacity: 1.0,
                    color: '#080B11',
                    weight: 0,
                    interactive: false
                }}
            }}).addTo(map);
        }}

        // Bengaluru Boundary Border Line
        if (GEOJSON_BOUNDARY && GEOJSON_BOUNDARY.features) {{
            L.geoJSON(GEOJSON_BOUNDARY, {{
                style: {{
                    color: '#00F2FE',
                    weight: 2,
                    dashArray: '5, 5',
                    fillColor: 'transparent',
                    opacity: 0.9,
                    interactive: false
                }}
            }}).addTo(map);
        }}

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

        // Collapse / Minimize Functions for HUD Boxes
        let statsCollapsed = false;
        function toggleStatsHud() {{
            statsCollapsed = !statsCollapsed;
            const hud = document.getElementById('stats-hud');
            const btn = document.getElementById('btn-stats-collapse');
            const fullTitle = document.getElementById('stats-full-title');
            const minTitle = document.getElementById('stats-min-title');
            
            if (statsCollapsed) {{
                hud.classList.add('collapsed');
                btn.innerText = "+";
                fullTitle.style.display = "none";
                minTitle.style.display = "flex";
            }} else {{
                hud.classList.remove('collapsed');
                btn.innerText = "−";
                fullTitle.style.display = "flex";
                minTitle.style.display = "none";
            }}
        }}

        let ctrlCollapsed = false;
        function toggleControlsHud() {{
            ctrlCollapsed = !ctrlCollapsed;
            const hud = document.getElementById('controls-hud');
            const btn = document.getElementById('btn-ctrl-collapse');
            const fullTitle = document.getElementById('ctrl-full-title');
            const minTitle = document.getElementById('ctrl-min-title');
            
            if (ctrlCollapsed) {{
                hud.classList.add('collapsed');
                btn.innerText = "+";
                fullTitle.style.display = "none";
                minTitle.style.display = "flex";
            }} else {{
                hud.classList.remove('collapsed');
                btn.innerText = "−";
                fullTitle.style.display = "flex";
                minTitle.style.display = "none";
            }}
        }}

        // Fullscreen Toggle Function
        function toggleFullscreen() {{
            const container = document.getElementById('map-container');
            if (!document.fullscreenElement && !document.webkitFullscreenElement) {{
                if (container.requestFullscreen) {{
                    container.requestFullscreen();
                }} else if (container.webkitRequestFullscreen) {{
                    container.webkitRequestFullscreen();
                }}
            }} else {{
                if (document.exitFullscreen) {{
                    document.exitFullscreen();
                }} else if (document.webkitExitFullscreen) {{
                    document.webkitExitFullscreen();
                }}
            }}
        }}

        document.addEventListener('fullscreenchange', () => {{
            setTimeout(() => {{ map.invalidateSize(); }}, 200);
        }});
        document.addEventListener('webkitfullscreenchange', () => {{
            setTimeout(() => {{ map.invalidateSize(); }}, 200);
        }});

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

        // Year Change / Jump
        function jumpTo(yr) {{
            currentYear = Math.max(2015.0, Math.min(2027.0, yr));
            updateMapForYear(currentYear);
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

            // 2015 Baseline Urban Core is always steady (never flickers or changes color)
            if (overlayLayers['core_2015']) {{
                overlayLayers['core_2015'].setOpacity(masterOpacity);
            }}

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

            // Active 2027 forecast delta key
            const forecastDeltaKey = activeThreshold === 0.35 ? 'delta_2027_035' : 'delta_2027_050';

            // Show all completed historical growth deltas up to prevYear at full opacity
            const histDeltas = [
                {{ yr: 2017, key: 'delta_2017' }},
                {{ yr: 2019, key: 'delta_2019' }},
                {{ yr: 2021, key: 'delta_2021' }},
                {{ yr: 2023, key: 'delta_2023' }},
                {{ yr: 2025, key: 'delta_2025' }}
            ];

            histDeltas.forEach(item => {{
                const layer = overlayLayers[item.key];
                if (!layer) return;
                if (yr >= item.yr) {{
                    layer.setOpacity(masterOpacity);
                }} else if (nextYear === item.yr && fraction > 0) {{
                    layer.setOpacity(masterOpacity * fraction);
                }}
            }});

            // Fade in ONLY newly predicted 2027 expansion pixels in Solar Amber when yr > 2025
            if (yr > 2025.0 && overlayLayers[forecastDeltaKey]) {{
                const fcFrac = Math.min(1.0, (yr - 2025.0) / 2.0);
                overlayLayers[forecastDeltaKey].setOpacity(masterOpacity * fcFrac);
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
            const formattedYear = isExact ? yr.toFixed(0) : yr.toFixed(1);
            dispYear.innerText = formattedYear;
            document.getElementById('min-year-text').innerText = formattedYear;
            document.getElementById('min-area-text').innerText = currArea.toFixed(1) + " km²";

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
            const ytBadge = document.getElementById('yt-badge');

            if (isFuture) {{
                badge.className = "status-badge status-predicted";
                badge.innerHTML = "⚡ CONVLSTM AI FORECAST (2027)";
                ytBadge.className = "yt-time-tag tag-forecast";
                ytBadge.innerText = "AI FORECAST";
            }} else {{
                badge.className = "status-badge status-observed";
                badge.innerHTML = "🛰️ OBSERVED SATELLITE DATA";
                ytBadge.className = "yt-time-tag tag-observed";
                ytBadge.innerText = "OBSERVED";
            }}

            // 4. Update YouTube Progress Bar
            const pctProgress = ((yr - 2015.0) / (2027.0 - 2015.0)) * 100.0;
            document.getElementById('yt-played-bar').style.width = pctProgress + "%";
            document.getElementById('yt-scrubber-dot').style.left = pctProgress + "%";
            document.getElementById('yt-time-cur').innerText = formattedYear;
        }}

        // YouTube Scrubber Mouse & Drag Interactions
        const progressContainer = document.getElementById('yt-progress-container');
        const tooltip = document.getElementById('yt-tooltip');

        function getYearFromMouseEvent(e) {{
            const rect = progressContainer.getBoundingClientRect();
            const posX = Math.max(0, Math.min(e.clientX - rect.left, rect.width));
            const frac = posX / rect.width;
            return 2015.0 + frac * (2027.0 - 2015.0);
        }}

        progressContainer.addEventListener('mousemove', (e) => {{
            const rect = progressContainer.getBoundingClientRect();
            const posX = Math.max(0, Math.min(e.clientX - rect.left, rect.width));
            const yr = getYearFromMouseEvent(e);
            
            tooltip.style.left = posX + "px";
            tooltip.innerText = yr.toFixed(1) + (yr > 2025.0 ? " [AI]" : "");
            tooltip.classList.add('visible');

            if (isDraggingProgress) {{
                jumpTo(yr);
            }}
        }});

        progressContainer.addEventListener('mouseleave', () => {{
            tooltip.classList.remove('visible');
        }});

        progressContainer.addEventListener('mousedown', (e) => {{
            isDraggingProgress = true;
            jumpTo(getYearFromMouseEvent(e));
        }});

        window.addEventListener('mousemove', (e) => {{
            if (isDraggingProgress) {{
                jumpTo(getYearFromMouseEvent(e));
            }}
        }});

        window.addEventListener('mouseup', () => {{
            isDraggingProgress = false;
        }});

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
            if (playSpeed === 1.0) playSpeed = 1.5;
            else if (playSpeed === 1.5) playSpeed = 2.0;
            else if (playSpeed === 2.0) playSpeed = 0.5;
            else playSpeed = 1.0;
            document.getElementById('btn-speed').innerText = playSpeed.toFixed(1) + "x";
            if (isPlaying) startPlayback();
        }}

        // Keyboard Shortcuts (Space: Play/Pause, Left/Right: Scrub, F: Fullscreen)
        window.addEventListener('keydown', (e) => {{
            if (e.code === 'Space') {{
                e.preventDefault();
                togglePlay();
            }} else if (e.code === 'ArrowRight') {{
                jumpTo(currentYear + 0.2);
            }} else if (e.code === 'ArrowLeft') {{
                jumpTo(currentYear - 0.2);
            }} else if (e.key === 'f' || e.key === 'F') {{
                toggleFullscreen();
            }}
        }});

        // Initial trigger
        updateMapForYear({initial_year});
    </script>
</body>
</html>
"""
    return html
