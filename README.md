# DesignOS

**AI-Native Document Operating System** — Transform natural-language prompts and multimodal attachments (PDFs, images, sketches, screenshots) into interactive, presentation-ready HTML & Tailwind CSS pitch decks and documents.

---

## Architecture (v2.0 — Closed-Loop Agentic Pipeline)

DesignOS uses a **LangGraph stateful workflow** backed by a **capability-aware multi-LLM router** and a **headless Playwright visual critic**:

```mermaid
flowchart LR
    A["User Prompt + Files"] --> B["FastAPI Validation (Magic Bytes & Bounds)"]
    B --> C["Stage 1: Content Planner (JSON Outline)"]
    C --> D["Stage 2: Multimodal HTML Renderer (Tailwind + Inline SVG)"]
    D --> E["Playwright Visual Critic (1280x720 DOM & Overflow Check)"]
    E -->|Issues found & iter < 2| F["Refiner Node (Self-Healing HTML)"]
    F --> E
    E -->|Clean or max iter| G["HTML Sanitizer + Sandboxed Preview / Export"]
```

### Pipeline Stages
1. **Stage 1 — Content Planner (`content_planner`):** Analyzes the user prompt and uploaded PDFs/images to produce a structured JSON outline (`documentType`, `themeSuggestion`, `title`, `subtitle`, `sections`, `key_metrics`).
2. **Stage 2 — Multimodal Visual Renderer (`startup_pitch`):** Receives both the JSON outline and the original prompt + multimodal files (shared context ingestion) to generate self-contained HTML, Tailwind CSS (CDN), inline SVG illustrations/diagrams, 16:9 `aspect-video` snap-scroll slides, and keyboard/button navigation.
3. **Stage 3 — Autonomous Visual Critic & Self-Healing (`visual_critic` → `refine_html`):** Renders the generated HTML in headless Chromium via Playwright (`1280x720`) to detect horizontal/vertical `.slide` overflow, empty renders, and JS runtime errors—automatically triggering a targeted `refiner` pass (up to 2 iterations) when issues are found, and degrading gracefully if Chromium is not installed.

---

## Capability-Aware Multi-LLM Routing (`LLMRouter`)

Models are abstracted behind `BaseLLM` with explicit `LLMCapabilities(supports_images, supports_pdf)` and automatic sequential fallback:

| Priority | Provider / Model | Capabilities | Role |
| :--- | :--- | :--- | :--- |
| **Primary** | **Google Gemini** (`gemini-2.5-flash`) | Images + Native PDF | Multimodal planning & HTML rendering |
| **Fallback 1** | **Groq** (`llama-3.3-70b-versatile`) | Text (Vision-ready via flag) | Ultra-fast cloud fallback on quota/rate limits |
| **Fallback 2** | **Ollama** (`deepseek-coder:6.7b`) | Local Text / Vision-ready | Offline open-source coding fallback |
| **Fallback 3** | **Ollama** (`qwen2.5-coder:14b`) | Local Text / Vision-ready | Larger offline open-source coding fallback |

* **`FilePreprocessor`:** When falling back from Gemini to non-PDF models (Groq/Ollama), PDFs are automatically parsed via `pypdf` into text context instead of being silently dropped, and images are base64-encoded for vision-capable models (e.g., `qwen2.5vl`, `gemma3`).

---

## Security-By-Design

* **Server-Side Upload Validation:** Enforces `MAX_UPLOAD_FILES = 8`, `MAX_FILE_SIZE_BYTES = 10 MB`, `MAX_TOTAL_UPLOAD_BYTES = 25 MB`, `MAX_PROMPT_LENGTH = 5000`, and **magic-byte verification** via `filetype` (rejecting spoofed `Content-Type` headers with `HTTP 415`).
* **Prompt Injection & Template Safety:** Single-pass placeholder substitution (`render_prompt_template`) prevents placeholder collisions and wraps user prompts in `<user_prompt>` delimiters.
* **HTML Sanitization & Iframe Sandboxing:** Backend strips `<iframe>`, `<object>`, `<embed>`, `<form>`, and `javascript:`/`vbscript:` URIs; frontend renders previews inside `<iframe sandbox="allow-scripts">` (without `allow-same-origin`).
* **Playwright SSRF Protection:** Headless browser critic intercepts and aborts all `file://`, `localhost`, `127.0.0.1`, and private/link-local network requests.

---

## Tech Stack

* **Frontend:** Next.js `16.2.10` (App Router), React `19`, TypeScript `5`, Tailwind CSS `v4`, `shadcn`, `lucide-react`, `framer-motion`
* **Backend:** Python `3.12`, FastAPI, Uvicorn, Pydantic v2, LangGraph, Playwright, `filetype`, `pypdf`
* **LLM SDKs:** `google-genai`, `groq`, Ollama REST API

---

## Project Structure

```text
DesignOS/
├── backend/
│   ├── app/
│   │   ├── agents/          # DocumentAgent, LangGraph workflow, Playwright visual_critic
│   │   ├── api/v1/          # /api/v1/generate & /api/v1/health endpoints
│   │   ├── core/            # Settings, config, providers, DI dependencies
│   │   ├── prompts/         # content_planner.txt, startup_pitch.txt, refiner.txt
│   │   ├── schemas/         # Pydantic request/response models
│   │   ├── services/        # GenerationService, FilePreprocessor, HTML sanitizer, LLMRouter
│   │   └── legacy/          # Archived v0.1.0 5-agent DDOM prototype
│   ├── tests/               # Security validation, LLM router & workflow unit tests
│   └── requirements.txt
└── frontend/
    └── src/
        ├── app/             # Home (/) and sandboxed Live Preview (/preview)
        ├── components/      # Header, PromptInput (drag-and-drop), ResponseCard (Preview + HTML Export)
        └── services/        # API client (NEXT_PUBLIC_API_URL)
```

---

## Local Setup & Running

### 1. Backend (FastAPI)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Optional: enable the live Playwright visual critic
playwright install --only-shell chromium

# Configure environment variables
cp .env.example .env
# Add your GEMINI_API_KEY (and optional GROQ_API_KEY) to .env

uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

### 2. Frontend (Next.js)
```bash
cd frontend
npm install
# Optional: set NEXT_PUBLIC_API_URL=http://127.0.0.1:8001 in .env.local
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## Running Tests & Checks

```bash
# Backend unit tests
cd backend && source .venv/bin/activate
python -m unittest tests/test_security_validation.py tests/test_llm_router_and_workflow.py -v

# Frontend lint & production build
cd frontend
npm run lint
npm run build
```
