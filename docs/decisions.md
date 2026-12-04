# Decisions

### [Decision] Attempt storage: append-only attempts
- Requirement: Need latest score, best score, pass status, and a one-time badge
  per employee and scenario. JWR hasn't decided whether repeated failures
  trigger a supervisor follow-up.
- Options: (A) append-only attempts, derive status when read; (B) one mutable
  progress row per employee and scenario.
- Tradeoff: A keeps history and avoids update-logic bugs but needs more query
  work; B makes HR reads simple but loses history.
- Decision: A. My reason: [drafted with Claude, edit to your own words]
  I chose append-only attempts because JWR may want to act on repeated
  failures, and deriving best score and badge from the saved history means
  there's no update code that could accidentally lose a better score or a badge.
- Revisit if: reads become slow, or JWR wants a different retention rule.
- Status: decided. Not built or measured yet.

### [Decision] Tests alongside features, kept small
- Requirement: Must be able to say how I know the grading and status rules work.
- Options: (A) tests with each feature; (B) all tests in the last week.
- Decision: A. My reason: [your words]
- Note: reverses my earlier plan to defer tests.
- Revisit if: I fall behind; then test only grading and status rules.

### [Decision] Package-style imports (app.something)
- Requirement: Folder layout that Docker, CI, uvicorn, and pytest all resolve
  the same way.
- Options: (A) project root on the path, import as app.main; (B) app/ on the
  path, import as main.
- Tradeoff: B shortens imports but lets my modules shadow built-ins (an
  app/email.py would hide Python's email), and every tool needs the extra
  path setting. A needs no setup and avoids both.
- Decision: A. My reason: [your words]
- Revisit if: almost never at this size.

### [Decision] Validate the whole submission before scoring
- Requirement: A submission must match the quiz's questions exactly, and a
  malformed one must never be graded.
- Options: (1) validate everything first, then score; (2) fail fast inside one
  grading loop.
- Decision: Option 1. My reason: Option 2 mixes validation and scoring, which
  adds more to keep track of. For a small company I'd rather keep them separate.
- Cost I accepted: a few more lines and two small sets built per submission.
- Revisit if: validation moves to the API layer, so the grader's check
  becomes a safety net.
- Status: built; pytest [N] passed. [fill in after you run it]

- Revisit if: the API layer starts validating submissions before they reach
  the grader.
  - What that means: today the grader is the only place that checks that a
    submission has exactly the quiz's question ids. Later the route will check
    the shape of the request (right fields and types) and may also check the
    ids against the quiz content before calling the grader.
  - Why it matters: if the route already guarantees the ids match, the
    grader's check can never fail on the normal path. It becomes a safety net,
    a second lock on a door that is already locked.
  - What I would weigh then: keep the safety net (a few lines; protects
    against a bad call from a script or a future route) or simplify. My lean
    is to keep it, because the rules code shouldn't trust its callers.
  - Two kinds of checking: the route checks the shape of what arrived; the
    grader checks that it is consistent with the quiz.

### [Open question] Store `passed`, or work it out when reading?
- Issue: if JWR raises the pass mark, a stored `passed` goes stale.
- Options: store raw facts (correct, total) and derive pass with the current
  rule; or store raw facts plus the threshold used at the time.
- Depends on: whether old passes should survive a rule change (JWR's call).
- Decide at: designing the attempts table.