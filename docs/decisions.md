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