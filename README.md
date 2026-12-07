# PM Scenario Trainer (Demo)

AI-graded PM scenario trainer — a FastAPI app that quizzes PMP-style scenarios and
scores open-ended responses via Azure OpenAI.

Built from a 224-question PMP-style scenario bank spanning 10 domains (People,
Process, Business Environment, Tools & Techniques, Risk, Finance, Diagnose, Plan &
Align, Execute & Adapt, Deliver & Sustain). Two ways to play:

1. **Quiz Mode** — pick one of 4 options. Scored instantly and deterministically
   (pure answer-key lookup, no LLM call) — shows the rationale, underlying concept,
   PMBOK reference, and an exam tip.
2. **Open-Response Mode** — type or speak a free-form answer to the same scenario.
   An Azure OpenAI chat deployment grades it against the *actual* best-practice
   answer and rationale for that scenario (not a generic rubric), across 4
   dimensions: correctness, reasoning/concept, completeness, communication.

No RAG, no vector DB, no embeddings — the question bank is a JSON file injected
directly into the grading prompt. That's all this size/shape of content needs.

## How it works

- **`scenarios.json`** — the transformed question bank: 224 scenarios across 10
  categories, each with the question, 4 options, the correct index, the rationale
  (`why`), the underlying PM `concept`, a PMBOK/Standard `reference`, and an
  `exam_tip`.
- **`build_scenarios.py`** — one-off transform script that converts a raw
  question-bank JSON file into `scenarios.json`. Re-run it against a new/bigger
  source file to regenerate the bank.
- **`app.py`** (FastAPI):
  - `GET /api/categories` — categories for the filter dropdown
  - `GET /api/scenarios?category=...` — scenario list for the selected category, or all
  - `POST /api/quiz/submit` — instant correct/incorrect + rationale/concept/reference/exam tip, no LLM call
  - `POST /api/score` — calls an Azure OpenAI deployment with a prompt grounded in
    the scenario's real correct answer and rationale, and returns per-dimension
    scores (1-5) plus strengths/improvements
- **`templates/index.html`** — single page, no build step. Category filter,
  scenario picker, a Quiz/Open-Response mode toggle, and voice input via the
  browser's built-in Web Speech API (Chrome/Edge).

## Setup

1. Deploy a chat model in [Azure AI Foundry](https://ai.azure.com) (Model Catalog
   → pick a non-deprecated model, e.g. `gpt-5-mini` → Deploy). Note the deployment
   name, the project's Azure OpenAI endpoint, and an API key. Quiz Mode works with
   none of this configured — only Open-Response Mode needs it.

2. Set these as environment variables:
   ```bash
   export AZURE_OPENAI_ENDPOINT="https://<your-resource>.openai.azure.com"
   export AZURE_OPENAI_API_KEY="<your-key>"
   export AZURE_OPENAI_DEPLOYMENT="<your-deployment-name>"
   export AZURE_OPENAI_API_VERSION="2024-10-21"  # override if Azure's sample shows a different version
   ```

3. Install dependencies (ideally in a venv) and run:
   ```bash
   pip install -r requirements.txt
   python app.py
   # or: uvicorn app:app --reload
   ```

4. Open http://localhost:8000

If the Azure OpenAI environment variables are missing, `/api/score` returns a
clear configuration error rather than failing silently — Quiz Mode is unaffected
either way.

## Notes

- Grading is grounded in the scenario's real `correct_answer` / `why` / `concept`
  fields, so the model is judging "does this response align with the known-correct
  approach and reasoning," not vibes against a vague rubric.
- The backend requests native JSON mode (`response_format: {"type": "json_object"}`)
  and still has a fallback regex extractor in case a model wraps its JSON in
  commentary or code fences.
- A local-only variant (same app, graded by a local Ollama model instead of Azure
  OpenAI — no cloud dependency) exists in the source project; this demo tracks the
  Azure-deployed version.
