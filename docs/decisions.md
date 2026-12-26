cat > docs/decisions.md <<'EOF'
# Decisions

Each entry: the requirement, the options, the trade-off, what I chose, why,
what would make me change my mind, and where it stands. "My reason" is my own
reasoning (tightened); "Reason" is the design rationale for a choice I made.

### [Decision] Attempt storage: append-only attempts
- Requirement: need latest score, best score, pass status, and a one-time
  Perfect Score badge per employee and scenario. JWR hasn't decided whether
  repeated failures trigger a supervisor follow-up.
- Options: (A) append-only: every submission is saved as a new row and never
  changed; (B) one progress row per employee and scenario, overwritten on
  each attempt.
- Trade-off: A keeps the full history and a later attempt can never take
  anything away, but reading "best score" means looking through all of a
  learner's attempts. B makes reads a single field but loses history and
  needs update code that can go wrong.
- Decision: A.
- My reason: an attempt that passed, or earned the badge, should keep
  counting. The row that earned the badge is never deleted, so a later lower
  score can't take it away.
- What else it gives: best score, latest score, badge, and pass/fail are all
  worked out when reading, and HR keeps a history of what happened and when.
- Cost accepted: more work on each read, and the table only grows. At this
  size (about 30 learners x 5 scenarios x a few retries) that is a few
  hundred rows.
- Revisit if: reads get slow because the data grows. I would keep the rows
  and add a summary table (best score and badge per learner and scenario,
  updated on each new attempt) or an index, not abandon append-only. Also
  revisit if JWR wants a retention rule.
- Status: built. Verified on real Postgres: a 5/5 attempt and a later 4/5
  attempt were both kept.

### [Decision] Tests alongside features, kept small
- Requirement: be able to say how I know the grading and status rules work.
- Options: (A) write tests with each feature; (B) write all tests in the last
  week.
- Decision: A. Reverses my earlier plan to defer tests.
- Reason: each rule has a test the moment it exists, so mistakes show up
  immediately. It also caught a misnamed test file that pytest was silently
  skipping, which I spotted from the "collected N items" line.
- Revisit if: I fall behind; then test only the grading and status rules.
- Status: 45 tests passing at the time of writing. They run in seconds and
  need no server.

### [Decision] Package-style imports (app.something)
- Requirement: a folder layout that Docker, CI, uvicorn, and pytest all
  resolve the same way.
- Options: (A) project root on the path, import as app.main; (B) app/ on the
  path, import as main.
- Trade-off: B shortens imports but lets my modules shadow built-ins (an
  app/email.py would hide Python's email), and every tool needs the extra path
  setting. A needs no extra setup and avoids both problems.
- Decision: A.
- Reason: it works the same everywhere with one line in pytest.ini
  (pythonpath = .).
- Revisit if: almost never at this size.
- Status: built.

### [Decision] Validate the whole submission before scoring
- Requirement: a submission must match the quiz's questions exactly, and a
  malformed one must never be graded or saved.
- Options: (1) validate everything first, then score; (2) fail fast inside
  one grading loop.
- Decision: Option 1.
- My reason: Option 2 mixes validation and scoring, which adds more to keep
  track of. For a small company I would rather keep them separate until the
  app or the test grows.
- Cost accepted: a few more lines and two small sets built per submission.
- Revisit if: the API route starts validating submissions before they reach
  the grader.
  - What that means: today the grader is the only place that checks that a
    submission has exactly the quiz's question ids. Later the route checks the
    shape of the request (right fields and types) and may check the ids too.
  - Why it matters: the grader's check can then never fail on the normal
    path. It becomes a safety net, a second lock on a door that is already
    locked.
  - What I would weigh then: keep the safety net (a few lines; protects
    against a bad call from a script or a future route) or simplify. My lean
    is to keep it, because the rules code shouldn't trust its callers.
  - Two kinds of checking: the route checks the shape of what arrived; the
    grader checks that it is consistent with the quiz.
- Status: built and tested (8 tests in tests/test_grading.py). The API route
  turns a rejected submission into a 422 and saves nothing, which is also
  tested.

### [Decision] Grading result: a frozen dataclass
- Requirement: the grader returns correct, total, which questions were
  missed, whether it passed, and whether it was perfect.
- Decision: a small frozen dataclass (GradeResult), rather than returning a
  plain tuple or dictionary.
- My reason: I can create one and be done. In more detail: callers read named
  fields such as result.passed instead of guessing positions, and because it
  is frozen the score can't be changed by accident after grading.
- Revisit if: the result needs to be sent over HTTP as-is. Then the API gets
  its own response shape instead (the route already does this).
- Status: built.

### [Decision] Scenario and quiz content lives in files, not the database
- Requirement: scenarios and quizzes must be editable without changing code,
  but there is no HR editing screen yet.
- Options: (A) JSON files in the repo, read by a loader; (B) database tables
  edited through an admin screen.
- Trade-off: A is simple, easy to test, and changes are tracked in git, but
  HR can't edit content without a developer and a redeploy. B lets HR edit
  directly but needs more tables, migrations, and an admin screen with its
  own security.
- Decision: A.
- My reason: an admin won't need to change content until later in the
  project, so keep it simple for now.
- Safety built in: the loader only accepts scenario ids made of lowercase
  letters, digits, and hyphens (so an id can't walk out of the content folder,
  e.g. "../../etc/passwd"), and it rejects malformed content at load time (for
  example a correct answer that is not one of the options).
- Revisit if: HR needs to edit content themselves. The loader sits behind one
  function, so switching to the database changes one place.
- Public repo note: only a placeholder scenario is committed. No JWR text.
- Status: built and tested (5 tests).

### [Decision] Learners get their own table
- Requirement: attempts must belong to a known learner, and HR access codes
  tied to employee numbers need somewhere to live.
- Options: (A) one attempts table with an employee_number column; (B) a
  learners table, with attempts pointing to it by foreign key.
- Trade-off: A is one table but nothing stops a typo from creating a phantom
  learner, and there is nowhere for access codes. B costs one more table and a
  join.
- Decision: B.
- My reason: I want the data organized and reliable. (Tightened: the foreign
  key guarantees every attempt belongs to a real learner, and the unique
  employee number guarantees one learner per employee.)
- Status: built. Real Postgres enforces the foreign key; the in-memory test
  database does not, so that rule is not covered by the unit tests.

### [Decision] Store the raw facts and the threshold used; work out "passed" when reading
- Requirement: JWR may raise the pass mark later.
- Options: (1) store correct, total, and the pass threshold used for that
  attempt, and calculate passed when reading; (2) store a passed flag.
- Trade-off: a stored flag is quick to query but goes stale when the rule
  changes and doesn't say which rule produced it. Option 1 needs a small
  calculation on each read.
- Decision: Option 1.
- My reason: it solves a future problem. If JWR changes the threshold, nothing
  stored becomes wrong.
- What it allows: JWR can choose either policy later. Use the stored
  threshold and old passes stay passed; use the current threshold and everyone
  is re-judged. No data rewrite is needed either way.
- Status: built. The attempts table has correct, total, and
  pass_threshold_used, and no passed column.

### [Decision] Database sessions come from a per-request dependency
- Requirement: the submit route needs a database session that is always
  closed, and tests need to use a different database.
- Options: (A) FastAPI dependency (get_db) opens one session per request and
  passes it down to the service; (B) each service opens its own session.
- Trade-off: A adds a db parameter to service functions and one new concept
  (dependency injection). B has simpler signatures but is harder to test and
  makes it easy to forget a close or open two sessions in one request.
- Decision: A.
- Reason: the caller chooses the database, so tests swap in an in-memory one
  without changing any route code, and the session is closed in a finally
  block even when a request fails.
- Status: built and tested.

### [Decision] Login: hashed access codes and a signed bearer token
- Requirement: HR gives each learner an access code tied to their employee
  number. A learner logs in once, then submits quizzes.
- Options: (A) a signed token (JWT) that the browser sends in an Authorization
  header; (B) a signed session cookie.
- Trade-off: A is a very common pattern but needs JavaScript to attach the
  token, and any script on the page can read it. B works with plain pages and
  is harder to steal from, but needs CSRF care.
- Decision: A, with the token kept in sessionStorage and expiring after 60
  minutes.
- My reason: it gives me a standard pattern to explain, and JWR said
  computer-only use is fine, which removes the Kindle concern that favored B.
- Also decided: access codes are stored as Argon2 hashes, never in plain text.
  A wrong code and an unknown employee number get the same response, so the
  login can't be used to find out which employee numbers exist.
- A signed token can be read by anyone but only changed by someone with the
  secret key. A stolen, unchanged token still works until it expires, which
  is why it expires.
- Revisit if: the app goes live with real employee data, a security review
  asks for it, or third-party scripts are added. The production change would be
  an HttpOnly cookie plus CSRF protection. It touches only the login route and
  the token-reading dependency.
- Status: built and tested; used end to end against Postgres.

### [Decision] Creating learners: a script now, an HR screen later
- Requirement: someone has to create learners so they can log in.
- Options: (A) a command-line script; (B) an HR-only API endpoint.
- Decision: A for the demo, B once the HR page is built (that page needs its
  own HR login anyway).
- Also decided: learners get an optional full_name column so HR can tell
  people apart. It is nullable because real names are personal data and the
  company may prefer to identify people by employee number. Demo data uses
  fake names only.
- Reason: the script and a future endpoint both call the same service
  function (create_learner), so the logic exists in one place.
- Status: built and tested. Used to create a demo learner on real Postgres.

### [Decision] Supported devices: desktop and laptop browsers
- Requirement: JWR may want learners on a Kindle, but the exact model is
  unconfirmed.
- Decision: support desktop and laptop browsers. Kindle is not supported
  unless the model is confirmed later.
- Reason: JWR said computer-only is acceptable. Basic e-ink Kindle browsers
  struggle with JavaScript apps, and the screens are designed for desktop
  size.
- Revisit if: JWR confirms a Fire tablet or asks for e-ink support.

### [Decision] Store each attempt's answers, and serve the review from the database
- Requirement: the Results screen shows what the learner chose, the correct
  answer, and why, for questions they missed.
- Options: (A) don't store answers; return the review once in the submit
  response; (B) store the answers on the attempt as JSON and serve the review
  from a GET endpoint.
- Trade-off: A needs no migration, but the review is lost if the learner
  refreshes, and HR can't see which questions are commonly missed. B survives
  a refresh and allows HR insight later, but needs a migration, an endpoint,
  an "only your own attempt" check, and stores more learner data.
- Decision: B. (A was built first as a step: the submit response already
  includes the review.)
- Reason: the review should survive a refresh, and per-question insight is
  likely useful to HR.
- Assumption to confirm with JWR: do they want to see which questions people
  miss most, or only pass/fail and scores?
- Cost to know: attempts saved before this exists have no answers and can't
  be filled in later.
- Status: decided, not built.

### [Decision] Public repository, with guardrails
- Requirement: a demo project to show in interviews, with no company data in
  it.
- Decision: the GitHub repository is public.
- My reason: this isn't a formal company project, I'm not employed there, and
  I can make it private later.
- Guardrails: no real names or employee numbers; no JWR documents,
  screenshots, or full scenario text (only placeholder content); no tokens
  or .env files; no HR contact details; commits use my GitHub noreply
  address.
- Revisit if: it touches real company data or JWR asks for it to be private.
- Status: in force. GitHub push protection once blocked a token that had been
  pasted into a notes file, and it never reached the repository.
EOF
## December 2026 update

### Frontend: React (Vite) instead of plain JavaScript
**Decision:** Build the frontend as a React single-page app, with screens switched by state and no URL routing for now. This replaced the earlier plain-JavaScript plan.
**My reason:** Using React got me familiar with the framework, I had the time because I was ahead of schedule, and it keeps a growing multi-screen app more structured over the long term.
**Reason:** The planned visit player holds a lot of changing state (current step, choices made, clues found, progress), and React components and state keep that organized.
**Cost:** About 8 to 12 extra hours compared with plain JavaScript (my estimate when we chose). Old e-ink browsers such as Kindle cannot run it. The company said computer-only is acceptable, but a later example mentioned Kindles, so this is an open question below.

### HR creates people, and the system generates one-time access codes
**Decision:** HR adds a person with an employee number and name. The system generates the access code, shows it once, and stores only an Argon2 hash.
**My reason:** The codes need to be unguessable, so nobody can work out another person's code.
**Reason:** Codes come from Python's secrets module (the operating system's secure randomness), 8 characters from an alphabet without look-alike characters (0/O, 1/I/L) so they can be read aloud and typed from paper. HR hands codes out in the office, which is how the company said it works. A lost code is reset, and the old code stops working.
**Cost:** A code can never be looked up again. Login tokens already issued stay valid for up to 60 minutes after a reset.

### Question miss rates count each person's first attempt only
**Decision:** The "most-missed questions" view uses only each learner's first attempt that has stored answers.
**My reason:** Retries happen after the learner has seen the review, so only the first attempt shows what they actually knew.
**Reason:** HR asked which questions people miss most. The database picks each person's first attempt and Python compares it with the answer key, because the key lives in the content files, not the database.

### "Not started" is worked out per person per scenario
**Decision:** The HR summary lists every person and every scenario with no attempt as "not started".
**My reason:** If a second scenario is added after someone finishes the first, they are still not started on the second, so each scenario is checked separately.
**Limitation:** Only submitted attempts are saved, so someone who opened a quiz but did not finish looks "not started". I spotted this myself, and saved progress (below) is the planned fix.

### One access code for everything; learner-chosen password after the demo
**Decision:** One identity and one code for orientation and training. What a person can do depends on what HR has assigned, not on which code they hold. Later, learners set their own password on first login.
**My reason:** Get a working demo first, then improve security.
**Reason:** A code handed out once but used for months is effectively a password, so letting the learner choose one is the stronger design. It costs roughly 4 to 6 hours.

### Structure from the company: tracks, modules, items, saved progress
**Requirement (from the company meeting, relayed Dec 14):**
- Two tracks: Orientation and Training, shown on a hub screen with a progress bar for each.
- Orientation: a reading about JWR (what it is, its mission, what it wants in employees), then a quiz. Later modules follow the same shape with a reading, video or voiceover of job-specific information (safety, legal requirements), then a quiz. The last item is a scenario.
- Training: mostly scenarios, many modules, long-term. Built later.
- Progress goes up as each quiz in a module is completed.
- If someone stops mid-quiz and closes the page, their progress is saved.
**Decision:** Track, then module, then items (lesson, video, quiz, scene). Progress counts passed quizzes and finished scenes.
**Reason:** A module made of items lets the same screens serve both tracks. Saving progress on the server fits my earlier observation about unfinished attempts.

### Scope for the end-of-December demo
**Decision:** Hub, orientation modules (reading then quiz, video then quiz), one scene with hotspots and a quiz, saved progress, and the HR view with a track filter. Due dates, refreshers, the in-app editor, learner-set passwords and audit-grade records are on a visible roadmap.
**My reason:** If we get ahead of schedule we add more.
**Reason:** The job started Dec 9 on a 4-on, 3-off schedule, so a polished small version is better than a broad unfinished one.

### The server decides what is unlocked; the screen only shows it
**Decision:** Steps in a module unlock in order, and the server refuses to mark a step done, save a quiz draft, or accept a quiz submission (409 from POST /attempts) for a locked step. The screen greys locked steps out but never decides on its own.
**Reason:** Hiding a button is not a rule: anyone can call the API directly. Keeping the rule in one place (the progress service) also means the hub, the module screen and the HR view cannot disagree.

### Quiz answers are saved as a draft after every choice
**Decision:** Each time a learner picks an answer, the screen saves all answers so far to the server. Coming back opens the quiz at the first unanswered question. Submitting turns the draft into an attempt and clears it.
**Reason:** The company asked that closing the page mid-quiz keeps progress. Saving on every choice (in order, one request at a time) means at most one answer is ever lost. Passing is still worked out from attempts only, never from drafts.

### Past results use the quiz version the learner took
**Decision:** Each attempt stores a hash of the quiz it was graded against, and that version is saved once. Reviews and miss rates use it.
**Reason:** This closes the earlier open question: editing a question later no longer changes what past reviews show.

### A scene is a quiz question with a picture
**Decision:** A question can carry a picture, clue hotspots (things to look at that explain what is going on), and coaching text for each wrong option. The learner gets instant coaching on a wrong choice and chooses again; the first choice is the one that is graded and saved. Submitting still goes through the same attempt, pass rule, versioning and results as any quiz. The browser asks `/check` for one choice at a time, so the whole answer key is never sent to it.
**Options considered:** (1) a separate scene system with its own tables and grader; (2) extend the existing quiz question with optional scene fields.
**My reason:** Each decision only needs about four options, so it fits the existing quiz. It fits my goal better.
**Reason:** One pass rule and one place for results cannot drift apart, and the quiz lock, versioning and HR view all keep working. The clue-finding "Tuesday" practice does not fit one answer per question, so it will be its own decision.

### Hotspots are clues, not answers
**Decision:** The hotspots on a scene picture are clues the learner can look at. Each one has a short label and a text that gives context or points out a problem. The answer options stay a separate list of choices. Looking at clues is optional and is not saved or graded; the screen only shows how many were looked at.
**My reason:** The hotspots are supposed to give clues or context about the scenario and help the learner understand what is going on, a problem they should be aware of. Then they choose the best answer based on that.
**Reason:** An earlier version used the hotspots as places to click for each answer, which turned the picture into a menu. Clues do not give anything away, so they can be sent to the browser freely. Making clues required, or recording which were looked at, is a small later change if the company wants it.

### Every shipped question has four options
**Decision:** Every question in the content files that ship has exactly four options, A to D. A test checks the real content files. The content model itself still accepts other numbers, so small test fixtures stay simple.
**My reason:** I want there to be four answer options for each scenario and question.
**Reason:** One house format keeps the screens and the review consistent. Checking it in a test on the real files catches a bad file without forcing every test fixture to carry four options. When real questions arrive, the right answers should be spread across A to D.

### A supervisor is an HR user
**Decision:** Supervisors sign in as HR users. There is no separate supervisor role or screen. Confirmed by Ronnie on Dec 18.
**Reason:** One staff login and one dashboard keep the demo small, and the acknowledgment and approval step only needs "an HR user approved it". If the company needs supervisors who see only their own staff, a new role will be needed later.

### Automated tests on GitHub come later
**Decision:** Tests are run by hand before every merge, and features are merged locally from a branch. A GitHub Actions workflow that runs the tests on every push will be added when there is spare time, or at the end. GitHub pull requests become worth using once it exists. Ronnie's plan, Dec 18.

### The track filter runs on the server
**Decision:** The HR results can be limited to one track with `GET /hr/summary?track=orientation` (or `training`). The server works out which scenarios belong to that track from the module files and returns only their rows, including the "not started" rows. A scenario used in both tracks appears under both. With no track, every row comes back as before. The dashboard has a Track dropdown that asks the server again.
**Options considered:** (1) the server filters; (2) every row carries its tracks and the browser filters.
**My reason:** It is the stronger choice for data integrity: the server decides which data belongs where and returns only that.
**Reason:** The rule "which results belong to this track" lives in one tested place, and a later export or training record can reuse it. The cost is one more request when the dropdown changes.

### The final assessment is one more quiz
**Decision:** The final assessment is an ordinary scenario file (`final-assessment`, 10 questions, `pass_correct: 8`, so the pass mark is 0.8) referenced by a quiz item in the last orientation module (`orientation-2`). It uses the same grader, attempts, quiz lock, saved drafts and HR rows as every other quiz. Its content is placeholder text.
**Options considered:** (1) an ordinary scenario; (2) a dedicated final-assessment item that draws questions from several scenarios, possibly at random, with its own lock across modules.
**My reason:** Option 1 for now; Option 2 should be added later.
**Reason:** No grading code changes, so it can ship quickly and is covered by the existing tests. The cost is that the system does not know the quiz is "final": nothing yet stops a learner from opening it before the other chapters, and everyone sees the same 10 questions.
**Planned later:** Option 2, and a server-enforced rule that the final unlocks only after the other orientation modules are done. The same rule will be needed for the acknowledgment and supervisor approval before training.

### Chapters unlock in order within a track
**Decision:** A chapter (module) is locked until every earlier chapter in the same track is complete: its lessons and videos done and its quizzes passed. "Earlier" means a lower `order` in the module files. The server works this out from the learner's progress each time; nothing new is stored. The lesson, video, draft-saving, quiz-submission and instant-check rules all go through the same status function, so they all enforce it. This is what keeps the final assessment closed until chapter 1 is passed. Training is locked separately, by the orientation sign-off (next entry).
**Options considered:** (A) chapters unlock in order within a track, worked out from `order`; (B) each module lists the modules it requires in its content file.
**My reason:** Option A, for the reason given when the options were presented: it is the smaller change, and every existing check already goes through one status function, so lessons, videos, drafts and quiz attempts all enforce the new rule without separate code.
**Reason:** A hole in A cannot hide, because order is the only rule. The cost is that it is strict: if JWR wants chapters in any order, with only the final last, this must change. The assumption "orientation chapters go in order" is not yet confirmed with JWR.
**Planned later:** Option B (`requires` lists in module files) if the company wants free order.

### Orientation sign-off is a log of events
**Decision:** After finishing every orientation chapter, a learner acknowledges orientation. An HR user (a supervisor) then approves it or sends the learner for coaching, and after coaching the learner must acknowledge again. Every step is a new row in `signoff_events` (the learner, the kind of step, which HR user took it, and when); rows are never changed or deleted. The learner's state (none, waiting, coaching, approved) is worked out from the newest event. The server enforces each step: only a learner who finished every orientation chapter can acknowledge, only a learner who is waiting can be reviewed, and training chapters stay locked until the newest event is an approval. The acknowledgment wording is placeholder text.
**Options considered:** (1) one sign-off row per learner holding the current state, overwritten on each change; (2) an append-only table of sign-off events, with the state derived from the newest one.
**Chosen by Ronnie:** Option 2, on Dec 21.
**Reason:** It is the same pattern as quiz attempts: facts are only added and the state is derived, so the history of who acknowledged, who approved and who sent someone for coaching is kept for free. That matters if JWR treats the app as the official record. The cost is a small function that reads the newest event, and tests for odd sequences such as approving twice.
**Planned later:** a note on why someone was sent for coaching; a separate supervisor role if the company needs one; deciding what happens to an approval when orientation content changes.

### The front end follows JWR's prototype, rebuilt in React
**Decision:** JWR shared a front-end prototype on Dec 22 and asked for the app to look and be organized like it. The look, menu, start page and information pages are rebuilt as React screens on top of the existing server. Sections that are not built yet say "Coming soon", and policies and proposed topics say "Pending JWR review". JWR gave permission to use its logo, photos and text, including in this public repository.
**Options considered:** (1) rebuild the look in the React app; (2) connect the prototype's own files to the server.
**Reason:** The prototype keeps scores and quiz answers in the browser and has no real sign-in. Rebuilding keeps the server rules, login and tests. The cost is recreating each screen.
**Planned next:** a progress page, the supervisor dashboard layout, safety flags that block approval, coaching comments, then conversation scenes and the Tuesday visit.

### JWR's own orientation content replaces the sample course
**Decision:** The orientation is now JWR's 13 taught modules: 20 chapters, each a reading and a 5-question quiz, then the 10-question final. All need 80%. Module 14 of their outline, the acknowledgment and supervisor review, is the existing sign-off. Their conversation scenes appear as readings (what was said, a good response, what happens) until interactive scenes are built.
**Reason:** The content fits the existing module and scenario files, so it needed no change to grading, attempts or the locks.

### Every question keeps four answers
**Decision:** JWR's questions have three answers. A fourth, wrong answer is added to each, and all of them are listed in `docs/added-answers.md` for JWR to approve.
**Options considered:** (1) keep JWR's three answers; (2) add a fourth to each.
**Chosen by Ronnie:** Option 2, on Dec 26.
**Reason:** It keeps one house format for every quiz. The cost is that 110 answers, plus the kitchen picture's clues and coaching, are not JWR's words until they approve them.

### Tests use their own small course
**Decision:** The sample course moved to `tests/content`. The `CONTENT_DIR` setting tells the app where its content is, and the tests point it at the sample. `tests/test_real_content.py` is the only file that checks the real content.
**Reason:** Adding a second quiz had already broken eight tests that were not about content. Now JWR can change lessons and quizzes without breaking tests of the grader, the locks or the sign-off.

### An unsafe answer raises a safety flag that HR must review
**Decision:** A question can be marked `critical` with a sentence saying what was missed. A wrong answer to it adds a row to `safety_flags`, saved together with the attempt. HR cannot approve a learner who has an open flag; the server refuses with 409. Marking a flag reviewed records who and when. Passing a later try does not clear a flag. JWR's prototype marks two questions in the final this way: the spill in the client's path, and leaving before the next caregiver takes over.
**Options considered:** (1) save each flag as a row; (2) work flags out from attempts and store only the reviews.
**My reason:** Saved rows let past flags keep the rule they were raised under, while new rules apply to new answers.
**Reason:** The description is copied onto the flag, so editing the quiz later cannot change what an old flag says. The cost is a new table and a migration.

### Sending someone for coaching needs a comment
**Decision:** HR must say what to practice (up to 400 characters). It is stored on the sign-off event, and the learner sees it.
**Reason:** JWR's prototype requires feedback for coaching, and a learner told only "needs coaching" does not know what to work on.

## Open questions (updated Dec 18)
- If an approved learner retakes the final and gives an unsafe answer, should training lock again? Today HR sees the flag and the approval stays.
- Kindle and e-ink: needed, nice to have, or dropped?
- Where videos live, and whether captions and transcripts are required.
- Will JWR treat the app as the official training record? If so, audit-grade records are a deployment requirement. Their examples say official tests are on another system.

## Known limitations
- If the token expires during a quiz, the learner signs in again; answers chosen before that are kept as a draft, but the answer being saved at that moment can be lost.
- No limit on repeated wrong login attempts.
- No record of which HR user created a person.
- A code reset does not end sessions that already exist, up to 60 minutes.
- Any HR user can approve any learner; there is no separate supervisor role or per-supervisor list.
- An approval stays valid if new orientation chapters are added later.
- Coaching decisions made before Dec 26 have no comment.
- Only the two questions JWR marked raise safety flags. The unsafe choices in their conversation scenes will need them once scenes are interactive.
- Scene questions ask the server about one choice at a time, but the server does not enforce "first choice only": someone calling the API directly could check every option and then submit the right ones. It is a practice tool, so this is accepted for the demo. A server-kept first choice is the fix if results become official.
- The added fourth answers, picture clues and coaching messages have not been approved by JWR.
- The right answer is the longest one in 85 of 110 questions, so a learner could guess by length. JWR should reword some answers before real use.
- Results from the old sample quizzes stay in a database until it is reset, and show under the old quiz id.
