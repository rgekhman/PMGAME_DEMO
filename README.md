# PM Scenario Trainer (Demo)

AI-graded PM scenario trainer — a FastAPI app that quizzes PMP-style scenarios,
scores open-ended responses via Azure OpenAI, and runs a live multi-team
competition mode for groups.

Built from a 224-question PMP-style scenario bank spanning 10 domains (People,
Process, Business Environment, Tools & Techniques, Risk, Finance, Diagnose, Plan &
Align, Execute & Adapt, Deliver & Sustain). Three ways to play:

1. **Quiz Mode** — pick one of 4 options. Scored instantly and deterministically
   (pure answer-key lookup, no LLM call) — shows the rationale, underlying concept,
   PMBOK reference, and an exam tip.
2. **Open-Response Mode** — type or speak (via the browser's Web Speech API) a
   free-form answer to the same scenario. An Azure OpenAI chat deployment grades
   it against the *actual* best-practice answer and rationale for that scenario
   (not a generic rubric), across 4 dimensions: correctness, reasoning/concept,
   completeness, communication.
3. **Team Game Mode** — a live, judge-run competition for groups. The same
   scenario is posed to several teams; a judge types or dictates each team's
   verbal answer, the model scores it on the same 4 dimensions, and a
   leaderboard ranks teams across rounds.

Every scenario also has a collapsible **"AI's Answer"** panel — the correct
choice, the dataset's explanation, and a live AI-generated conversational
paraphrase of that explanation (grounded strictly in the same facts, so it
can't invent new claims). All three pieces are pre-fetched in the background
as soon as a scenario loads, so the panel opens instantly instead of waiting
on a model call.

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
  - `GET /api/scenarios?category=...` — scenario list for the selected category,
    or all (deliberately excludes answer fields so the UI can't leak them)
  - `GET /api/scenarios/{id}/answer` — the ground-truth answer/explanation, for
    the "AI's Answer" reveal panel
  - `GET /api/scenarios/{id}/paraphrase` — a live LLM-generated paraphrase of
    that explanation, grounded strictly in the same facts
  - `POST /api/quiz/submit` — instant correct/incorrect + rationale/concept/reference/exam tip, no LLM call
  - `POST /api/score` — calls an Azure OpenAI deployment with a prompt grounded in
    the scenario's real correct answer and rationale, and returns per-dimension
    scores (1-5) plus strengths/improvements. Used by both Open-Response Mode
    and Team Game Mode.
- **`templates/index.html`** — single page, no build step. Category filter,
  scenario picker, a Quiz / Open-Response / Team Game mode toggle, voice input
  via the browser's built-in Web Speech API (Chrome/Edge) on both the
  Open-Response and Team Game answer boxes, and a sidebar (Leaderboard / Team
  roster / Scoring Method explainer / solo progress tracker) alongside the
  main panel.

### Two deliberately different averaging methods

- **Solo "Your Progress" tracker** (Quiz/Open-Response modes): an
  exponentially-weighted moving average (EWMA, α=0.3) per category, stored in
  `localStorage`. Recency-weighted on purpose — it reflects current skill
  level, not a flat lifetime average.
- **Team Game leaderboard**: a plain, equally-weighted arithmetic mean of each
  team's overall score across every round they've played. Chosen deliberately
  over summing (which would reward playing more rounds, not scoring well),
  last-round-only (too noisy), or best-round-only (hides inconsistency) — a
  fair live competition needs every round to count the same. The in-app
  "Scoring Method" panel explains this reasoning to players.

No backend database anywhere — all game state (solo progress, team roster,
round scores) lives client-side in `localStorage`.

## Setup

1. Deploy a chat model in [Azure AI Foundry](https://ai.azure.com) (Model Catalog
   → pick a non-deprecated model, e.g. `gpt-5-mini` → Deploy). Note the deployment
   name, the project's Azure OpenAI endpoint, and an API key. Quiz Mode works with
   none of this configured — only Open-Response Mode, Team Game Mode, and the AI
   paraphrase need it.

2. Set these as environment variables:
   ```bash
   export AZURE_OPENAI_ENDPOINT="https://<your-resource>.openai.azure.com"
   export AZURE_OPENAI_API_KEY="<your-key>"
   export AZURE_OPENAI_DEPLOYMENT="<your-deployment-name>"
   export AZURE_OPENAI_API_VERSION="2024-10-21"  # override if Azure's sample shows a different version
   export AZURE_OPENAI_REASONING_EFFORT="low"    # optional; tunes latency for reasoning models (see below)
   ```

3. Install dependencies (ideally in a venv) and run:
   ```bash
   pip install -r requirements.txt
   python app.py
   # or: uvicorn app:app --reload
   ```

4. Open http://localhost:8000

If the Azure OpenAI environment variables are missing, `/api/score` (and the
paraphrase endpoint) return a clear configuration error rather than failing
silently — Quiz Mode is unaffected either way.

## Notes

- Grading is grounded in the scenario's real `correct_answer` / `why` / `concept`
  fields, so the model is judging "does this response align with the known-correct
  approach and reasoning," not vibes against a vague rubric.
- The backend requests native JSON mode (`response_format: {"type": "json_object"}`)
  and still has a fallback regex extractor in case a model wraps its JSON in
  commentary or code fences.
- `AZURE_OPENAI_REASONING_EFFORT` controls how much internal "thinking" a
  reasoning model (like `gpt-5-mini`) does before answering. Lower values
  (`minimal`, `low`) respond faster and are plenty for this grading task;
  higher values (`medium`, `high`) are slower but may reason more carefully.
  Set to an empty string to omit the parameter entirely for non-reasoning
  models that reject it — the app also auto-retries without it if a
  deployment rejects it anyway.
- A local-only variant (same app, graded by a local Ollama model instead of Azure
  OpenAI — no cloud dependency) exists in the source project; this demo tracks the
  Azure-deployed version.
