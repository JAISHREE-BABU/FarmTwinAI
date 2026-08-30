# 🌾 FarmTwin AI

### AI-Powered Digital Twin for Personalized Agriculture

A **100% software-based**, **free-only** prototype that builds a continuously evolving digital twin of an
individual farm and uses a multi-agent AI system to analyze it, predict risk, simulate future scenarios,
and generate explainable, multilingual, voice-enabled recommendations that improve from farmer feedback.

No hardware. No paid APIs. No mandatory setup. It runs immediately in **Demo Mode**.

---

## 1. Problem Statement

Smallholder farmers rarely have access to personalized, data-driven agronomic advice. Generic advisories
ignore each farm's specific crop stage, soil, local weather trend, and market conditions. Physical IoT
sensor networks that could provide farm-specific data are expensive, hard to maintain, and out of reach for
most farmers — so any realistic solution has to work entirely from **software**: farmer-entered knowledge,
free public data, and computation.

## 2. Proposed Solution

FarmTwin AI builds a **Farm Digital Twin** — a live, structured model of one farm's estimated agronomic
state — purely from farmer input plus free weather/market/agronomy data and simulated remote-sensing
signals. A team of cooperating **AI agents** (weather, crop, soil, pest/disease, market) analyzes the twin
from their own domain, and a **Decision Agent** reconciles their findings into one prioritized, explainable
recommendation. Farmers can test "what-if" scenarios, get advice in their language (with voice playback),
ask a chatbot grounded in their farm's live state, and give feedback that adjusts future recommendations
through a lightweight adaptive-learning loop.

## 3. System Workflow

```text
                 FARMER
                    │
                    ▼
            FARMER PROFILE
                    │
                    ▼
            DATA COLLECTION
                    │
       ┌────────────┼────────────┐
       ▼            ▼            ▼
    WEATHER      SATELLITE     MARKET
      DATA          DATA         DATA
       │            │            │
       └────────────┼────────────┘
                    ▼
             FARM DIGITAL TWIN
                    │
                    ▼
             MULTI-AGENT AI
                    │
       ┌────────────┼────────────┬─────────────┐
       ▼            ▼            ▼             ▼
   WEATHER        CROP         SOIL          PEST
    AGENT         AGENT        AGENT        AGENT      MARKET AGENT
       └────────────┴────────────┴─────────────┴──────────┘
                              │
                              ▼
                       DECISION AGENT
                              │
                              ▼
                    SCENARIO SIMULATION
                              │
                              ▼
                     EXPLAINABLE AI LAYER
                              │
                              ▼
                   FARMER RECOMMENDATION
                    ┌─────────┴─────────┐
                    ▼                   ▼
               TEXT / CHAT            VOICE
                    │
                    ▼
                 FEEDBACK
                    │
                    ▼
            ADAPTIVE LEARNING
                    │
                    ▼
           UPDATED DIGITAL TWIN
```

## 4. Architecture

```mermaid
flowchart TD
    A[Farmer - Streamlit UI] --> B[Farm Profile / Onboarding]
    B --> C[(SQLite Database)]
    C --> D[Digital Twin Builder]
    D --> E[data/weather.py]
    D --> F[data/satellite.py]
    D --> G[data/market.py]
    E -->|Live: OpenWeatherMap free tier| E
    E -->|Fallback| E1[Mock weather]
    F -->|Simulated NDVI| F1[Crop-stage driven model]
    G -->|Live: data.gov.in Agmarknet| G
    G -->|Fallback| G1[Historical CSV / Mock]
    D --> H[FarmDigitalTwin]
    H --> I[LangGraph Multi-Agent Pipeline]
    I --> I1[Weather Agent]
    I --> I2[Crop Agent]
    I --> I3[Soil Agent]
    I --> I4[Pest and Disease Agent]
    I --> I5[Market Agent]
    I1 --> J[Decision Agent]
    I2 --> J
    I3 --> J
    I4 --> J
    I5 --> J
    J --> K[Adaptive Learning Weights]
    J --> L[Explainable Recommendation]
    L --> M[Scenario Simulator]
    L --> N[Translation Service - EN/TA/HI]
    L --> O[TTS Service - gTTS / pyttsx3]
    L --> P[Farmer Assistant Chatbot]
    L --> Q[Proactive Alerts]
    L --> R[Farmer Feedback]
    R --> K
    C -.stores.-> H
    C -.stores.-> I
    C -.stores.-> L
    C -.stores.-> R
```

## 5. Digital Twin

`digital_twin/farm_model.py` defines `FarmDigitalTwin`, a plain-Python model of one farm's current state:
location, crop, crop stage, weather, rainfall, NDVI/vegetation health, crop stress, pest/disease/nutrient
risk, water requirement, historical/predicted yield, market status, and an overall **farm health score**.

**There are no physical sensors anywhere in this system.** Every value that isn't directly farmer-entered
carries a provenance tag — `real` (would be true sensor data, unused here), `estimated` (derived from a
transparent formula over farmer input + public data), or `simulated` (a stand-in model, e.g. NDVI). The UI
always shows this tag next to the value (`ESTIMATED`, `SIMULATED`, `DEMO`, `LIVE`, `HISTORICAL`) so nothing
is ever presented as ground truth it isn't. `digital_twin/twin_updater.py` rebuilds the twin from the data
layer, persists a timestamped snapshot to `digital_twin_states`, and generates proactive alerts.

The Digital Twin page also includes a **🧊 3D Field View** (`ui/twin_3d.py`) — a stylized, drag-to-rotate
isometric field built with pure CSS 3D + vanilla JS (no Three.js, no CDN, no internet dependency). Plant
height/color reflects estimated NDVI and crop stress, ground tone reflects estimated soil moisture, and red
markers flag elevated pest/disease risk. It's explicitly labeled as a simulated visualization, not real field
imagery — there's no camera or satellite feed behind it, same as the rest of this system.

## 6. Multi-Agent Architecture

Built with **LangGraph** (`agents/graph.py`): a `StateGraph` fans the twin out to five independent agents in
parallel, then funnels their outputs into the Decision Agent. If `langgraph` isn't importable for any
reason, the exact same agent functions run sequentially instead — behavior is identical either way, so the
app never hard-depends on the framework being installed correctly.

| Agent | File | Input | Output |
|---|---|---|---|
| Weather | `agents/weather_agent.py` | forecast, rainfall, temperature, crop stage | risk, rainfall prediction, temperature risk, recommendation, evidence, confidence |
| Crop | `agents/crop_agent.py` | NDVI (simulated), vegetation health, growth trend | crop health, growth status, yield estimate, evidence, confidence |
| Soil | `agents/soil_agent.py` | soil type, rainfall, crop water need (**no sensors**) | estimated condition, estimated moisture, irrigation need, evidence, confidence |
| Pest & Disease | `agents/pest_agent.py` | crop stage, humidity, agronomy knowledge base | pest/disease risk, possible causes, preventive action - **never a confirmed diagnosis** |
| Market | `agents/market_agent.py` | current/historical price, demand, trend | market trend/risk, selling window, evidence, confidence |
| **Decision** | `agents/decision_agent.py` | all of the above | prioritized, conflict-checked, weighted final recommendation(s) |

Each agent's `recommendation` text is generated through `services/llm_service.py` (an LLM abstraction that
uses a free-tier key if configured, else a deterministic rule-based sentence) — so the pipeline behaves
identically whether or not an LLM key is present.

## 7. Scenario Simulation

`simulation/scenario_simulator.py` implements 9 what-if scenarios (irrigate now / don't irrigate / rainfall
±50% / temperature +3°C / pest outbreak / delayed harvest / price ±15%) using **transparent, traceable
formulas** over the digital twin — every predicted number can be explained by the input it came from, unlike
a black-box model. `compare_scenarios()` runs several side by side and recommends the best option by a
simple, visible scoring rule (`health score − risk penalty − cost penalty`).

## 8. Explainable AI

Every recommendation, from every agent and the Decision Agent, always carries:

```text
Recommendation → what to do
Why            → the reasoning
Evidence       → the specific inputs that drove it
Confidence     → 0-100%, never overstated (soil/pest agents are deliberately capped lower
                  because they have no ground-truth sensor data)
```

Technical Mode (sidebar toggle) additionally exposes raw agent JSON, the full twin state, and data-source
flags — built for a hackathon judge who wants to see the machinery, not just the farmer-facing summary.

## 9. Multilingual Advisory

English, Tamil, and Hindi are supported (`services/translation_service.py`). A curated phrase bank gives
instant, reliable translation for the app's demo recommendation/UI strings; anything outside that bank makes
a best-effort call to the free public LibreTranslate endpoint and **falls back to English unchanged** if
that's unreachable — so the app never breaks or shows a blank string because of translation. The English
original is always shown alongside a translation.

## 10. Voice

"🔊 Listen to Advice" (`services/tts_service.py`) tries **gTTS** (free, needs internet) first, then the fully
offline **pyttsx3** engine, and shows text-only with no error if neither is available.

## 11. Adaptive Learning

`learning/adaptive_learning.py` implements a small, transparent reward loop:

```text
Recommendation → Farmer Action (followed / not) → Outcome (improved / no change / worse)
    → Reward (+/-) → Updated weight for (farm, recommendation_type) → confidence of that
    recommendation type is scaled by the learned weight next time
```

This is a prototype learning signal (bounded exponential-moving weight, not a production RL agent) but it
is fully wired end-to-end: feedback → `learning_history` table → weight → next Decision Agent run.

## 12. Technology Stack

- **UI:** Streamlit + Plotly
- **Orchestration:** LangGraph (with automatic sequential fallback)
- **Persistence:** SQLite + SQLAlchemy ORM
- **LLM:** any OpenAI-compatible free-tier endpoint (optional; deterministic fallback otherwise)
- **TTS:** gTTS / pyttsx3
- **Data:** `requests` against free-tier public APIs, with CSV/mock fallback

## 13. Free APIs / Resources

| Resource | Purpose | Free/Open | API Key | Fallback |
|---|---|---|---|---|
| [OpenWeatherMap](https://openweathermap.org/api) | Weather + 5-day forecast | Free tier (~60 calls/min, 5-day forecast only) | Optional | Deterministic mock weather |
| Simulated NDVI model | Crop health / vegetation | Fully open (no external call) | None | N/A - always simulated in this MVP |
| [data.gov.in Agmarknet](https://data.gov.in/resource/variety-wise-daily-market-prices-data-commodity) | Market prices | Free, generous quota | Optional | Bundled historical CSV → mock |
| Any OpenAI-compatible endpoint | AI reasoning text | Free tier varies by provider | Optional | Deterministic rule-based sentences |
| [gTTS](https://pypi.org/project/gTTS/) | Voice (online) | Free, no key | None | pyttsx3 (offline) → text-only |
| [pyttsx3](https://pypi.org/project/pyttsx3/) | Voice (offline) | Free, open-source | None | Text-only |
| [LibreTranslate](https://libretranslate.com) | Free-text translation | Free public community endpoint (rate-limited) | None | Curated phrase bank → English |

**Satellite note:** true free/open Sentinel-2 NDVI (via Sentinel Hub / Copernicus Data Space, both free) is
documented as a future improvement (`data/satellite.py`) — it requires a drawn field polygon per farm, which
this MVP's onboarding form does not yet collect. The simulated NDVI model is explicitly labeled as such
everywhere it appears.

## 14. API Setup

1. Copy `.env.example` to `.env`.
2. Fill in any keys you have (all optional):
   - `WEATHER_API_KEY` — OpenWeatherMap free-tier key.
   - `MARKET_API_KEY` — data.gov.in free API key.
   - `OPENAI_API_KEY` (+ optionally `LLM_BASE_URL`, `LLM_MODEL`) — any OpenAI-compatible free-tier key.
3. Leave any/all blank to run fully in Demo Mode — nothing else needs to change.

## 15. Installation

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

## 16. Environment Variables

See `.env.example`. No key is ever required, printed, logged, or displayed anywhere in the app or its logs.

## 17. Running Instructions

```bash
streamlit run app.py
```

Open the URL Streamlit prints (default `http://localhost:8501`).

## 18. Demo Instructions (hackathon flow)

1. **Farm Profile →** click **"Load Demo Farm (FARM001)"**.
2. **Dashboard →** view farm health score, key indicators, alerts, and the latest recommendation.
3. **Digital Twin →** see the full state, with every estimated/simulated field clearly labeled.
4. **AI Agents →** click **"Analyze Farm"** to run all 5 agents + the Decision Agent live.
5. **Recommendations →** expand "Explain this recommendation" for evidence/confidence; click **"🔊 Listen to
   Advice"**; submit feedback (👍/👎, followed?, outcome).
6. **Scenario Simulator →** compare "Irrigate now" vs "Don't irrigate" (or any combination) and see the
   recommended option.
7. Switch **🌐 Language** to Tamil or Hindi in the sidebar and revisit Recommendations.
8. **Farmer Assistant →** ask "Should I irrigate today?" or any of the example questions — answers are
   grounded in the live digital twin, not generic text.
9. **Alerts →** see prioritized proactive alerts (High/Medium/Low).
10. **Feedback & Learning →** see how submitted feedback shifted the learned recommendation weight.
11. Toggle **Technical Mode** in the sidebar at any point to see raw agent JSON, twin state, and
    real/estimated/simulated source tags — useful for judges.

## 19. Testing

```bash
pytest
```

`tests/` covers farmer/farm creation, digital twin construction and estimate labeling, data-provider
fallback (weather/satellite/market all default to mock/simulated/CSV with no API keys), each agent's output
schema (including the pest agent's no-diagnosis safety rule), the Decision Agent's combination logic, all 9
scenario simulations, and the feedback → adaptive-learning weight loop. `tests/conftest.py` forces Demo Mode
and points the app at an isolated throwaway SQLite file, so tests never touch your real data or need network
access.

## 20. Limitations

- No physical sensors — every soil/moisture/nutrient value is a labeled estimate, not a measurement. This is
  a deliberate design constraint (see NON-NEGOTIABLE REQUIREMENTS), not an oversight.
- NDVI/satellite data is simulated from crop stage, not pulled from real Sentinel-2 imagery (see §13).
- Free-tier weather/market APIs have rate/quota limits and short forecast horizons; the app degrades to
  mock/historical data gracefully when they're exhausted or unavailable.
- Translation coverage is a curated phrase bank for the app's own generated text; free-text/dynamic strings
  outside that bank rely on a free public MT endpoint that may be rate-limited, in which case English is
  shown instead (never a blank/broken string).
- Adaptive learning is an illustrative, bounded-weight reward loop for demonstration — not a production
  reinforcement-learning system.
- Pest/disease output is a risk estimate from public agronomy knowledge + weather, never a diagnosis; the UI
  and agent output always say so explicitly.

## 21. Future Improvements

- Wire real Sentinel Hub/Copernicus NDVI once farm-polygon drawing is added to onboarding.
- Expand the pest/disease agent to actually analyze the uploaded crop photo (e.g. an open-source vision
  model) instead of only noting that an image was provided.
- Expand the curated translation phrase bank / self-host LibreTranslate for full offline multilingual
  coverage.
- Replace the bounded-weight adaptive learning with a proper contextual-bandit model per crop/region.
- Multi-farm portfolio view for agri-extension officers managing many farmers at once.

---

## Project Structure

```text
agriculture/
├── app.py                     # Streamlit entry point + navigation
├── config.py                  # env vars, capability flags, constants
├── agents/                    # LangGraph multi-agent pipeline
├── digital_twin/               # FarmDigitalTwin model + updater
├── data/                      # weather / satellite / market / knowledge / mock providers
├── simulation/                 # what-if scenario engine
├── learning/                  # adaptive learning (feedback → weights)
├── services/                  # LLM / translation / TTS abstraction layers
├── database/                  # SQLAlchemy models + session helpers
├── ui/                        # one module per Streamlit page
├── data_samples/               # demo farm JSON + historical weather/market CSVs
├── tests/                     # pytest suite (21 tests)
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
└── README.md
```

## Safety

This is a decision-support prototype, not an authoritative agronomic system. Estimates and simulations are
always labeled as such, confidence is always shown, pest/disease output is never a confirmed diagnosis, and
the app never recommends unsafe agrochemical use. Farmers are encouraged to verify high-stakes decisions
with a local agricultural expert.

---

🤖 Built with [Claude Code](https://claude.com/claude-code)
