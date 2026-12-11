# Feature Specification: Team Game Mode

**Feature Branch**: `003-team-game-mode`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Port Team Game Mode into this demo repo: a live, judge-run competition mode for groups. A judge manages a roster of teams, poses the same scenario to each team in a round, records (types or dictates via speech-to-text) each team's spoken answer, and the app scores it against the scenario's real correct answer/rationale across the same grading dimensions used in Open-Response Mode. A leaderboard ranks teams by a plain, equally-weighted arithmetic mean of their scores across every round played (not a sum, not last-round-only, not best-round-only), with the reasoning explained to players via an in-app panel. The judge can add teams, select which team is currently answering, submit a round, see round results, and reset the game to start over (teams and round history cleared) without affecting solo progress tracking. This is a distinct mode alongside Quiz Mode and Open-Response Mode, with the solo progress panel hidden while it's active. This mirrors an already-shipped feature in the live (non-demo) version of this app, being ported into this lighter demo codebase for the first time."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a live round and get each team scored (Priority: P1)

A judge running a group session has a roster of teams already set up, poses the current scenario,
and records each team's spoken answer (one at a time) so the app can score it the same way
Open-Response Mode scores an individual's answer.

**Why this priority**: this is the mechanical core of a "live competition" — without recording and
scoring a team's answer, there is no game, just a roster.

**Independent Test**: with at least one team already added, select that team, enter/record an
answer for the current scenario, submit it, and confirm the app returns a score for that team on
that round.

**Acceptance Scenarios**:

1. **Given** at least one team exists and one is selected, **When** the judge enters and submits
   that team's answer to the current scenario, **Then** the team receives a score for that round,
   graded the same way an Open-Response Mode answer is graded (same dimensions, same grounding in
   the scenario's real correct answer and rationale).
2. **Given** a round has just been scored, **When** the judge views the round result, **Then** they
   see that team's score and can see which team and which scenario it was for.
3. **Given** the judge wants to use speech instead of typing, **When** they dictate a team's answer
   via speech-to-text, **Then** the dictated text is used as that team's submitted answer, the same
   as if it had been typed.

---

### User Story 2 - Track team standings across rounds (Priority: P1)

A judge running a multi-round session wants to see which team is currently ahead, using a method
that stays fair regardless of how many rounds each team has played so far.

**Why this priority**: a "competition" implies ranking; without a leaderboard this is just a
per-round scoring tool, not a game people can play to win. Tied with User Story 1 as foundational.

**Independent Test**: have two or more teams each play a different number of rounds with different
scores, and confirm the leaderboard ranks them by the average of each team's own scores — not by
who has played the most rounds or had one standout round.

**Acceptance Scenarios**:

1. **Given** multiple teams have each played at least one round, **When** the judge views the
   leaderboard, **Then** teams are ranked by the equally-weighted average of their own scores
   across all rounds they've played, highest average first.
2. **Given** one team has played more rounds than another, **When** the leaderboard is shown,
   **Then** playing more rounds does not by itself move a team higher — only its average score
   determines rank.
3. **Given** a player or judge asks why the leaderboard works this way, **When** they open the
   in-app explanation, **Then** it states that the method is a plain average of all rounds played
   (not a sum, not last-round-only, not best-round-only) and why that is the fairest choice for a
   live multi-round competition.

---

### User Story 3 - Manage the roster and start a fresh game (Priority: P2)

A judge sets up a new session by adding the teams that are playing, and at the end of a session (or
to start over) resets everything back to an empty game, without disturbing anyone's individually
tracked solo progress.

**Why this priority**: necessary for the mode to be usable across multiple sessions, but a single
session can still be run manually by a judge even without a polished add/reset flow — this refines
usability rather than enabling the core competition.

**Independent Test**: add two or more teams, play a round, then reset the game, and confirm the
roster and all round history are cleared while solo progress (if any was tracked separately)
remains untouched.

**Acceptance Scenarios**:

1. **Given** no teams exist yet, **When** the judge adds a team by name, **Then** that team appears
   in the roster and becomes selectable to answer a round.
2. **Given** a game is in progress with teams and round history, **When** the judge resets the
   game, **Then** the roster, round history, and leaderboard are all cleared back to an empty
   starting state.
3. **Given** the judge resets the team game, **When** they check solo progress tracking (if
   present), **Then** it is unaffected by the reset.

---

### User Story 4 - Keep team play separate from solo play (Priority: P3)

A player or judge switches between Quiz/Open-Response Mode and Team Game Mode during a session and
expects each mode's own state and visible panels to make sense for what's happening — solo
practice tools shouldn't show up during a live team competition, and vice versa.

**Why this priority**: a correctness/polish concern once the mode itself works — it affects clarity
of the UI, not whether team scoring or the leaderboard function.

**Independent Test**: switch into Team Game Mode and confirm the solo progress panel is hidden and
team-specific panels (roster, leaderboard, answer entry) are visible; switch back to Quiz or
Open-Response Mode and confirm the reverse.

**Acceptance Scenarios**:

1. **Given** the judge switches into Team Game Mode, **When** the mode changes, **Then** the solo
   progress panel is hidden and the team roster/leaderboard/answer panels become visible.
2. **Given** the judge switches out of Team Game Mode back to Quiz or Open-Response Mode, **When**
   the mode changes, **Then** the team-specific panels are hidden and the solo progress panel (if
   any progress exists) becomes visible again.
3. **Given** a team game is in progress, **When** the judge switches away and later switches back
   to Team Game Mode, **Then** the roster, round history, and leaderboard are exactly as they were
   left (not reset by the mode switch itself).

### Edge Cases

- What happens if the judge tries to submit a round with no team selected? (The system MUST
  prevent submission and make clear a team needs to be selected first.)
- What happens if the judge tries to submit an empty answer? (The system MUST prevent submission of
  a blank answer, consistent with how Open-Response Mode already handles empty submissions.)
- What happens if the judge tries to add a team with a name that's already in the roster? (The
  system MUST prevent a duplicate team name, since the leaderboard and round history are tracked
  per team name.)
- What happens if a team has played zero rounds? (It does not appear on the leaderboard ranking —
  or appears clearly marked as not yet having a score — since an average of zero rounds is
  undefined.)
- What happens to game state (roster, rounds) if the page is reloaded mid-session? (State persists
  across reloads, consistent with this project's existing client-side, no-backend-database
  approach to all game state.)
- What happens if speech-to-text is unavailable (e.g., unsupported browser)? (The judge can still
  type the team's answer manually; speech-to-text is an input convenience, not the only way to
  submit an answer.)

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide a distinct Team Game Mode, separate from Quiz Mode and
  Open-Response Mode.
- **FR-002**: System MUST let the judge add a team to the roster by name.
- **FR-003**: System MUST prevent adding a team whose name duplicates an existing team in the
  current roster.
- **FR-004**: System MUST let the judge select which team in the roster is currently answering.
- **FR-005**: System MUST let the judge enter a team's answer to the current scenario either by
  typing or by speech-to-text dictation.
- **FR-006**: System MUST prevent submitting a round with no team selected or with a blank answer.
- **FR-007**: System MUST score a submitted team round against the scenario's real correct answer
  and rationale, using the same grading dimensions already used for Open-Response Mode.
- **FR-008**: System MUST display the result of a submitted round, including the team and the
  score received.
- **FR-009**: System MUST maintain a leaderboard ranking all teams that have played at least one
  round, ordered by score (highest first).
- **FR-010**: The leaderboard MUST rank teams by the equally-weighted arithmetic mean of each
  team's own scores across all rounds that team has played — not a sum, not only the most recent
  round, and not only the best round.
- **FR-011**: System MUST exclude from leaderboard ranking (or otherwise clearly mark) any team
  that has not yet played a round, since an average requires at least one round.
- **FR-012**: System MUST provide an in-app explanation, visible to players/judge, of why the
  leaderboard uses this averaging method rather than the alternatives it rejects.
- **FR-013**: System MUST let the judge reset the team game, clearing the entire roster and all
  round history back to an empty starting state.
- **FR-014**: Resetting the team game MUST NOT affect solo progress tracking or any other
  mode's state.
- **FR-015**: System MUST hide the solo progress panel while Team Game Mode is active, and show it
  again when the player/judge switches to Quiz Mode or Open-Response Mode (if applicable).
- **FR-016**: System MUST persist team game state (roster, round history) client-side so it
  survives a page reload, consistent with this project's no-backend-database approach, and MUST
  NOT affect or be affected by solo progress data.
- **FR-017**: Switching between Team Game Mode and the other modes MUST NOT itself clear or alter
  the team game's roster, round history, or leaderboard — only an explicit reset does.

### Key Entities

- **Team**: a named competitor in the current team game, identified uniquely by name within a
  given game (reset clears all teams).
- **Round Result**: one scored answer from one team for one scenario — includes which team,
  which scenario, and the score received across the standard grading dimensions.
- **Team Game State**: the current roster of teams plus the full history of round results for the
  active game; reset to empty by the judge's reset action; independent of Solo Progress data from
  the separately-ported Solo Progress Tracking feature.
- **Leaderboard Entry**: a team's current rank, derived by averaging that team's own Round Results;
  not persisted separately from Round Results, but computed from them.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A judge can add a team, submit a scored round for it, and see that team on the
  leaderboard, all within the same session, with no step requiring technical assistance.
- **SC-002**: Across any mix of round counts per team, the leaderboard order always matches the
  teams' own average scores — a team is never ranked above another with a higher average due to
  having played more rounds.
- **SC-003**: Resetting the team game clears the roster and round history 100% of the time, and
  never alters solo progress tracking data.
- **SC-004**: Switching from Team Game Mode to another mode and back always preserves the
  in-progress roster and round history exactly as left.
- **SC-005**: Every player or judge who opens the leaderboard's explanation panel can state, in
  their own words, why the average (not sum/last/best) is used — validated by the explanation
  being present, accurate, and visible without extra steps.

## Assumptions

- "Judge" refers to whichever single person is operating the app during a live session (no
  separate login or multi-user roles are introduced) — consistent with this app having no backend
  authentication system.
- Grading dimensions and the grading mechanism for a team's round are the same ones already used by
  Open-Response Mode in this app; this spec does not introduce a new or different grading rubric
  for teams.
- "Speech-to-text" reuses the same browser-based dictation mechanism already used elsewhere in this
  app for open-response answers; this spec does not introduce a new dictation technology.
- Team game state (roster, round history) is stored client-side only, following this project's
  existing no-backend-database constraint; there is no cross-device or multi-judge sync.
- This feature depends on Open-Response Mode's existing scoring already being present in the demo
  app (it reuses that scoring mechanism) but does not depend on the Solo Progress Tracking or AI's
  Answer Panel features being ported first — the three ported features are independent of one
  another except for this shared reuse of existing scoring.
