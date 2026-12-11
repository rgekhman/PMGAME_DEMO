
# Feature Specification: AI's Answer Panel

**Feature Branch**: `002-ai-answer-panel`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Port the AI's Answer panel into this demo repo. For the scenario currently selected (in any mode), provide a collapsible panel with three pieces of content: (1) the correct choice/answer for that scenario, (2) the dataset's own written explanation (the "why") for that answer, and (3) a live AI-generated conversational paraphrase of that same explanation, grounded strictly in the dataset's own facts so it cannot introduce claims the dataset doesn't already make. All three pieces must begin fetching as soon as a scenario is selected/loaded, in the background, regardless of whether the panel is expanded or collapsed -- so that when the player does expand it, the content (or as much of it as has finished loading) appears instantly instead of waiting on a new request. The panel stays collapsed by default. If the AI paraphrase is still loading when the panel is expanded, show a lightweight loading state for just that piece while the correct-answer and dataset-explanation pieces (which load independently) can still appear as soon as they're ready. This mirrors an already-shipped feature in the live (non-demo) version of this app, being ported into this lighter demo codebase for the first time."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reveal the correct answer and reasoning on demand (Priority: P1)

A player is looking at a scenario (in any of the app's modes) and wants to check the correct
answer and understand why it's correct, without it being shown automatically and spoiling their
own attempt.

**Why this priority**: this is the core value of the feature — a trustworthy, on-demand answer
reveal. Everything else (prefetching, the paraphrase) is about making this experience better, not
about whether it exists.

**Independent Test**: select a scenario, expand the panel, and confirm it shows the correct
choice/answer and the dataset's written explanation for it.

**Acceptance Scenarios**:

1. **Given** a scenario is selected and the panel is collapsed, **When** the player expands it,
   **Then** they see the correct choice/answer and the dataset's own explanation of why it's
   correct.
2. **Given** the panel has been expanded once for a scenario, **When** the player collapses and
   re-expands it (without changing scenario), **Then** the same content is shown without needing to
   reload.
3. **Given** the player switches to a different scenario, **When** they expand the panel for the
   new scenario, **Then** it shows that scenario's own correct answer and explanation, not the
   previous scenario's.

---

### User Story 2 - Get a conversational paraphrase of the reasoning (Priority: P2)

A player who read the dataset's explanation wants it restated in a more conversational, easier-to-
digest way, while trusting that the restatement doesn't introduce anything not already supported
by the scenario's own facts.

**Why this priority**: adds comprehension value on top of the core reveal, but the feature is
already useful without it (User Story 1 stands alone).

**Independent Test**: expand the panel for a scenario and confirm a third, distinct piece of
content appears: a conversational paraphrase of the same explanation, not introducing new claims.

**Acceptance Scenarios**:

1. **Given** the panel is expanded for a scenario, **When** the paraphrase has finished loading,
   **Then** it is shown as a third, separate piece of content alongside the correct answer and the
   dataset's explanation.
2. **Given** the paraphrase is being generated, **When** it restates the explanation, **Then** it
   does not state any fact, claim, or reasoning that isn't already present in the scenario's own
   correct-answer/explanation data.

---

### User Story 3 - Instant reveal thanks to background loading (Priority: P3)

A player who is still reading/answering a scenario doesn't want to wait when they eventually decide
to check the answer — they want it to feel instant at that point, even though generating the
conversational paraphrase takes a moment.

**Why this priority**: a performance/experience refinement of User Stories 1 and 2 — it changes how
fast and how smooth the reveal feels, not whether the content is correct or present.

**Independent Test**: select a scenario, wait briefly without expanding the panel, then expand it,
and confirm the correct answer and dataset explanation appear immediately (no visible loading
delay for those two), with the paraphrase either already present or shown as still loading.

**Acceptance Scenarios**:

1. **Given** a scenario has just been selected and the panel is still collapsed, **When** enough
   time passes for background loading to complete, **Then** expanding the panel afterward shows all
   three pieces of content immediately, with no loading delay.
2. **Given** a scenario was just selected and the panel is expanded right away, before background
   loading finishes, **When** the correct answer and dataset explanation become available, **Then**
   they appear as soon as each is ready, without waiting for the paraphrase.
3. **Given** the panel is expanded before the paraphrase has finished loading, **When** the
   paraphrase is still in progress, **Then** only the paraphrase section shows a lightweight loading
   indicator, while the correct answer and dataset explanation (if already loaded) are fully
   visible.
4. **Given** the player switches to a new scenario before a previous scenario's background loading
   finished, **When** that earlier loading eventually completes, **Then** its result is not shown
   for the new scenario — only content for the currently selected scenario is ever displayed.

### Edge Cases

- What happens if the AI paraphrase fails to generate (e.g., an error from the service producing
  it)? (The correct answer and dataset explanation still display normally; the paraphrase section
  shows a clear, non-alarming message that it's unavailable, rather than blocking or hiding the
  rest of the panel.)
- What happens if the player expands and immediately collapses the panel, then expands it again
  for the same scenario? (No new loading occurs — the already-fetched or in-flight content is
  reused.)
- What happens if the player rapidly switches between several scenarios? (Each scenario's content
  loads independently; only the currently selected scenario's content is ever rendered, even if
  earlier requests are still in flight or complete later.)
- What happens the very first time the app loads, before any scenario has been explicitly
  selected? (If a scenario is selected/displayed by default, its content begins loading
  immediately per the background-loading behavior; the panel itself still starts collapsed.)

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide a panel, associated with the currently selected scenario, that
  can be expanded or collapsed by the player.
- **FR-002**: The panel MUST start in a collapsed state by default whenever a scenario is first
  shown.
- **FR-003**: When expanded, the panel MUST show the scenario's correct choice/answer.
- **FR-004**: When expanded, the panel MUST show the dataset's own written explanation of why that
  answer is correct.
- **FR-005**: When expanded, the panel MUST show a conversational paraphrase of that explanation,
  as a distinct third piece of content.
- **FR-006**: The paraphrase MUST be grounded strictly in the scenario's own correct-answer and
  explanation data — it MUST NOT introduce facts, claims, or reasoning not already present in that
  data.
- **FR-007**: System MUST begin loading all three pieces of content (correct answer, dataset
  explanation, paraphrase) as soon as a scenario is selected, independent of whether the panel is
  expanded or collapsed.
- **FR-008**: The correct answer, dataset explanation, and paraphrase MUST each load
  independently of one another, so that a delay in one does not delay the display of the others.
- **FR-009**: If the player expands the panel before the paraphrase has finished loading, the
  system MUST show a lightweight loading indicator for the paraphrase section specifically, while
  still showing the correct answer and/or dataset explanation if those are already available.
- **FR-010**: Once content has been loaded for a given scenario, re-expanding the panel for that
  same scenario MUST NOT trigger a new load of already-available content.
- **FR-011**: System MUST ensure that only content for the currently selected scenario is ever
  displayed, even if a background load for a previously selected scenario completes after the
  player has moved on.
- **FR-012**: If the paraphrase fails to load, system MUST show a clear "unavailable" state for
  that section only, without blocking or hiding the correct answer or dataset explanation.
- **FR-013**: The panel and its behavior (collapsible, background-loading) MUST be available
  regardless of which of the app's play modes the player is currently in.

### Key Entities

- **Scenario Answer Data**: the correct choice/answer and the dataset's own explanation for a
  given scenario — pre-existing, static content already part of the scenario's data.
- **Paraphrase**: a generated, conversational restatement of a scenario's explanation, produced on
  demand per scenario and grounded strictly in that scenario's own Scenario Answer Data.
- **Panel Load State**: per-scenario tracking of whether each of the three content pieces is
  not-yet-requested, loading, loaded, or failed — used to avoid duplicate loads and to render the
  correct state for whichever piece the player is currently looking at.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: When a player expands the panel after the scenario has been visible for a few
  seconds, the correct answer and dataset explanation appear with no perceptible loading delay.
- **SC-002**: The conversational paraphrase never displays a claim absent from the scenario's own
  correct-answer/explanation content, verified by spot-checking generated paraphrases against
  their source scenario data.
- **SC-003**: Switching scenarios rapidly never results in the wrong scenario's answer or
  explanation being shown in the panel.
- **SC-004**: A paraphrase failure never prevents the player from seeing the correct answer and
  dataset explanation.

## Assumptions

- "Dataset's own explanation" refers to the existing `why` field already present in this project's
  scenario data; this spec does not introduce new explanation content, only a way to surface it.
- The paraphrase is generated by the same AI-grading provider already used elsewhere in this app
  (per the project's constitution: grounded, not inventing new facts), not a new or different
  service.
- "Collapsible panel" and "sidebar/inline" placement follow whatever existing per-scenario detail
  area this demo app already has; this spec does not mandate a specific page position, only the
  collapsed-by-default and background-loading behavior.
- This feature applies to the correct-answer reveal associated with a single selected scenario; it
  does not cover team-vs-team scoring or leaderboard display, which are separate, already-tracked
  features.
