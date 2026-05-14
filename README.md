# JobWinner

JobWinner is a resume-to-job optimization MVP:

- Accept resume text and job description text
- Support PDF upload and text extraction
- Support URL-based JD fetching and LLM extraction
- Analyze strengths/gaps/suggestions with multiple LLM providers
- Generate realistic gap-closing project plans with technical details
- Seamlessly merge generated project experience into a rewritten resume text

Supported providers:

- OpenAI
- Anthropic
- DeepSeek
- Kimi (Moonshot)
- Gemini

## Project Structure

```text
JobWinner/
  backend/
    app/
    tests/
    requirements.txt
  frontend/
    templates/
    static/
  .env.example
```

## Multi-Agent Workflow (Refactored)

The backend now includes a formal multi-agent workflow spec under `backend/app/workflows`:

- `Gap Analysis Agent` -> outputs sectioned `Gap report` text
- `Project Planning Agent` -> outputs sectioned `Pro report` text
- Branch split after `Pro report`:
- Branch A: `Coding Agent` (reserved path only, not implemented)
- Branch B: `Repo Agent` -> outputs sectioned `Repo report` text
- Branch B Phase 2: `Final Writing Agent` -> outputs final resume text + HTML

Key design guarantees:

- Structured sectioned plain-text outputs with stable headings
- Strict role isolation by node
- Strict information isolation in the Final Writing Agent
- Runtime-exposed workflow spec via API

## Quick Start (Windows PowerShell)

1. Install dependencies

```powershell
cd E:\BufferingArea\WorkingArea\JobWinner\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Configure environment variables

```powershell
cd E:\BufferingArea\WorkingArea\JobWinner
Copy-Item .env.example .env
```

Edit `.env` and set at least one provider key.

Example (Gemini only):

```env
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
DEEPSEEK_API_KEY=
KIMI_API_KEY=
GEMINI_API_KEY=your_gemini_api_key

GEMINI_MODEL=gemini-2.5-flash
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
```

3. Start service

```powershell
cd E:\BufferingArea\WorkingArea\JobWinner\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8010
```

Open:

- UI: `http://127.0.0.1:8010`
- API docs: `http://127.0.0.1:8010/docs`

## API Endpoints

- `GET /api/providers`
- `GET /api/provider-catalog`
- `GET /api/workflow-spec`
- `POST /api/run-workflow`

Primary workflow endpoint:

- `POST /api/run-workflow` (Gap -> Pro -> Repo -> Final)

Utility endpoints:

- `POST /api/extract-jd-from-url`
- `POST /api/extract-pdf-text`

## Test

```powershell
cd E:\BufferingArea\WorkingArea\JobWinner\backend
python -m pytest tests -q
```
## Visual Configuration

In the web UI, you can now configure:

- Provider (single-select)
- Model (dropdown loaded from `/api/provider-catalog`)
- Final resume output language (`English` or `Chinese`)

The provider hint box in UI shows exactly which `.env` keys to edit for API key/model/base URL.
