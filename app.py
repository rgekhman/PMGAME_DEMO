"""
PM Scenario Game - FastAPI backend.

Serves PM scenarios drawn from a PMP-style question bank. Two ways to play:

1. Quiz Mode - pick one of 4 options. Scored instantly, deterministically,
   no LLM involved. Returns the rationale/concept/reference/exam tip.

2. Open-Response Mode - type or speak a free-form answer. Sent to an Azure
   OpenAI chat deployment alongside the scenario's real correct answer,
   rationale, and concept (not a generic rubric), so grading is grounded in
   the actual best-practice answer rather than vibes.

Requires an Azure OpenAI deployment (set via env vars below). Configure:
    AZURE_OPENAI_ENDPOINT    e.g. https://pm-scenario-trainer-resource.openai.azure.com
    AZURE_OPENAI_API_KEY     from the Foundry project / deployment page
    AZURE_OPENAI_DEPLOYMENT  the deployment name you chose (e.g. pm-trainer-chat)
    AZURE_OPENAI_API_VERSION the api-version shown in the deployment's "Code" sample
                             (defaults below to a recent GA version - override if
                             Azure's sample code for your deployment shows a
                             different one, e.g. a dated preview version)
"""
import json
import os
import re
from pathlib import Path
from typing import List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

try:
    from dotenv import load_dotenv

    load_dotenv()  # loads a .env file in this directory, if present
except ImportError:
    pass  # python-dotenv not installed; env vars must be set some other way

BASE_DIR = Path(__file__).parent
SCENARIOS_PATH = BASE_DIR / "scenarios.json"

AZURE_OPENAI_ENDPOINT = os.environ.get("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
AZURE_OPENAI_API_KEY = os.environ.get("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_DEPLOYMENT = os.environ.get("AZURE_OPENAI_DEPLOYMENT", "pm-trainer-chat")
AZURE_OPENAI_API_VERSION = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21")
# gpt-5-mini and other reasoning models spend extra hidden "thinking" tokens before
# answering; for a straightforward grading task that's wasted latency. Lowering this
# to "minimal" or "low" speeds up responses a lot. Empty string = don't send it at all
# (useful for non-reasoning models, which reject this parameter).
AZURE_OPENAI_REASONING_EFFORT = os.environ.get("AZURE_OPENAI_REASONING_EFFORT", "low")

app = FastAPI(title="PM Scenario Game")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_scenarios() -> dict:
    with open(SCENARIOS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def find_scenario(data: dict, scenario_id: str) -> Optional[dict]:
    return next((s for s in data["scenarios"] if s["id"] == scenario_id), None)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class ScoreRequest(BaseModel):
    scenario_id: str
    response_text: str


class DimensionScore(BaseModel):
    key: str
    label: str
    score: int
    comment: str


class ScoreResult(BaseModel):
    scenario_id: str
    overall_score: float
    dimensions: List[DimensionScore]
    strengths: List[str]
    improvements: List[str]
    correct_answer: str
    concept: str
    reference: str
    exam_tip: str


class QuizSubmitRequest(BaseModel):
    scenario_id: str
    selected_index: int


class QuizResult(BaseModel):
    scenario_id: str
    correct: bool
    selected_index: int
    correct_index: int
    correct_answer: str
    why: str
    concept: str
    reference: str
    exam_tip: str


# ---------------------------------------------------------------------------
# Open-response grading (Azure OpenAI)
# ---------------------------------------------------------------------------
GRADING_SYSTEM_PROMPT_NORMAL = """You are grading a product/project management scenario response against a known
best-practice answer (do not reveal the best-practice answer verbatim in your
comments - compare the candidate's reasoning to it).

Write every text value in the JSON output (comment, strengths, improvements)
in English, in a clear, professional, encouraging tone.

Return ONLY a JSON object, no markdown fences, no extra commentary."""


PARAPHRASE_SYSTEM_PROMPT = """You are a warm, knowledgeable PM mentor helping a PMP exam learner understand
why an answer is correct. You will be given the scenario, the correct answer,
the official "why" explanation, and the underlying concept.

Rephrase that same information in your own natural, conversational voice, as
if you were explaining it out loud to someone studying with you - 2 to 3
sentences, plain English, no bullet points, no markdown.

Do NOT introduce any new facts, criteria, numbers, or claims beyond what is
given to you. This is a paraphrase, not new analysis - stay strictly grounded
in the provided "why" and "concept" text.

Return ONLY a JSON object of the shape {"paraphrase": "<your 2-3 sentence paraphrase>"},
no markdown fences, no extra commentary."""


def build_paraphrase_user_message(scenario: dict) -> str:
    return f"""SCENARIO:
{scenario["prompt"]}

CORRECT ANSWER: {scenario["correct_answer"]}
WHY THIS IS CORRECT: {scenario["why"]}
UNDERLYING CONCEPT: {scenario["concept"]}

Paraphrase the "why this is correct" and "underlying concept" above in a
natural, conversational 2-3 sentence explanation, grounded strictly in the
facts given - no new claims.

Return JSON in exactly this shape:
{{"paraphrase": "<your 2-3 sentence paraphrase>"}}
"""


def build_grading_user_message(scenario: dict, rubric_dimensions: list, response_text: str) -> str:
    dims_block = "\n".join(
        f'- {d["key"]} ("{d["label"]}"): {d["description"]}' for d in rubric_dimensions
    )
    dim_keys = ", ".join(f'"{d["key"]}"' for d in rubric_dimensions)

    return f"""SCENARIO:
{scenario["prompt"]}

BEST-PRACTICE ANSWER (ground truth, for your reference only): {scenario["correct_answer"]}
WHY THIS IS CORRECT: {scenario["why"]}
UNDERLYING CONCEPT: {scenario["concept"]}

RUBRIC DIMENSIONS TO SCORE (1-5, where 1 = missing/poor, 5 = excellent):
{dims_block}

CANDIDATE RESPONSE:
\"\"\"{response_text}\"\"\"

Score the candidate response on each dimension above, judging it against the
best-practice answer and the underlying concept. Be specific and reference what
the candidate actually said. Do not invent claims the candidate didn't make. If
the response is very short, off-topic, or contradicts the best-practice answer,
score honestly low rather than being generous.

Return JSON in exactly this shape (comment/strengths/improvements text must be in English):
{{
  "dimensions": [
    {{"key": "<one of: {dim_keys}>", "score": <1-5 integer>, "comment": "<1-2 sentence specific comment>"}}
  ],
  "strengths": ["<short bullet>", "..."],
  "improvements": ["<short, actionable bullet>", "..."]
}}
"""


def extract_json(text: str) -> dict:
    """Best-effort extraction of a JSON object from an LLM response."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text.strip())
    text = re.sub(r"```$", "", text.strip())
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group(0))
    raise ValueError("Could not parse JSON from model output")


async def call_azure_openai(system_prompt: str, user_message: str) -> str:
    if not AZURE_OPENAI_ENDPOINT or not AZURE_OPENAI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail=(
                "Azure OpenAI is not configured. Set AZURE_OPENAI_ENDPOINT, "
                "AZURE_OPENAI_API_KEY, and AZURE_OPENAI_DEPLOYMENT as environment "
                "variables (see the top of app.py for details)."
            ),
        )

    url = (
        f"{AZURE_OPENAI_ENDPOINT}/openai/deployments/{AZURE_OPENAI_DEPLOYMENT}"
        f"/chat/completions?api-version={AZURE_OPENAI_API_VERSION}"
    )
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "response_format": {"type": "json_object"},
    }
    if AZURE_OPENAI_REASONING_EFFORT:
        payload["reasoning_effort"] = AZURE_OPENAI_REASONING_EFFORT
    headers = {"api-key": AZURE_OPENAI_API_KEY, "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code == 400 and "reasoning_effort" in resp.text:
                # This deployment doesn't support the parameter (e.g. a non-reasoning
                # model) - retry once without it rather than failing the request.
                payload.pop("reasoning_effort", None)
                resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
        except httpx.ConnectError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Could not reach Azure OpenAI at {AZURE_OPENAI_ENDPOINT}.",
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise HTTPException(
                status_code=502,
                detail=(
                    f"Azure OpenAI returned an error ({exc.response.status_code}): "
                    f"{exc.response.text[:500]}"
                ),
            ) from exc
    data = resp.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise HTTPException(
            status_code=502, detail=f"Unexpected Azure OpenAI response shape: {data}"
        ) from exc


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/")
def index():
    return FileResponse(BASE_DIR / "templates" / "index.html")


@app.get("/favicon.ico")
def favicon():
    # Served at the root path directly (not under /static) because browsers
    # request /favicon.ico by default, regardless of the <link> tag in
    # index.html's <head>.
    return FileResponse(BASE_DIR / "static" / "favicon.ico")


@app.get("/api/categories")
def get_categories():
    data = load_scenarios()
    return data.get("categories", [])


@app.get("/api/scenarios")
def get_scenarios(category: Optional[str] = None):
    data = load_scenarios()
    scenarios = data["scenarios"]
    if category:
        scenarios = [s for s in scenarios if s["category"] == category]
    # Don't ship the answer/options' correct index to the client for open-response
    # mode browsing, but quiz mode needs options - include them, just not the
    # grading-only fields (why/concept/reference/exam_tip/correct_answer_index).
    return [
        {
            "id": s["id"],
            "category": s["category"],
            "topic": s["topic"],
            "title": s["title"],
            "prompt": s["prompt"],
            "options": s["options"],
        }
        for s in scenarios
    ]


@app.get("/api/scenarios/{scenario_id}/answer")
def get_scenario_answer(scenario_id: str):
    """The scenario's ground-truth answer, on demand only - used by the
    collapsible 'AI's Answer' reveal panel. Deliberately not included in
    /api/scenarios so it can't be seen before the user chooses to reveal it."""
    data = load_scenarios()
    scenario = find_scenario(data, scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Unknown scenario_id")
    return {
        "scenario_id": scenario_id,
        "correct_answer_index": scenario["correct_answer_index"],
        "correct_answer": scenario["correct_answer"],
        "why": scenario["why"],
        "concept": scenario["concept"],
        "reference": scenario["reference"],
        "exam_tip": scenario["exam_tip"],
    }


@app.get("/api/scenarios/{scenario_id}/paraphrase")
async def get_scenario_paraphrase(scenario_id: str):
    """A natural-language AI paraphrase of the scenario's 'why'/'concept', for
    the third section of the 'AI's Answer' reveal panel. This is a live LLM
    call (unlike /answer, which is static dataset content), grounded strictly
    in the scenario's existing facts so it can't drift from the correct
    PMP rationale - it rephrases, it doesn't invent."""
    data = load_scenarios()
    scenario = find_scenario(data, scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Unknown scenario_id")

    user_message = build_paraphrase_user_message(scenario)
    raw = await call_azure_openai(PARAPHRASE_SYSTEM_PROMPT, user_message)
    try:
        parsed = extract_json(raw)
        paraphrase = str(parsed["paraphrase"]).strip()
    except (ValueError, KeyError) as exc:
        raise HTTPException(
            status_code=502, detail=f"Could not parse paraphrase from model output"
        ) from exc

    return {"scenario_id": scenario_id, "paraphrase": paraphrase}


@app.post("/api/quiz/submit", response_model=QuizResult)
def submit_quiz(req: QuizSubmitRequest):
    data = load_scenarios()
    scenario = find_scenario(data, req.scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Unknown scenario_id")

    correct_index = scenario["correct_answer_index"]
    correct = req.selected_index == correct_index

    return QuizResult(
        scenario_id=req.scenario_id,
        correct=correct,
        selected_index=req.selected_index,
        correct_index=correct_index,
        correct_answer=scenario["correct_answer"],
        why=scenario["why"],
        concept=scenario["concept"],
        reference=scenario["reference"],
        exam_tip=scenario["exam_tip"],
    )


@app.post("/api/score", response_model=ScoreResult)
async def score_response(req: ScoreRequest):
    data = load_scenarios()
    scenario = find_scenario(data, req.scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Unknown scenario_id")

    if not req.response_text or not req.response_text.strip():
        raise HTTPException(status_code=400, detail="response_text is empty")

    rubric_dimensions = data["rubric_dimensions"]
    user_message = build_grading_user_message(scenario, rubric_dimensions, req.response_text)
    raw = await call_azure_openai(GRADING_SYSTEM_PROMPT_NORMAL, user_message)

    try:
        parsed = extract_json(raw)
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Model did not return parseable JSON. Raw output: {raw[:500]}",
        ) from exc

    label_by_key = {d["key"]: d["label"] for d in rubric_dimensions}
    dims_out = []
    for d in parsed.get("dimensions", []):
        key = d.get("key")
        if key not in label_by_key:
            continue
        score = d.get("score", 0)
        try:
            score = int(score)
        except (TypeError, ValueError):
            score = 0
        score = max(1, min(5, score)) if score else 0
        dims_out.append(
            DimensionScore(
                key=key,
                label=label_by_key[key],
                score=score,
                comment=d.get("comment", ""),
            )
        )

    overall = round(sum(d.score for d in dims_out) / len(dims_out), 2) if dims_out else 0.0

    return ScoreResult(
        scenario_id=req.scenario_id,
        overall_score=overall,
        dimensions=dims_out,
        strengths=parsed.get("strengths", []),
        improvements=parsed.get("improvements", []),
        correct_answer=scenario["correct_answer"],
        concept=scenario["concept"],
        reference=scenario["reference"],
        exam_tip=scenario["exam_tip"],
    )


static_dir = BASE_DIR / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


if __name__ == "__main__":
    import uvicorn

    # reload=True is handy for local dev but must be off in a container/production,
    # since the reloader spawns a child process and fights with Azure's health probes.
    reload_enabled = os.environ.get("APP_RELOAD", "false").lower() == "true"
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=reload_enabled)
