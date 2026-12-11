# Feature Specification: Solo Progress Tracking

**Feature Branch**: `001-solo-progress-tracking`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Port Solo Progress Tracking into this demo repo: a per-category skill tracker for Quiz Mode and Open-Response Mode. After each scored answer (quiz submit or open-response score), update a per-category exponentially-weighted moving average (EWMA, alpha=0.3) of the player's score in that category, stored client-side in localStorage (no backend persistence). Show it in a "Your Progress" panel in the sidebar: one row per category the player has attempted, with their current EWMA score, updating live as they play. The panel must only be visible in Quiz Mode and Open-Response Mode, not in Team Game Mode (team competition has its own separate leaderboard, which is a different, not-yet-ported feature). Include a reset control to clear the stored progress. This mirrors an already-shipped feature in the live (non-demo) version of this app, being ported into this lighter demo codebase for the first time."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See skill level build up per category while practicing (Priority: P1)

A player works through scenarios in Quiz Mode and/or Open-Response Mode across several PM
categories (People, Process, Risk, etc.). As they answer, they want a running sense of which
categories they're strong in and which need more work, without having to remember or tally scores
themselves.

**Why this priority**: this is the entire point of the feature — without it, nothing else here has
value. It must work standalone before anything else is added.

**Independent Test**: answer several scenarios across 2+ categories in Quiz Mode, then in
Open-Response Mode, and confirm the "Your Progress" panel shows one row per attempted category
with a score that updates after each answer.

**Acceptance Scenarios**:

1. **Given** a category has never been attempted, **When** the player answers their first scenario
   in that category (quiz or open-response), **Then** a new row for that category appears in "Your
   Progress" showing a score derived from that single answer.
2. **Given** a category already has a tracked score, **When** the player answers another scenario
   in that category, **Then** the row's score updates to a recency-weighted blend of the previous
   score and the new one — weighted so the new result moves the average but does not fully replace
   it.
3. **Given** the player has attempted scenarios in multiple categories, **When** they view "Your
   Progress", **Then** every attempted category has its own independent row and score, unaffected
   by activity in other categories.

---

### User Story 2 - Progress persists across visits (Priority: P2)

A player closes the browser tab or reloads the page mid-session and expects their tracked progress
to still be there when they come back, without needing an account or sign-in.

**Why this priority**: practice over multiple sittings is the realistic use case; a tracker that
resets on reload is not meaningfully more useful than no tracker.

**Independent Test**: build up progress in one or more categories, reload the page (or close and
reopen the browser tab), and confirm "Your Progress" still shows the same rows and scores.

**Acceptance Scenarios**:

1. **Given** the player has tracked progress in at least one category, **When** they reload the
   page, **Then** "Your Progress" shows the same categories and scores as before the reload.
2. **Given** the player opens the app in a different browser or a private/incognito window,
   **When** they view "Your Progress", **Then** it shows no prior progress (progress is local to
   the browser that earned it, not tied to an account).

---

### User Story 3 - Reset tracked progress intentionally (Priority: P3)

A player wants to start fresh — e.g., to re-baseline after a study break, or before handing the
device to someone else — without resetting anything else about the app (their mode, the loaded
scenarios, or any in-progress team game).

**Why this priority**: a correction/control mechanism, needed for the feature to be trustworthy and
usable long-term, but the tracker is useful without it on day one.

**Independent Test**: build up progress in multiple categories, use the reset control, and confirm
all rows disappear (or the panel returns to its empty state) while the rest of the app is
unaffected.

**Acceptance Scenarios**:

1. **Given** the player has tracked progress, **When** they use the reset control, **Then** all
   categories and scores are cleared and the panel returns to its no-progress-yet state.
2. **Given** the player resets their progress, **When** they next answer a scenario, **Then**
   tracking starts over from that answer, exactly as if the category had never been attempted.

### Edge Cases

- What happens the very first time a player answers a scenario in a brand-new category? (A row
  appears immediately using that single score — there is no "insufficient data" state.)
- What happens if the player switches to Team Game Mode mid-session? ("Your Progress" is hidden
  while in Team Game Mode, per the existing mode-visibility rule already used for other
  mode-specific panels; it reappears unchanged when they switch back to Quiz or Open-Response
  Mode.)
- What happens if stored progress data is missing, corrupted, or from an incompatible older format
  when the page loads? (The panel treats it as no progress yet, rather than erroring or crashing
  the page.)
- What happens if the player answers the same scenario twice in a row? (Each scored answer counts
  as a new data point toward that category's running score, regardless of whether the same
  scenario was seen before.)

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST track a running score per PM category, independently for each category
  the player has attempted.
- **FR-002**: System MUST update a category's tracked score after every scored answer in that
  category, from both Quiz Mode and Open-Response Mode.
- **FR-003**: System MUST weight more recent answers more heavily than older ones when updating a
  category's tracked score (a recency-weighted running average), matching the method already
  documented for this app's solo tracker (EWMA, alpha = 0.3) rather than a flat lifetime average.
- **FR-004**: System MUST display a "Your Progress" panel listing every category the player has
  attempted, each with its current tracked score, visible in the sidebar.
- **FR-005**: The "Your Progress" panel MUST update immediately after each scored answer, without
  requiring a page reload.
- **FR-006**: The "Your Progress" panel MUST be visible only in Quiz Mode and Open-Response Mode,
  and MUST be hidden while the player is in Team Game Mode.
- **FR-007**: System MUST persist tracked progress across page reloads and browser restarts,
  without requiring the player to sign in or create an account.
- **FR-008**: Tracked progress MUST be local to the browser/device that earned it (no cross-device
  sync, no server-side storage).
- **FR-009**: System MUST provide a visible control in the "Your Progress" panel that lets the
  player reset (clear) all tracked progress.
- **FR-010**: Resetting progress MUST clear all categories and scores and MUST NOT affect any other
  part of the app's state (current scenario, selected mode, team game data).
- **FR-011**: System MUST treat missing or unreadable stored progress data as "no progress yet"
  rather than failing to load the page.

### Key Entities

- **Category Progress Entry**: represents one PM category's tracked skill level — the category
  name/identifier and its current recency-weighted running score. One entry exists per category
  the player has attempted at least once.
- **Progress Store**: the local, player-specific collection of all Category Progress Entries,
  persisted in the browser and read/written as the player answers scenarios or resets progress.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After answering a scenario in any category, the player sees that category's updated
  score in "Your Progress" without taking any action beyond submitting the answer.
- **SC-002**: A player who closes and reopens the app on the same browser sees their progress
  exactly as they left it, 100% of the time.
- **SC-003**: A player can clear all tracked progress in one action and confirm the panel is empty
  immediately afterward.
- **SC-004**: Switching into Team Game Mode and back never alters tracked progress values — scores
  after returning to Quiz/Open-Response Mode match what they were before switching away.

## Assumptions

- "Category" refers to the existing PM scenario categories already defined in the scenario bank
  (e.g., People, Process, Business Environment, Risk, etc.) — no new categorization scheme is
  introduced.
- The recency-weighted average (EWMA, alpha = 0.3) is reused as-is from the already-documented
  method in this project, not redesigned; this spec covers porting it into the demo app, not
  changing the method itself.
- "Client-side, no backend persistence" means `localStorage` or an equivalent local-only browser
  storage mechanism — consistent with this project's existing constraint that all game state lives
  in the browser.
- Team Game Mode's own leaderboard/scoring is explicitly out of scope for this spec and is tracked
  as a separate, not-yet-ported feature.
- Score values use the same 1-5 (or equivalent) scale already produced by this app's existing
  scoring/grading logic; this spec does not introduce a new scoring scale.
