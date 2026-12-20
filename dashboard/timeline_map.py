"""
Timeline Map Engine for URBAN SCOPE: Bengaluru Urban Growth Platform
Features:
1. Zero API key requirement (Esri Dark Gray, Satellite, Light Gray, OSM).
2. Strict Bengaluru-only spatial mask & panning bounds.
3. Dual Layer Styles: Smooth "Hotspot Glow" (default, story-first) & "30m Pixels" (raw satellite detail).
4. Dual View Modes:
   - "Timeline Mode": YouTube-style video scrubber (2015 -> 2025 -> 2027 AI).
   - "Before / After Swipe": Split-screen vertical swipe comparing 2015 vs 2025/2027.
5. 4-Step Guided Story Tour + Clean Bengaluru Landmark Labels.
6. Collapsible floating HUD boxes ('-' / '+') & Fullscreen mode.
"""

import base64
import io
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent


def _mask_to_b64_png(mask: np.ndarray, rgb: tuple[int, int, int], alpha_val: int = 230) -> str:
    """Encode a boolean 2D mask into a crisp RGBA PNG base64 string."""
    h, w = mask.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[mask, 0] = rgb[0]
    rgba[mask, 1] = rgb[1]
    rgba[mask, 2] = rgb[2]
    rgba[mask, 3] = alpha_val
    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _mask_to_glow_b64_png(
    mask: np.ndarray,
    rgb: tuple[int, int, int],
    radius: int = 5,
    cutoff: float = 0.08,
    gain: float = 2.2,
    max_alpha: int = 225,
) -> str:
    """Convert a binary 30m mask into a smooth Gaussian hotspot density glow PNG."""
    img_gray = Image.fromarray((mask.astype(np.uint8) * 255), mode="L")
    blurred = np.array(img_gray.filter(ImageFilter.GaussianBlur(radius=radius)), dtype=np.float32) / 255.0
    norm = np.clip((blurred - cutoff) * gain, 0.0, 1.0)
    h, w = mask.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = rgb[0]
    rgba[:, :, 1] = rgb[1]
    rgba[:, :, 2] = rgb[2]
    rgba[:, :, 3] = (norm * max_alpha).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


@st.cache_data
def get_encoded_overlays(v=8):
    """
    Build 'pixel' (disjoint 30m masks), 'glow' (smooth hotspot density),
    and 'landsat' (true-color year-by-year satellite imagery) PNGs in memory.
    """
    overlay_dir = ROOT_DIR / "outputs/phase5/web_overlays"

    def load_mask(name: str) -> np.ndarray | None:
        p = overlay_dir / f"{name}.png"
        if not p.exists():
            return None
        arr = np.array(Image.open(p).convert("RGBA"))
        return arr[:, :, 3] > 0

    def load_b64_png(name: str) -> str:
        p = overlay_dir / f"{name}.png"
        if not p.exists():
            return ""
        return base64.b64encode(p.read_bytes()).decode("utf-8")

    m2015 = load_mask("urban_2015")
    if m2015 is None:
        return {"pixel": {}, "glow": {}, "landsat": {}}

    CORAL_CORE = (225, 29, 72)   # #E11D48 - 2015 Urban Core
    CYAN_NEW = (0, 242, 254)     # #00F2FE - Observed New Growth (2015-2025)
    AMBER_AI = (245, 158, 11)    # #F59E0B - AI Predicted New Expansion (2027)

    pixel_ov = {"core_2015": _mask_to_b64_png(m2015, CORAL_CORE)}
    glow_ov = {
        "core_2015": _mask_to_glow_b64_png(m2015, CORAL_CORE, radius=2, cutoff=0.05, gain=1.6, max_alpha=195)
    }
    landsat_ov = {str(yr): load_b64_png(f"sat_{yr}") for yr in (2015, 2017, 2019, 2021, 2023, 2025)}

    cumulative = m2015.copy()
    for yr in (2017, 2019, 2021, 2023, 2025):
        m_yr = load_mask(f"urban_{yr}")
        if m_yr is not None:
            delta = m_yr & (~cumulative)
            pixel_ov[f"delta_{yr}"] = _mask_to_b64_png(delta, CYAN_NEW)
            glow_ov[f"delta_{yr}"] = _mask_to_glow_b64_png(delta, CYAN_NEW, radius=5, cutoff=0.06, gain=2.4, max_alpha=230)
            cumulative |= m_yr
        else:
            pixel_ov[f"delta_{yr}"] = ""
            glow_ov[f"delta_{yr}"] = ""

    for tag in ("035", "050"):
        m_fc = load_mask(f"forecast_2027_{tag}")
        if m_fc is not None:
            delta_fc = m_fc & (~cumulative)
            pixel_ov[f"delta_2027_{tag}"] = _mask_to_b64_png(delta_fc, AMBER_AI)
            glow_ov[f"delta_2027_{tag}"] = _mask_to_glow_b64_png(delta_fc, AMBER_AI, radius=5, cutoff=0.05, gain=2.6, max_alpha=235)
        else:
            pixel_ov[f"delta_2027_{tag}"] = ""
            glow_ov[f"delta_2027_{tag}"] = ""

    return {"pixel": pixel_ov, "glow": glow_ov, "landsat": landsat_ov}


@st.cache_data
def get_boundary_and_mask_geojson():
    """Load Bengaluru boundary and generate an inverted world-clipping mask."""
    p = ROOT_DIR / "data/raw/bengaluru_boundary.geojson"
    if p.exists():
        with open(p, "r", encoding="utf-8") as f:
            boundary_data = json.load(f)

        geom = boundary_data["features"][0]["geometry"]
        beng_ring = geom["coordinates"][0]

        world_ring = [
            [-180.0, -90.0],
            [180.0, -90.0],
            [180.0, 90.0],
            [-180.0, 90.0],
            [-180.0, -90.0],
        ]

        mask_geojson = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"name": "Bengaluru_Exterior_Mask"},
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [world_ring, beng_ring],
                    },
                }
            ],
        }
        return json.dumps(boundary_data), json.dumps(mask_geojson)

    return "{}", "{}"


def generate_timeline_map_html(initial_year=2025.0, initial_threshold=0.35):
    """Generate the interactive Leaflet Time-Machine + Swipe + Guided Story HTML."""
    overlays = get_encoded_overlays()
    geojson_boundary_str, geojson_mask_str = get_boundary_and_mask_geojson()

    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Urban Scope Geospatial Time Machine</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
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
        .leaflet-afterSatPane-pane img,
        .leaflet-beforeSatPane-pane img {{
            image-rendering: -webkit-optimize-contrast;
            image-rendering: crisp-edges;
        }}
        #map-container:fullscreen, #map-container:-webkit-full-screen {{
            width: 100vw !important;
            height: 100vh !important;
        }}

        /* Leaflet Zoom Control */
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
        }}
        .leaflet-control-zoom a:hover {{
            background-color: rgba(30, 42, 65, 0.95) !important;
            color: #FFFFFF !important;
        }}

        /* Clean Landmark Badges */
        .landmark-label {{
            background: rgba(11, 15, 25, 0.85);
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 6px;
            padding: 2px 7px;
            color: #F8FAFC;
            font-size: 11px;
            font-weight: 700;
            white-space: nowrap;
            box-shadow: 0 2px 8px rgba(0,0,0,0.6);
            pointer-events: auto;
            display: inline-flex;
            align-items: center;
            gap: 5px;
        }}
        .landmark-dot {{
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: #00F2FE;
            box-shadow: 0 0 6px #00F2FE;
        }}
        .landmark-sub {{
            font-size: 9px;
            color: #94A3B8;
            font-weight: 600;
        }}

        /* Top-Center Guided Story Bar */
        #story-bar {{
            position: absolute;
            top: 14px;
            left: 50%;
            transform: translateX(-50%);
            z-index: 1000;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 6px;
            pointer-events: none;
        }}
        .story-pills {{
            pointer-events: auto;
            display: flex;
            align-items: center;
            gap: 4px;
            background: rgba(11, 15, 25, 0.9);
            backdrop-filter: blur(16px);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 9999px;
            padding: 4px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
        }}
        .story-pill {{
            background: transparent;
            border: none;
            color: #94A3B8;
            font-size: 0.72rem;
            font-weight: 700;
            padding: 5px 11px;
            border-radius: 9999px;
            cursor: pointer;
            transition: all 0.2s ease;
            white-space: nowrap;
        }}
        .story-pill:hover {{
            color: #FFFFFF;
            background: rgba(255, 255, 255, 0.06);
        }}
        .story-pill.active {{
            background: rgba(0, 242, 254, 0.14);
            color: #00F2FE;
            border: 1px solid rgba(0, 242, 254, 0.35);
        }}
        .story-pill.active-ai {{
            background: rgba(245, 158, 11, 0.16);
            color: #F59E0B;
            border: 1px solid rgba(245, 158, 11, 0.4);
        }}
        .story-caption {{
            pointer-events: auto;
            background: rgba(11, 15, 25, 0.88);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 8px;
            padding: 5px 12px;
            font-size: 0.75rem;
            color: #CBD5E1;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.45);
            max-width: 520px;
            text-align: center;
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
        }}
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
            width: 300px;
        }}
        .year-display-row {{
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            margin-bottom: 6px;
        }}
        .current-year {{
            font-size: 2.1rem;
            font-weight: 800;
            color: #00F2FE;
            letter-spacing: -0.03em;
            line-height: 1;
            font-family: 'JetBrains Mono', monospace;
        }}
        .current-year.predicted {{
            color: #F59E0B;
        }}
        .fraction-tag {{
            font-size: 0.7rem;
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
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 10px;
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
            gap: 8px;
            margin-bottom: 10px;
        }}
        .metric-box {{
            background: rgba(255, 255, 255, 0.03);
            padding: 8px 10px;
            border-radius: 8px;
            border: 1px solid rgba(255, 255, 255, 0.06);
        }}
        .metric-lbl {{
            font-size: 0.66rem;
            color: #94A3B8;
            font-weight: 600;
            text-transform: uppercase;
        }}
        .metric-val {{
            font-size: 1.1rem;
            color: #FFFFFF;
            font-weight: 750;
            margin-top: 2px;
            font-family: 'JetBrains Mono', monospace;
        }}
        .metric-delta {{
            font-size: 0.68rem;
            color: #10B981;
            font-weight: 600;
        }}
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
            font-size: 0.72rem;
            color: #CBD5E1;
        }}
        .legend-row + .legend-row {{
            margin-top: 4px;
        }}
        .legend-dot {{
            width: 10px;
            height: 10px;
            border-radius: 3px;
            flex-shrink: 0;
        }}

        /* Right Controls HUD */
        #controls-hud {{
            top: 14px;
            right: 14px;
            padding: 14px 16px;
            width: 260px;
        }}
        .ctrl-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 8px;
            font-size: 0.76rem;
            color: #94A3B8;
        }}
        .ctrl-select {{
            background: #141C2E;
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 6px;
            padding: 4px 8px;
            font-size: 0.74rem;
            color: #F8FAFC;
            cursor: pointer;
            outline: none;
        }}
        .segmented-group {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 4px;
            background: rgba(255, 255, 255, 0.04);
            padding: 3px;
            border-radius: 8px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            margin-bottom: 10px;
        }}
        .seg-btn {{
            background: transparent;
            border: none;
            color: #94A3B8;
            font-size: 0.72rem;
            font-weight: 700;
            padding: 5px 6px;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.2s;
        }}
        .seg-btn.active {{
            background: #00F2FE;
            color: #080B11;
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
            padding: 5px 8px;
            font-size: 0.71rem;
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
        /* BEFORE / AFTER SWIPE DIVIDER & BADGES                     */
        /* ======================================================== */
        #swipe-divider {{
            display: none;
            position: absolute;
            top: 0;
            bottom: 0;
            left: 50%;
            width: 3px;
            background: #00F2FE;
            box-shadow: 0 0 16px rgba(0, 242, 254, 0.85);
            z-index: 900;
            cursor: ew-resize;
            transform: translateX(-50%);
        }}
        #swipe-handle {{
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background: #0F1523;
            border: 2px solid #00F2FE;
            color: #00F2FE;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.9rem;
            font-weight: 800;
            box-shadow: 0 0 20px rgba(0, 242, 254, 0.6);
        }}
        .swipe-side-badge {{
            display: none;
            position: absolute;
            bottom: 84px;
            z-index: 950;
            background: rgba(11, 15, 25, 0.92);
            border: 1px solid rgba(255, 255, 255, 0.16);
            padding: 6px 12px;
            border-radius: 8px;
            font-size: 0.76rem;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            pointer-events: none;
        }}
        #swipe-left-badge {{
            left: 18px;
            color: #E11D48;
            border-color: rgba(225, 29, 72, 0.45);
        }}
        #swipe-right-badge {{
            right: 18px;
            color: #00F2FE;
            border-color: rgba(0, 242, 254, 0.45);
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
            padding: 8px 18px;
            z-index: 1000;
        }}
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
            background: linear-gradient(90deg, #00F2FE 0%, #00F2FE 83.33%, #F59E0B 100%);
            border-radius: 3px;
            pointer-events: none;
        }}
        .yt-scrubber-dot {{
            position: absolute;
            top: 50%;
            left: 83.33%;
            transform: translate(-50%, -50%);
            width: 13px;
            height: 13px;
            background: #FFFFFF;
            border-radius: 50%;
            border: 2px solid #00F2FE;
            box-shadow: 0 0 10px rgba(0, 242, 254, 0.8);
            pointer-events: none;
        }}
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
        .yt-hover-tooltip {{
            position: absolute;
            bottom: 22px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(0, 0, 0, 0.92);
            color: #FFFFFF;
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.72rem;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            pointer-events: none;
            white-space: nowrap;
            opacity: 0;
            border: 1px solid rgba(255,255,255,0.15);
            z-index: 10;
        }}
        .yt-hover-tooltip.visible {{
            opacity: 1;
        }}
        .yt-controls-bar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-top: 4px;
        }}
        .yt-left-group, .yt-right-group {{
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
        .yt-time-display {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 0.76rem;
            color: #94A3B8;
            font-family: 'JetBrains Mono', monospace;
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
        }}
        .yt-tick-click:hover {{
            color: #00F2FE;
        }}
        .yt-tick-forecast {{
            color: #F59E0B;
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

        /* Swipe Bottom Bar (shown when in Swipe mode) */
        #swipe-bar-tray {{
            display: none;
            position: absolute;
            bottom: 16px;
            left: 50%;
            transform: translateX(-50%);
            z-index: 1000;
            background: rgba(11, 15, 25, 0.94);
            backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 12px;
            padding: 10px 18px;
            align-items: center;
            gap: 14px;
            box-shadow: 0 12px 36px rgba(0,0,0,0.6);
        }}
    </style>
</head>
<body>
    <div id="map-container">
        <div id="map"></div>

        <!-- Before / After Swipe Divider -->
        <div id="swipe-divider">
            <div id="swipe-handle">⇄</div>
        </div>
        <div id="swipe-left-badge" class="swipe-side-badge">LEFT: 2015 BASELINE (756.2 km²)</div>
        <div id="swipe-right-badge" class="swipe-side-badge">RIGHT: 2025 OBSERVED (1,066.7 km²)</div>

        <!-- Top-Center 4-Step Guided Story Bar -->
        <div id="story-bar">
            <div class="story-pills">
                <button class="story-pill" id="story-0" onclick="playStory(0)">1. 2015 Core</button>
                <button class="story-pill" id="story-1" onclick="playStory(1)">2. SE Tech Boom</button>
                <button class="story-pill active" id="story-2" onclick="playStory(2)">3. 2025 Surge</button>
                <button class="story-pill" id="story-3" onclick="playStory(3)">4. 2027 AI Forecast</button>
            </div>
            <div id="story-caption" class="story-caption">
                <b>2025 Surge:</b> Bengaluru reached 48.39% built-up (+310.45 km² added in 10 years, peaking at 46.4 km²/yr).
            </div>
        </div>

        <!-- Floating Left Box: Telemetry HUD (Collapsible) -->
        <div id="stats-hud" class="hud-card">
            <div class="hud-header-bar">
                <div class="hud-title-text" id="stats-full-title">
                    <span>🛰️</span> URBAN TELEMETRY
                </div>
                <div class="hud-title-text" id="stats-min-title" style="display: none;">
                    <span id="min-year-text" style="color: #00F2FE; font-family: 'JetBrains Mono';">2025</span> · <span id="min-area-text">1,066.7 km²</span>
                </div>
                <button class="hud-collapse-btn" id="btn-stats-collapse" onclick="toggleStatsHud()" title="Minimize / Expand">−</button>
            </div>
            
            <div id="stats-hud-body" class="hud-collapsible-body">
                <div class="year-display-row">
                    <span id="disp-year" class="current-year">2025</span>
                    <span id="disp-fraction" class="fraction-tag">SATELLITE GROUND TRUTH</span>
                </div>
                
                <div id="disp-badge" class="status-badge status-observed">
                    🛰️ OBSERVED SATELLITE DATA
                </div>
                
                <div class="metric-grid">
                    <div class="metric-box">
                        <div class="metric-lbl">Built-up Footprint</div>
                        <div id="disp-area" class="metric-val">1,066.69 km²</div>
                        <div id="disp-delta-km2" class="metric-delta">+310.45 km² (vs 2015)</div>
                    </div>
                    <div class="metric-box">
                        <div class="metric-lbl">District Share</div>
                        <div id="disp-pct" class="metric-val">48.39%</div>
                        <div id="disp-pct-pts" class="metric-delta">+14.08% Points</div>
                    </div>
                </div>

                <div class="legend-box">
                    <div class="legend-row">
                        <span class="legend-dot" style="background: #E11D48;"></span>
                        <span><b>2015 Urban Core</b> (Baseline City)</span>
                    </div>
                    <div class="legend-row">
                        <span class="legend-dot" style="background: #00F2FE;"></span>
                        <span><b>New Growth</b> (2015–2025 Observed)</span>
                    </div>
                    <div class="legend-row">
                        <span class="legend-dot" style="background: #F59E0B;"></span>
                        <span><b>AI Predicted Growth</b> (2027 New Sprawl)</span>
                    </div>
                </div>
            </div>
        </div>

        <!-- Floating Right Box: Controls & Modes (Collapsible) -->
        <div id="controls-hud" class="hud-card">
            <div class="hud-header-bar">
                <div class="hud-title-text" id="ctrl-full-title">
                    <span>⚙️</span> VIEW & CONTROLS
                </div>
                <div class="hud-title-text" id="ctrl-min-title" style="display: none;">
                    <span>⚙️</span> CONTROLS
                </div>
                <button class="hud-collapse-btn" id="btn-ctrl-collapse" onclick="toggleControlsHud()" title="Minimize / Expand">−</button>
            </div>
            
            <div id="controls-hud-body" class="hud-collapsible-body">
                <div class="hud-title-text" style="margin-bottom: 5px;">Explore Mode</div>
                <div class="segmented-group">
                    <button id="mode-timeline" class="seg-btn active" onclick="setViewMode('timeline')">▶ Timeline</button>
                    <button id="mode-swipe" class="seg-btn" onclick="setViewMode('swipe')">⇄ Before/After</button>
                </div>

                <div class="hud-title-text" style="margin-bottom: 5px;">Visual Style</div>
                <div class="segmented-group">
                    <button id="style-glow" class="seg-btn active" onclick="setLayerStyle('glow')">🔥 Hotspot Glow</button>
                    <button id="style-pixel" class="seg-btn" onclick="setLayerStyle('pixel')">🛰️ 30m Pixels</button>
                </div>

                <div class="ctrl-row">
                    <span>Base Map:</span>
                    <select id="sel-basemap" class="ctrl-select" onchange="changeBaseMap(this.value)">
                        <option value="landsat" selected>🛰️ Original Landsat (Year-by-Year)</option>
                        <option value="dark">Esri Dark Gray</option>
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
                    <span>Landmarks:</span>
                    <input type="checkbox" id="chk-landmarks" checked onchange="toggleLandmarks(this.checked)" style="cursor: pointer;" />
                </div>

                <div class="ctrl-row">
                    <span>Overlay Opacity:</span>
                    <input type="range" id="layer-opacity" min="0.0" max="1.0" step="0.05" value="0.55" style="width: 95px; height: 4px;" oninput="updateMasterOpacity(parseFloat(this.value))">
                </div>

                <div class="hud-title-text" style="margin-top: 6px; margin-bottom: 4px;">Corridor Zoom</div>
                <div class="corridor-btn-row">
                    <div class="corridor-btn" onclick="zoomCorridor('all')">Citywide</div>
                    <div class="corridor-btn" onclick="zoomCorridor('whitefield')">Whitefield (E)</div>
                    <div class="corridor-btn" onclick="zoomCorridor('ecity')">E-City (S)</div>
                    <div class="corridor-btn" onclick="zoomCorridor('airport')">Airport (N)</div>
                </div>
            </div>
        </div>

        <!-- YouTube-Style Timeline Scrubber Tray -->
        <div id="yt-player-tray">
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

            <div class="yt-ticks-row">
                <span class="yt-tick-click" onclick="jumpTo(2015.0)">2015</span>
                <span class="yt-tick-click" onclick="jumpTo(2017.0)">2017</span>
                <span class="yt-tick-click" onclick="jumpTo(2019.0)">2019</span>
                <span class="yt-tick-click" onclick="jumpTo(2021.0)">2021</span>
                <span class="yt-tick-click" onclick="jumpTo(2023.0)">2023</span>
                <span class="yt-tick-click" onclick="jumpTo(2025.0)" style="font-weight: 800; color: #00F2FE;">2025 (Observed)</span>
                <span class="yt-tick-click yt-tick-forecast" onclick="jumpTo(2027.0)">2027 [AI Forecast]</span>
            </div>

            <div class="yt-controls-bar">
                <div class="yt-left-group">
                    <button id="btn-play" class="yt-btn yt-play-btn" onclick="togglePlay()" title="Play / Pause (Space)">▶</button>
                    <button class="yt-btn" onclick="stepEpoch(-1)" title="Previous Milestone">⏮</button>
                    <button class="yt-btn" onclick="stepEpoch(1)" title="Next Milestone">⏭</button>
                    <div class="yt-time-display">
                        <span id="yt-time-cur" class="yt-time-current">2025</span>
                        <span>/</span>
                        <span>2027</span>
                        <span id="yt-badge" class="yt-time-tag tag-observed">OBSERVED</span>
                    </div>
                </div>
                <div class="yt-right-group">
                    <button class="yt-btn yt-speed-btn" onclick="toggleSpeed()" id="btn-speed">1.0x</button>
                    <button class="yt-btn yt-fs-btn" onclick="toggleFullscreen()" title="Fullscreen (F)">⛶</button>
                </div>
            </div>
        </div>

        <!-- Swipe Mode Bottom Bar -->
        <div id="swipe-bar-tray">
            <span style="font-size: 0.78rem; font-weight: 700; color: #CBD5E1;">DRAG VERTICAL BAR TO COMPARE:</span>
            <select id="swipe-right-target" class="ctrl-select" onchange="setSwipeTarget(this.value)">
                <option value="2025" selected>2015 Baseline vs 2025 Observed (+310 km²)</option>
                <option value="2027">2015 Baseline vs 2027 AI Forecast (+341 km²)</option>
            </select>
            <button class="yt-btn" style="font-size: 0.76rem; background: rgba(255,255,255,0.08); padding: 4px 10px;" onclick="setViewMode('timeline')">Exit Swipe</button>
            <button class="yt-btn yt-fs-btn" onclick="toggleFullscreen()" title="Fullscreen (F)">⛶</button>
        </div>
    </div>

    <script>
        const MILESTONES = [
            {{ year: 2015.0, area: 756.24, pct: 34.31 }},
            {{ year: 2017.0, area: 802.01, pct: 36.39 }},
            {{ year: 2019.0, area: 860.18, pct: 39.03 }},
            {{ year: 2021.0, area: 904.89, pct: 41.05 }},
            {{ year: 2023.0, area: 973.85, pct: 44.18 }},
            {{ year: 2025.0, area: 1066.69, pct: 48.39 }},
            {{ year: 2027.0, area_035: 1097.41, pct_035: 49.79, area_050: 1005.09, pct_050: 45.60 }}
        ];

        const STORIES = [
            {{
                year: 2015.0, center: [12.9716, 77.5946], zoom: 11, isAI: false,
                caption: "<b>2015 Core:</b> Built-up footprint covered 756.24 km² (34.3%), concentrated mainly inside the central city."
            }},
            {{
                year: 2021.0, center: [12.8850, 77.6900], zoom: 12, isAI: false,
                caption: "<b>SE Tech Boom:</b> Sarjapur, Bellandur & Electronic City absorbed 31.3% of all new sprawl across Bengaluru."
            }},
            {{
                year: 2025.0, center: [12.9716, 77.6300], zoom: 11, isAI: false,
                caption: "<b>2025 Surge:</b> Bengaluru reached 48.39% built-up (+310.45 km² added in 10 years, peaking at 46.4 km²/yr)."
            }},
            {{
                year: 2027.0, center: [13.0800, 77.6800], zoom: 11, isAI: true,
                caption: "<b>2027 AI Forecast:</b> ConvLSTM predicts +30.72 km² of new growth along Airport (N), Whitefield (E) & Sarjapur fringes."
            }}
        ];

        const OVERLAYS_ALL = {json.dumps(overlays)};
        const GEOJSON_BOUNDARY = {geojson_boundary_str};
        const GEOJSON_MASK = {geojson_mask_str};
        const BOUNDS = [[12.654884, 77.322716], [13.235021, 77.840358]];
        const MAX_BOUNDS = [[12.56, 77.20], [13.34, 77.96]];

        let currentYear = {initial_year};
        let activeThreshold = {initial_threshold};
        let masterOpacity = 0.55;
        let currentBaseMap = 'landsat';
        let currentStyle = 'glow';
        let viewMode = 'timeline';
        let swipeTargetYear = '2025';
        let swipeFrac = 0.5;
        let isDraggingSwipe = false;
        let isDraggingProgress = false;
        let isPlaying = false;
        let playInterval = null;
        let playSpeed = 1.0;

        // Initialize Map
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

        // Custom Panes for clean Z-ordering & Swipe Clipping
        map.createPane('beforeSatPane').style.zIndex = 405;
        map.createPane('beforePane').style.zIndex = 410;
        map.createPane('afterSatPane').style.zIndex = 415;
        map.createPane('afterPane').style.zIndex = 420;
        map.createPane('maskPane').style.zIndex = 450;
        map.createPane('landmarkPane').style.zIndex = 480;

        // Base Maps (Zero API keys)
        const baseLayers = {{
            dark: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ maxZoom: 16 }}),
            satellite: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ maxZoom: 17 }}),
            gray: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{{z}}/{{y}}/{{x}}', {{ maxZoom: 16 }}),
            osm: L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{ maxZoom: 18 }})
        }};
        baseLayers.dark.addTo(map);

        // Year-by-Year Original Landsat True-Color Imagery (2015-2025)
        const landsatAfterLayers = {{}};
        const landsatBeforeLayers = {{}};
        const landsatYears = [2015, 2017, 2019, 2021, 2023, 2025];
        if (OVERLAYS_ALL['landsat']) {{
            landsatYears.forEach(yr => {{
                const b64 = OVERLAYS_ALL['landsat'][String(yr)];
                if (b64) {{
                    landsatAfterLayers[yr] = L.imageOverlay('data:image/png;base64,' + b64, BOUNDS, {{
                        opacity: 0, interactive: false, pane: 'afterSatPane'
                    }}).addTo(map);
                }}
            }});
            if (OVERLAYS_ALL['landsat']['2015']) {{
                landsatBeforeLayers[2015] = L.imageOverlay('data:image/png;base64,' + OVERLAYS_ALL['landsat']['2015'], BOUNDS, {{
                    opacity: 0, interactive: false, pane: 'beforeSatPane'
                }}).addTo(map);
            }}
        }}

        function changeBaseMap(type) {{
            currentBaseMap = type;
            Object.values(baseLayers).forEach(l => map.removeLayer(l));
            if (type === 'landsat') {{
                baseLayers.dark.addTo(map);
            }} else if (baseLayers[type]) {{
                baseLayers[type].addTo(map);
            }}
            if (viewMode === 'swipe') {{
                applySwipeVisuals();
            }} else {{
                updateMapForYear(currentYear);
            }}
        }}

        // Instantiate Both Glow & Pixel Layers in afterPane (plus a dedicated 2015 layer in beforePane for Swipe!)
        const overlayLayers = {{ glow: {{}}, pixel: {{}} }};
        const layerKeys = ['core_2015', 'delta_2017', 'delta_2019', 'delta_2021', 'delta_2023', 'delta_2025', 'delta_2027_035', 'delta_2027_050'];
        const swipeBeforeLayers = {{}};

        ['glow', 'pixel'].forEach(style => {{
            layerKeys.forEach(k => {{
                const b64 = OVERLAYS_ALL[style][k];
                if (b64) {{
                    overlayLayers[style][k] = L.imageOverlay('data:image/png;base64,' + b64, BOUNDS, {{
                        opacity: 0, interactive: false, pane: 'afterPane'
                    }}).addTo(map);
                }}
            }});
            if (OVERLAYS_ALL[style]['core_2015']) {{
                swipeBeforeLayers[style] = L.imageOverlay('data:image/png;base64,' + OVERLAYS_ALL[style]['core_2015'], BOUNDS, {{
                    opacity: 0, interactive: false, pane: 'beforePane'
                }}).addTo(map);
            }}
        }});

        // Bengaluru Spatial Clipping Mask + Border
        if (GEOJSON_MASK && GEOJSON_MASK.features) {{
            L.geoJSON(GEOJSON_MASK, {{
                pane: 'maskPane',
                style: {{ fillColor: '#080B11', fillOpacity: 1.0, color: '#080B11', weight: 0, interactive: false }}
            }}).addTo(map);
        }}
        if (GEOJSON_BOUNDARY && GEOJSON_BOUNDARY.features) {{
            L.geoJSON(GEOJSON_BOUNDARY, {{
                pane: 'maskPane',
                style: {{ color: '#00F2FE', weight: 1.8, dashArray: '5, 5', fillColor: 'transparent', opacity: 0.85, interactive: false }}
            }}).addTo(map);
        }}

        // Bengaluru Landmark Pins
        const LANDMARKS = [
            {{ name: "CBD / Majestic", sub: "Core", coords: [12.9767, 77.5713] }},
            {{ name: "Whitefield", sub: "IT Hub (E)", coords: [12.9698, 77.7499] }},
            {{ name: "Sarjapur / ORR", sub: "31.3% Sprawl", coords: [12.9100, 77.6950] }},
            {{ name: "Electronic City", sub: "Tech (SE)", coords: [12.8399, 77.6770] }},
            {{ name: "Yelahanka", sub: "North", coords: [13.1007, 77.5963] }},
            {{ name: "KIA Airport", sub: "Aerospace (N)", coords: [13.1986, 77.7066] }},
            {{ name: "Peenya", sub: "Industrial (NW)", coords: [13.0285, 77.5197] }}
        ];
        const landmarkGroup = L.layerGroup().addTo(map);
        LANDMARKS.forEach(lm => {{
            const icon = L.divIcon({{
                className: '',
                html: `<div class="landmark-label"><span class="landmark-dot"></span><span>${{lm.name}}</span><span class="landmark-sub">· ${{lm.sub}}</span></div>`,
                iconSize: [0, 0],
                iconAnchor: [0, 10]
            }});
            L.marker(lm.coords, {{ icon: icon, pane: 'landmarkPane', interactive: false }}).addTo(landmarkGroup);
        }});

        function toggleLandmarks(show) {{
            if (show) landmarkGroup.addTo(map);
            else map.removeLayer(landmarkGroup);
        }}

        // Story Tour
        function playStory(idx) {{
            if (viewMode === 'swipe') setViewMode('timeline');
            stopPlayback();
            isPlaying = false;
            document.getElementById('btn-play').innerText = "▶";

            const s = STORIES[idx];
            if (!s) return;
            document.querySelectorAll('.story-pill').forEach((el, i) => {{
                el.classList.remove('active', 'active-ai');
                if (i === idx) el.classList.add(s.isAI ? 'active-ai' : 'active');
            }});
            document.getElementById('story-caption').innerHTML = s.caption;
            map.flyTo(s.center, s.zoom, {{ duration: 1.0 }});
            jumpTo(s.year);
        }}

        // View Mode Switching (Timeline vs Before/After Swipe)
        function setViewMode(mode) {{
            viewMode = mode;
            document.getElementById('mode-timeline').classList.toggle('active', mode === 'timeline');
            document.getElementById('mode-swipe').classList.toggle('active', mode === 'swipe');

            const isSwipe = (mode === 'swipe');
            document.getElementById('yt-player-tray').style.display = isSwipe ? 'none' : 'block';
            document.getElementById('swipe-bar-tray').style.display = isSwipe ? 'flex' : 'none';
            document.getElementById('swipe-divider').style.display = isSwipe ? 'block' : 'none';
            document.getElementById('swipe-left-badge').style.display = isSwipe ? 'block' : 'none';
            document.getElementById('swipe-right-badge').style.display = isSwipe ? 'block' : 'none';

            if (isSwipe) {{
                stopPlayback();
                isPlaying = false;
                document.getElementById('btn-play').innerText = "▶";
                applySwipeVisuals();
            }} else {{
                // Remove clip-path on afterPane & afterSatPane
                map.getPane('afterSatPane').style.clipPath = 'none';
                map.getPane('afterPane').style.clipPath = 'none';
                Object.values(swipeBeforeLayers).forEach(l => l.setOpacity(0));
                Object.values(landsatBeforeLayers).forEach(l => l.setOpacity(0));
                updateMapForYear(currentYear);
            }}
        }}

        function setSwipeTarget(yrStr) {{
            swipeTargetYear = yrStr;
            const badge = document.getElementById('swipe-right-badge');
            if (yrStr === '2027') {{
                badge.innerText = "RIGHT: 2027 AI FORECAST (1,097.4 km²)";
                badge.style.color = "#F59E0B";
                badge.style.borderColor = "rgba(245, 158, 11, 0.45)";
            }} else {{
                badge.innerText = "RIGHT: 2025 OBSERVED (1,066.7 km²)";
                badge.style.color = "#00F2FE";
                badge.style.borderColor = "rgba(0, 242, 254, 0.45)";
            }}
            applySwipeVisuals();
        }}

        function applySwipeVisuals() {{
            if (viewMode !== 'swipe') return;
            // Show 2015 core (and 2015 Landsat if active) on before panes
            Object.values(swipeBeforeLayers).forEach(l => l.setOpacity(0));
            if (swipeBeforeLayers[currentStyle]) swipeBeforeLayers[currentStyle].setOpacity(masterOpacity);

            Object.values(landsatBeforeLayers).forEach(l => l.setOpacity(0));
            if (currentBaseMap === 'landsat' && landsatBeforeLayers[2015]) {{
                landsatBeforeLayers[2015].setOpacity(1.0);
            }}

            // Show target year on after panes
            const targetYr = swipeTargetYear === '2027' ? 2027.0 : 2025.0;
            updateMapForYear(targetYr);
            updateSwipeClip();
        }}

        function updateSwipeClip() {{
            if (viewMode !== 'swipe') return;
            const size = map.getSize();
            const dividerX = swipeFrac * size.x;
            document.getElementById('swipe-divider').style.left = dividerX + 'px';

            const nw = map.containerPointToLayerPoint([0, 0]);
            const se = map.containerPointToLayerPoint(size);
            const clipX = map.containerPointToLayerPoint([dividerX, 0]).x;
            const clipPoly = `polygon(${{clipX}}px ${{nw.y}}px, ${{se.x}}px ${{nw.y}}px, ${{se.x}}px ${{se.y}}px, ${{clipX}}px ${{se.y}}px)`;

            map.getPane('afterSatPane').style.clipPath = clipPoly;
            map.getPane('afterPane').style.clipPath = clipPoly;
        }}

        map.on('move zoom viewreset resize', updateSwipeClip);

        const swipeDivider = document.getElementById('swipe-divider');
        swipeDivider.addEventListener('mousedown', (e) => {{
            e.stopPropagation();
            isDraggingSwipe = true;
            map.dragging.disable();
        }});
        window.addEventListener('mousemove', (e) => {{
            if (!isDraggingSwipe) return;
            const rect = document.getElementById('map-container').getBoundingClientRect();
            swipeFrac = Math.max(0.05, Math.min(0.95, (e.clientX - rect.left) / rect.width));
            updateSwipeClip();
        }});
        window.addEventListener('mouseup', () => {{
            if (isDraggingSwipe) {{
                isDraggingSwipe = false;
                map.dragging.enable();
            }}
        }});

        // Style Toggle (Glow vs 30m Pixels)
        function setLayerStyle(style) {{
            currentStyle = style;
            document.getElementById('style-glow').classList.toggle('active', style === 'glow');
            document.getElementById('style-pixel').classList.toggle('active', style === 'pixel');
            if (viewMode === 'swipe') applySwipeVisuals();
            else updateMapForYear(currentYear);
        }}

        // Corridor Zoom
        const CORRIDORS = {{
            all: {{ center: [12.9716, 77.5946], zoom: 11 }},
            whitefield: {{ center: [12.9750, 77.7350], zoom: 13 }},
            ecity: {{ center: [12.8450, 77.6700], zoom: 13 }},
            airport: {{ center: [13.1400, 77.6300], zoom: 12 }}
        }};
        function zoomCorridor(name) {{
            const c = CORRIDORS[name];
            if (c) map.flyTo(c.center, c.zoom, {{ duration: 1.0 }});
        }}

        // Collapse HUD Boxes
        let statsCollapsed = false;
        function toggleStatsHud() {{
            statsCollapsed = !statsCollapsed;
            document.getElementById('stats-hud').classList.toggle('collapsed', statsCollapsed);
            document.getElementById('btn-stats-collapse').innerText = statsCollapsed ? "+" : "−";
            document.getElementById('stats-full-title').style.display = statsCollapsed ? "none" : "flex";
            document.getElementById('stats-min-title').style.display = statsCollapsed ? "flex" : "none";
        }}

        let ctrlCollapsed = false;
        function toggleControlsHud() {{
            ctrlCollapsed = !ctrlCollapsed;
            document.getElementById('controls-hud').classList.toggle('collapsed', ctrlCollapsed);
            document.getElementById('btn-ctrl-collapse').innerText = ctrlCollapsed ? "+" : "−";
            document.getElementById('ctrl-full-title').style.display = ctrlCollapsed ? "none" : "flex";
            document.getElementById('ctrl-min-title').style.display = ctrlCollapsed ? "flex" : "none";
        }}

        // Fullscreen
        function toggleFullscreen() {{
            const container = document.getElementById('map-container');
            if (!document.fullscreenElement && !document.webkitFullscreenElement) {{
                if (container.requestFullscreen) container.requestFullscreen();
                else if (container.webkitRequestFullscreen) container.webkitRequestFullscreen();
            }} else {{
                if (document.exitFullscreen) document.exitFullscreen();
                else if (document.webkitExitFullscreen) document.webkitExitFullscreen();
            }}
        }}
        document.addEventListener('fullscreenchange', () => setTimeout(() => {{ map.invalidateSize(); updateSwipeClip(); }}, 200));

        function updateMasterOpacity(val) {{
            masterOpacity = val;
            if (viewMode === 'swipe') applySwipeVisuals();
            else updateMapForYear(currentYear);
        }}

        function setThreshold(th) {{
            activeThreshold = th;
            if (viewMode === 'swipe') applySwipeVisuals();
            else updateMapForYear(currentYear);
        }}

        function jumpTo(yr) {{
            currentYear = Math.max(2015.0, Math.min(2027.0, yr));
            updateMapForYear(currentYear);
        }}

        function stepEpoch(direction) {{
            const epochYears = [2015, 2017, 2019, 2021, 2023, 2025, 2027];
            let target;
            if (direction > 0) {{
                target = epochYears.find(y => y > currentYear + 0.05) || 2027;
            }} else {{
                target = [...epochYears].reverse().find(y => y < currentYear - 0.05) || 2015;
            }}
            jumpTo(target);
        }}

        function updateMapForYear(yr) {{
            // Zero out both styles first
            ['glow', 'pixel'].forEach(s => {{
                Object.values(overlayLayers[s]).forEach(l => l.setOpacity(0));
            }});

            // Update year-by-year Original Landsat imagery if selected
            Object.values(landsatAfterLayers).forEach(l => l.setOpacity(0));
            if (currentBaseMap === 'landsat') {{
                if (yr >= 2025.0) {{
                    if (landsatAfterLayers[2025]) landsatAfterLayers[2025].setOpacity(1.0);
                }} else {{
                    let satPrev = 2015, satNext = 2017;
                    for (let i = 0; i < landsatYears.length - 1; i++) {{
                        if (yr >= landsatYears[i] && yr <= landsatYears[i + 1]) {{
                            satPrev = landsatYears[i];
                            satNext = landsatYears[i + 1];
                            break;
                        }}
                    }}
                    const satFrac = (yr - satPrev) / (satNext - satPrev);
                    if (landsatAfterLayers[satPrev]) landsatAfterLayers[satPrev].setOpacity(1.0);
                    if (satFrac > 0 && landsatAfterLayers[satNext]) landsatAfterLayers[satNext].setOpacity(satFrac);
                }}
            }}

            const activeSet = overlayLayers[currentStyle];
            if (activeSet['core_2015']) activeSet['core_2015'].setOpacity(masterOpacity);

            const years = [2015, 2017, 2019, 2021, 2023, 2025, 2027];
            let prevYear = 2015, nextYear = 2017, prevIdx = 0;
            for (let i = 0; i < years.length - 1; i++) {{
                if (yr >= years[i] && yr <= years[i + 1]) {{
                    prevYear = years[i];
                    nextYear = years[i + 1];
                    prevIdx = i;
                    break;
                }}
            }}
            const fraction = (yr - prevYear) / (nextYear - prevYear);

            const histDeltas = [
                {{ yr: 2017, key: 'delta_2017' }},
                {{ yr: 2019, key: 'delta_2019' }},
                {{ yr: 2021, key: 'delta_2021' }},
                {{ yr: 2023, key: 'delta_2023' }},
                {{ yr: 2025, key: 'delta_2025' }}
            ];
            histDeltas.forEach(item => {{
                const layer = activeSet[item.key];
                if (!layer) return;
                if (yr >= item.yr) layer.setOpacity(masterOpacity);
                else if (nextYear === item.yr && fraction > 0) layer.setOpacity(masterOpacity * fraction);
            }});

            const forecastDeltaKey = activeThreshold === 0.35 ? 'delta_2027_035' : 'delta_2027_050';
            if (yr > 2025.0 && activeSet[forecastDeltaKey]) {{
                const fcFrac = Math.min(1.0, (yr - 2025.0) / 2.0);
                activeSet[forecastDeltaKey].setOpacity(masterOpacity * fcFrac);
            }}

            // Interpolate Telemetry
            const mPrev = MILESTONES[prevIdx], mNext = MILESTONES[prevIdx + 1];
            const prevArea = prevYear === 2027 ? (activeThreshold === 0.35 ? mPrev.area_035 : mPrev.area_050) : mPrev.area;
            const prevPct = prevYear === 2027 ? (activeThreshold === 0.35 ? mPrev.pct_035 : mPrev.pct_050) : mPrev.pct;
            const nextArea = nextYear === 2027 ? (activeThreshold === 0.35 ? mNext.area_035 : mNext.area_050) : mNext.area;
            const nextPct = nextYear === 2027 ? (activeThreshold === 0.35 ? mNext.pct_035 : mNext.pct_050) : mNext.pct;

            const currArea = prevArea + (nextArea - prevArea) * fraction;
            const currPct = prevPct + (nextPct - prevPct) * fraction;
            const delta2015 = currArea - 756.24;
            const pctPts2015 = currPct - 34.31;

            const isExact = (yr % 2 === 1 && yr <= 2025) || yr === 2027;
            const isFuture = yr > 2025.0;
            const formattedYear = isExact ? yr.toFixed(0) : yr.toFixed(1);

            const dispYear = document.getElementById('disp-year');
            dispYear.innerText = formattedYear;
            dispYear.className = isFuture ? "current-year predicted" : "current-year";

            document.getElementById('min-year-text').innerText = formattedYear;
            document.getElementById('min-area-text').innerText = currArea.toFixed(1) + " km²";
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

            const pctProgress = ((yr - 2015.0) / (2027.0 - 2015.0)) * 100.0;
            document.getElementById('yt-played-bar').style.width = pctProgress + "%";
            document.getElementById('yt-scrubber-dot').style.left = pctProgress + "%";
            document.getElementById('yt-time-cur').innerText = formattedYear;
        }}

        // YouTube Scrubber Interactions
        const progressContainer = document.getElementById('yt-progress-container');
        const tooltip = document.getElementById('yt-tooltip');
        function getYearFromMouseEvent(e) {{
            const rect = progressContainer.getBoundingClientRect();
            const posX = Math.max(0, Math.min(e.clientX - rect.left, rect.width));
            return 2015.0 + (posX / rect.width) * (2027.0 - 2015.0);
        }}
        progressContainer.addEventListener('mousemove', (e) => {{
            const rect = progressContainer.getBoundingClientRect();
            const posX = Math.max(0, Math.min(e.clientX - rect.left, rect.width));
            const yr = getYearFromMouseEvent(e);
            tooltip.style.left = posX + "px";
            tooltip.innerText = yr.toFixed(1) + (yr > 2025.0 ? " [AI]" : "");
            tooltip.classList.add('visible');
            if (isDraggingProgress) jumpTo(yr);
        }});
        progressContainer.addEventListener('mouseleave', () => tooltip.classList.remove('visible'));
        progressContainer.addEventListener('mousedown', (e) => {{ isDraggingProgress = true; jumpTo(getYearFromMouseEvent(e)); }});
        window.addEventListener('mousemove', (e) => {{ if (isDraggingProgress) jumpTo(getYearFromMouseEvent(e)); }});
        window.addEventListener('mouseup', () => {{ isDraggingProgress = false; }});

        function togglePlay() {{
            isPlaying = !isPlaying;
            document.getElementById('btn-play').innerText = isPlaying ? "⏸" : "▶";
            if (isPlaying) startPlayback();
            else stopPlayback();
        }}
        function startPlayback() {{
            stopPlayback();
            const step = 0.04 * playSpeed;
            playInterval = setInterval(() => {{
                currentYear += step;
                if (currentYear > 2027.0) currentYear = 2015.0;
                updateMapForYear(currentYear);
            }}, 50);
        }}
        function stopPlayback() {{
            if (playInterval) {{ clearInterval(playInterval); playInterval = null; }}
        }}
        function toggleSpeed() {{
            playSpeed = playSpeed === 1.0 ? 1.5 : (playSpeed === 1.5 ? 2.0 : (playSpeed === 2.0 ? 0.5 : 1.0));
            document.getElementById('btn-speed').innerText = playSpeed.toFixed(1) + "x";
            if (isPlaying) startPlayback();
        }}

        window.addEventListener('keydown', (e) => {{
            if (e.code === 'Space' && viewMode === 'timeline') {{ e.preventDefault(); togglePlay(); }}
            else if (e.code === 'ArrowRight' && viewMode === 'timeline') jumpTo(currentYear + 0.2);
            else if (e.code === 'ArrowLeft' && viewMode === 'timeline') jumpTo(currentYear - 0.2);
            else if (e.key === 'f' || e.key === 'F') toggleFullscreen();
        }});

        updateMapForYear({initial_year});
    </script>
</body>
</html>
"""
    return html
