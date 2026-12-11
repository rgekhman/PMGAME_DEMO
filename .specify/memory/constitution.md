<!--
Sync Impact Report
- Version change: (none) → 1.0.0
- Modified principles: n/a (initial ratification)
- Added sections: Core Principles (I-V), Technology Constraints, Development Workflow, Governance
- Removed sections: none
- Templates requiring updates: none pending (plan/spec/tasks templates are generic and already
  consistent with these principles)
- Follow-up TODOs: RATIFICATION_DATE set to the date of this amendment, since no earlier
  constitution existed for this repo to backdate from.
-->

# PM Scenario Trainer (Demo) Constitution

## Core Principles

### I. Grounded Grading, Never Invented
Every AI-graded or AI-paraphrased response MUST be grounded in the scenario's own
`correct_answer` / `why` / `concept` / `reference` fields from `scenarios.json`. The model is
judging or restating a known-correct answer, not inventing new claims or grading against a
generic rubric. Any new AI-backed feature (grading, paraphrasing, hinting, etc.) MUST pass the
scenario's ground-truth fields into the prompt and MUST NOT ask the model to generate facts the
dataset doesn't already contain.

**Rationale**: the trainer's credibility as a study tool depends entirely on its answers being
traceable to the question bank, not to the model's own (possibly wrong) judgment.

### II. Client-Side State, No Backend Database
Game state — solo progress, team rosters, round scores — MUST live in the browser
(`localStorage`), not a server-side database. The backend stays stateless aside from the
in-memory question bank loaded from `scenarios.json`. A feature that needs state to persist
across devices or outlive `localStorage` MUST be raised as an explicit, separate decision before
being built — it is a deliberate architectural change, not an assumed default.

**Rationale**: this is a lightweight demo deployed without provisioning or operating a database;
simplicity and zero persistence infrastructure are a feature, not a gap.

### III. Deliberate, Explained Scoring Methods
Any new scoring or aggregation method (averaging, ranking, leaderboards, skill tracking) MUST be
chosen deliberately and justified against the alternatives it rejects (e.g., sum vs. mean vs.
last-N vs. best-of), matching the standard already set by EWMA-for-solo-skill vs.
plain-mean-for-team-competition. The reasoning MUST be written down — in the README and, where
the method affects what players see, in an in-app explainer panel — not left implicit in code.

**Rationale**: scoring methods look arbitrary unless their trade-offs are stated; past confusion
("why average?") showed users will ask, so the answer belongs in the product, not just in a
commit message.

### IV. Scope Discipline
Implement exactly what is asked, nothing more. Possible improvements or adjacent features are
mentioned as suggestions, never built unprompted. When a request is ambiguous between a simple
and an elaborate interpretation, ask before picking the more elaborate one. Incidental
refactoring alongside a requested change MUST be minimized and called out if it happens.

**Rationale**: this codebase is actively steered feature-by-feature by its owner; unrequested
scope creep has been explicitly flagged as unwanted in this project before.

### V. Verify Before Shipping
Before a change is considered done, it MUST be verified, not just written: Python changes via
`python3 -c "import ast; ast.parse(...)"` (or equivalent), extracted JavaScript via `node --check`,
and — for behavior changes — a local run (`uvicorn` + `curl`, or the demo's own `python app.py`)
exercising the changed endpoint or UI path. Spec Kit tasks for this project MUST include an
explicit verification task, not assume tests alone cover it.

**Rationale**: this is a single-maintainer project without CI; manual verification before
delivery is the only quality gate that exists.

## Technology Constraints

- Backend: FastAPI (Python), single `app.py`. Azure OpenAI Chat Completions REST API for any
  model-graded or model-generated content (grading, paraphrasing). No RAG, no vector database, no
  embeddings — the question bank is small enough to inject directly into prompts.
- Frontend: a single server-rendered template (`templates/index.html`) with vanilla JS — no
  frontend build step, no framework. New UI MUST fit this pattern unless a framework migration is
  explicitly requested and scoped as its own feature.
- Data: `scenarios.json` is the single source of truth for scenario content; `build_scenarios.py`
  is the one-off transform from a raw source file. New scenario fields go through this pipeline,
  not hand-edited into `scenarios.json` directly.
- Config: Azure OpenAI credentials and tuning (`AZURE_OPENAI_ENDPOINT`, `_API_KEY`,
  `_DEPLOYMENT`, `_API_VERSION`, `_REASONING_EFFORT`) are environment variables, never
  hardcoded or committed. Missing credentials MUST degrade gracefully (Quiz Mode keeps working;
  AI-dependent endpoints return a clear config error) rather than crashing the app.

## Development Workflow

- Each feature ported from the live (non-demo) app or built new goes through
  `/speckit-specify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`, one feature at
  a time, rather than batching unrelated features into one spec.
- A spec MUST state which of the three play modes (Quiz / Open-Response / Team Game) it affects,
  and whether it changes client-side state shape (`localStorage` keys) in a way that breaks
  existing saved state.
- README.md MUST be updated in the same change whenever a spec adds or changes a user-facing
  feature or API endpoint — it is the project's living description of current behavior, not a
  historical log.

## Governance

This constitution supersedes ad-hoc practice for this repository. Amendments are made via
`/speckit-constitution`, require a stated rationale, and bump the version per semantic
versioning: MAJOR for incompatible governance/principle removals or redefinitions, MINOR for a
new or materially expanded principle/section, PATCH for wording/clarification fixes. Every
`/speckit-plan` run MUST verify its plan against these principles before proceeding to
`/speckit-tasks`; unresolved conflicts are a planning blocker, not a note to revisit later.

**Version**: 1.0.0 | **Ratified**: 2026-12-10 | **Last Amended**: 2026-12-10
