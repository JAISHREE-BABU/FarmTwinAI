"""Stylized 3D field visualization for the Digital Twin page.

Pure CSS 3D (perspective + preserve-3d) + vanilla JS — no external
libraries, no CDN, no internet dependency, consistent with the rest of
the app's free-only / offline-safe design.

IMPORTANT: this is a decorative, stylized representation of the twin's
ESTIMATED/SIMULATED state (crop height/color <- NDVI & crop stress,
ground tone <- estimated soil moisture, weather overlay <- live/mock
weather). It is NOT real field imagery or a geospatial model - there is
no sensor or satellite feed behind it, same as the rest of this system.
"""
from __future__ import annotations

import hashlib
import random

import streamlit.components.v1 as components

ROWS, COLS = 5, 9
CELL = 52
MARGIN = 26
PLANT_W = 20


def _seeded_random(farm_id: str) -> random.Random:
    seed = int(hashlib.sha256(f"3d:{farm_id}".encode()).hexdigest(), 16) % (2**32)
    return random.Random(seed)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def _lerp_hex(c1: str, c2: str, t: float) -> str:
    c1 = c1.lstrip("#")
    c2 = c2.lstrip("#")
    r1, g1, b1 = int(c1[0:2], 16), int(c1[2:4], 16), int(c1[4:6], 16)
    r2, g2, b2 = int(c2[0:2], 16), int(c2[2:4], 16), int(c2[4:6], 16)
    r, g, b = round(_lerp(r1, r2, t)), round(_lerp(g1, g2, t)), round(_lerp(b1, b2, t))
    return f"#{r:02x}{g:02x}{b:02x}"


def _plant_colors(health: float) -> tuple[str, str]:
    """Returns (base_color, tip_color) for a plant of given 0..1 health."""
    if health < 0.5:
        base = _lerp_hex("#8a5a2b", "#b6a13a", health / 0.5)
    else:
        base = _lerp_hex("#b6a13a", "#2f8f3b", (health - 0.5) / 0.5)
    tip = _lerp_hex(base, "#eafbe0", 0.35)
    return base, tip


def render(twin) -> None:
    rnd = _seeded_random(twin.farm_id)
    stress_factor = {"low": 1.0, "medium": 0.72, "high": 0.45}.get(twin.crop_stress, 0.8)
    pest_density = {"low": 0.0, "medium": 0.10, "high": 0.22}.get(twin.pest_risk, 0.0)
    ndvi = max(0.05, min(0.95, twin.ndvi or 0.5))
    moisture = max(0.0, min(100.0, twin.estimated_soil_moisture_pct))

    ground_dry, ground_wet = "#d8b779", "#5c3c22"
    ground_color = _lerp_hex(ground_dry, ground_wet, moisture / 100)

    ground_w = COLS * CELL
    ground_h = ROWS * CELL

    plants = []
    for r in range(ROWS):
        for c in range(COLS):
            health = max(0.05, min(1.0, ndvi + rnd.uniform(-0.10, 0.10))) * stress_factor
            base, tip = _plant_colors(health)
            height_px = round(16 + health * 44)
            x = MARGIN + c * CELL + (CELL - PLANT_W) / 2
            y = MARGIN + r * CELL + (CELL - PLANT_W) / 2
            pest_marker = rnd.random() < pest_density
            pest_html = '<div class="fw3d-pest" title="Elevated pest/disease risk"></div>' if pest_marker else ""
            plants.append(
                f'<div class="fw3d-plant" style="left:{x:.0f}px; top:{y:.0f}px; width:{PLANT_W}px; '
                f'height:{height_px}px; background:linear-gradient(to top, {base}, {tip});">{pest_html}</div>'
            )

    rain_prob = getattr(twin, "_rain_probability_pct", None)
    rainfall = twin.rainfall_mm or 0.0
    temp_hint = twin.weather_state or ""
    is_rainy = rainfall > 4 or "rain" in (temp_hint.lower())
    is_hot = any(tok in temp_hint for tok in ["3", "4"]) and "°C" in temp_hint  # coarse heuristic, harmless if wrong

    if is_rainy:
        weather_icon, weather_label, weather_class = "🌧️", "Rain in the twin's weather data", "fw3d-rain"
    elif twin.crop_stress == "high":
        weather_icon, weather_label, weather_class = "☀️", "Warm / dry conditions", "fw3d-sun"
    else:
        weather_icon, weather_label, weather_class = "⛅", "Mild conditions", ""

    rain_drops = "".join(
        f'<div class="fw3d-drop" style="left:{rnd.uniform(0,100):.0f}%; animation-delay:{rnd.uniform(0,1.4):.2f}s;"></div>'
        for _ in range(28)
    ) if is_rainy else ""

    stage_w = ground_w + MARGIN * 2
    stage_h = ground_h + MARGIN * 2 + 40

    html = f"""
    <div class="fw3d-wrap">
      <div class="fw3d-toolbar">
        <button id="fw3d-reset" type="button">⟲ Reset view</button>
        <label class="fw3d-toggle"><input type="checkbox" id="fw3d-auto" checked> Auto-rotate</label>
        <span class="fw3d-hint">🖱️ Drag to rotate</span>
        <span class="fw3d-weather-chip {weather_class}">{weather_icon} {weather_label}</span>
      </div>
      <div class="fw3d-stage" id="fw3d-stage">
        <div class="fw3d-scene" id="fw3d-scene">
          <div class="fw3d-ground" style="width:{ground_w}px; height:{ground_h}px; left:{MARGIN}px; top:{MARGIN}px;
               background:{ground_color}; box-shadow: inset 0 0 40px rgba(0,0,0,{0.15 + moisture/400:.2f});"></div>
          {"".join(plants)}
        </div>
        <div class="fw3d-rain-overlay">{rain_drops}</div>
      </div>
      <div class="fw3d-legend">
        <span><i class="fw3d-swatch" style="background:linear-gradient(to top,#8a5a2b,#2f8f3b)"></i> Plant height/color = estimated NDVI &amp; crop stress</span>
        <span><i class="fw3d-swatch" style="background:linear-gradient(to right,{ground_dry},{ground_wet})"></i> Ground tone = estimated soil moisture ({moisture:.0f}%)</span>
        <span><i class="fw3d-swatch fw3d-swatch-pest"></i> Red marker = elevated pest/disease risk</span>
      </div>
      <div class="fw3d-disclaimer">🛰️ Stylized simulated visualization built from the twin's estimated/simulated data — not real field imagery, no sensors or satellite feed involved.</div>
    </div>

    <style>
      .fw3d-wrap {{ font-family: -apple-system, Segoe UI, sans-serif; }}
      .fw3d-toolbar {{
        display:flex; align-items:center; gap:14px; flex-wrap:wrap;
        margin-bottom:8px; font-size:0.82rem; color:#3a4a3a;
      }}
      .fw3d-toolbar button {{
        background:#1E7A3E; color:#fff; border:none; border-radius:8px;
        padding:6px 12px; font-size:0.8rem; cursor:pointer;
      }}
      .fw3d-toolbar button:hover {{ background:#175f31; }}
      .fw3d-toggle {{ display:flex; align-items:center; gap:5px; cursor:pointer; }}
      .fw3d-hint {{ color:#7a8a7a; }}
      .fw3d-weather-chip {{
        margin-left:auto; background:#EFEAFB; color:#5B3FA6; padding:3px 10px;
        border-radius:999px; font-size:0.78rem; font-weight:600;
      }}
      .fw3d-stage {{
        width:100%; height:{stage_h + 60}px; perspective: 1300px;
        display:flex; align-items:center; justify-content:center;
        background: radial-gradient(ellipse at center, #eaf3ea 0%, #dfe9df 100%);
        border-radius:16px; border:1px solid #E1EAE1; position:relative; overflow:hidden;
        cursor:grab; user-select:none;
      }}
      .fw3d-stage:active {{ cursor:grabbing; }}
      .fw3d-scene {{
        position:relative; width:{stage_w}px; height:{stage_h}px;
        transform-style: preserve-3d;
        transform: rotateX(55deg) rotateZ(-34deg);
        transition: transform 0.12s ease-out;
      }}
      .fw3d-ground {{
        position:absolute; border-radius:6px;
        transform: translateZ(-4px);
        background-image: repeating-linear-gradient(90deg, rgba(0,0,0,0.05) 0 2px, transparent 2px {CELL}px),
                           repeating-linear-gradient(0deg, rgba(0,0,0,0.05) 0 2px, transparent 2px {CELL}px);
      }}
      .fw3d-plant {{
        position:absolute; border-radius:5px 5px 9px 9px;
        transform-origin: 50% 100%;
        transform: rotateX(-90deg);
        box-shadow: 0 0 3px rgba(0,0,0,0.25);
      }}
      .fw3d-pest {{
        position:absolute; top:-7px; left:50%; transform:translateX(-50%);
        width:9px; height:9px; border-radius:50%; background:#e0413a;
        box-shadow: 0 0 6px 2px rgba(224,65,58,0.65);
        animation: fw3d-pulse 1.4s ease-in-out infinite;
      }}
      @keyframes fw3d-pulse {{ 0%,100% {{ opacity:1; }} 50% {{ opacity:0.35; }} }}
      .fw3d-rain-overlay {{ position:absolute; inset:0; pointer-events:none; overflow:hidden; }}
      .fw3d-drop {{
        position:absolute; top:-10%; width:2px; height:16px;
        background: linear-gradient(to bottom, rgba(90,140,220,0), rgba(90,140,220,0.55));
        animation: fw3d-fall 1s linear infinite;
      }}
      @keyframes fw3d-fall {{ to {{ transform: translateY(420px); }} }}
      .fw3d-legend {{
        display:flex; flex-wrap:wrap; gap:16px; margin-top:10px; font-size:0.76rem; color:#4a5a4a;
      }}
      .fw3d-legend span {{ display:flex; align-items:center; gap:6px; }}
      .fw3d-swatch {{ display:inline-block; width:22px; height:10px; border-radius:3px; }}
      .fw3d-swatch-pest {{ width:10px; height:10px; border-radius:50%; background:#e0413a; }}
      .fw3d-disclaimer {{ margin-top:8px; font-size:0.74rem; color:#8a958a; }}
    </style>

    <script>
      (function() {{
        const scene = document.getElementById('fw3d-scene');
        const stage = document.getElementById('fw3d-stage');
        const resetBtn = document.getElementById('fw3d-reset');
        const autoChk = document.getElementById('fw3d-auto');

        let rotX = 55, rotZ = -34;
        const defaultRotX = 55, defaultRotZ = -34;
        let dragging = false, lastX = 0, lastY = 0, autoRotate = true;

        function apply() {{
          scene.style.transform = 'rotateX(' + rotX + 'deg) rotateZ(' + rotZ + 'deg)';
        }}

        stage.addEventListener('mousedown', (e) => {{
          dragging = true; lastX = e.clientX; lastY = e.clientY;
        }});
        window.addEventListener('mouseup', () => dragging = false);
        window.addEventListener('mousemove', (e) => {{
          if (!dragging) return;
          const dx = e.clientX - lastX, dy = e.clientY - lastY;
          lastX = e.clientX; lastY = e.clientY;
          rotZ += dx * 0.4;
          rotX = Math.max(20, Math.min(85, rotX - dy * 0.3));
          apply();
        }});
        stage.addEventListener('touchstart', (e) => {{
          const t = e.touches[0]; dragging = true; lastX = t.clientX; lastY = t.clientY;
        }}, {{passive:true}});
        window.addEventListener('touchend', () => dragging = false);
        window.addEventListener('touchmove', (e) => {{
          if (!dragging) return;
          const t = e.touches[0];
          const dx = t.clientX - lastX, dy = t.clientY - lastY;
          lastX = t.clientX; lastY = t.clientY;
          rotZ += dx * 0.4;
          rotX = Math.max(20, Math.min(85, rotX - dy * 0.3));
          apply();
        }}, {{passive:true}});

        resetBtn.addEventListener('click', () => {{
          rotX = defaultRotX; rotZ = defaultRotZ; apply();
        }});
        autoChk.addEventListener('change', () => {{ autoRotate = autoChk.checked; }});

        function tick() {{
          if (autoRotate && !dragging) {{ rotZ += 0.05; apply(); }}
          requestAnimationFrame(tick);
        }}
        requestAnimationFrame(tick);
      }})();
    </script>
    """

    components.html(html, height=stage_h + 160, scrolling=False)
