# Interview notes

### [Concept] Virtual environments and pinned dependencies
- Learned: a virtual environment isolates a project's packages.
  requirements.txt pins exact versions so other machines, Docker, and CI match
  mine.
- Why it matters here: Docker and CI install from requirements.txt.
- Evidence: commit 4a718c9 (skeleton, requirements.txt, first test).

### [Concept] Health check endpoint
- Learned: /health does no real work; it proves the app is alive. Docker and
  hosting platforms can poll it.
- Evidence: commit 4a718c9; tests/test_health.py.

### [Concept] Python import paths and package layout
- Learned: import names are folder paths from a folder on sys.path, written
  with dots. With the project root on the path, app/main.py is app.main.
- Why this layout: it namespaces my modules, so app.email can't shadow Python's
  built-in email, and uvicorn, Docker, and CI find the code the same way.
- Evidence: commit 4a718c9; pytest.ini (pythonpath = .).

### [Concept] Layers: where does each piece of code go?
- Learned: routers handle HTTP only (read the request, call a service, return a
  response or an error code). Services hold the rules and know nothing about
  HTTP. Models describe the tables. Schemas describe request and response
  shapes. Dependencies are things FastAPI injects into routes. Scripts are
  entry points a person runs by hand.
- How I decide where new code goes, in order: reads a request or sends a
  response -> router; a rule or calculation -> service; a table's shape ->
  model; a request or response shape -> schema; something injected into routes
  -> dependency; run by hand -> script.
- Why it matters here: the grader and review logic are tested without a server
  (the whole suite runs in seconds); the same create_learner service serves the
  script now and an HR endpoint later; the router, not the loader, decides what
  the browser may see (PublicQuestion leaves out the correct answer and the
  explanation).
- Trade-off: more files than a very small app strictly needs.
- What I'd say in an interview: "Routes handle HTTP, services hold the rules,
  and the same service is used by routes and scripts, so each rule exists in
  one place."
- Evidence: commits b83e98f, cdc8b65, 420023d, 757ecfb.
- Status: explained to me; I will re-explain it from memory at the next
  checkpoint.

### [Concept] Validate before you score
- What the function does: grade_quiz takes the submitted answers and the
  quiz's answer key. First it checks the submission covers exactly the quiz's
  questions; a missing or unknown question id raises InvalidSubmissionError.
  Then it scores and returns correct, total, the missed questions, whether it
  passed, and whether it was perfect.
- Why validation has to come first: if a question is missing, the scoring line
  answers[q] would crash with a KeyError, and an unknown id would be silently
  ignored. Validating first turns both into one clear error, before anything
  is saved.
- A failed quiz is not an error: a score below the pass mark is a valid result
  and is stored. A malformed submission can't be scored at all, so it is
  rejected (HTTP 422) and nothing is saved.
- What the tests protect against: a missing answer raises; an unknown question
  id raises; and an unrecognized option such as "Z" simply counts as wrong
  instead of crashing.
- What I'd say in an interview: "I validate before scoring so a malformed
  submission is rejected with a clear error and nothing is saved, while a
  failed quiz is a valid result that gets stored."
- Evidence: commit a008265; 8 tests in tests/test_grading.py; the API test
  that a malformed submission returns 422 and saves no row.

### [Concept] Storing access codes, and login errors that don't give anything away
- Learned: access codes are stored as one-way, salted Argon2 hashes. Even
  someone who gets into the database can't read the codes, and hashing the same
  code twice gives different strings, so a code is checked with verify rather
  than ==.
- Learned: a wrong code and an unknown employee number return the same status
  and the same message, so the login can't be used to find out which employee
  numbers exist (called user enumeration).
- My words: if someone gets into the database they can't read the codes, and
  the same message means an attacker can't use the response to learn which
  employees exist.
- Known limitation: when the employee doesn't exist we skip the hashing, so
  that failure returns slightly faster. A very careful attacker could notice.
  Fine for a demo; a production version would equalize the time.
- What the tests protect against: the stored hash is not the plain code and
  still verifies; a wrong code is rejected; an API test checks the status AND
  the whole response body are identical for a wrong code and an unknown
  employee.
- Evidence: commits 9d84d4a and cdc8b65.

### Still practicing (no entry until I can explain them without prompting)
- What a signed token stops and doesn't stop
- Why a session has to stay open while I read its objects, and what
  try/finally guarantees in get_db
- Why a schema change is a new migration rather than an edit to the first
- Dependency injection and how tests swap in a different database

### Contribution log
| Step | Provided by Claude | What I did |
|---|---|---|
| 1. Skeleton | Setup commands, FastAPI skeleton, health check, first test, config | Set up the environment, ran the app and the test, created the GitHub repo, committed with my noreply address, and got the first push through. |
| 2. Grading | Stub, implementation, and 8 tests for grade_quiz | Chose the result type and the validate-first approach and gave my reasons; fixed a misnamed test file so pytest collected it; ran the tests (9 passing). |
| 3. Content loader | Loader, validation models, and tests | Chose content in files over the database; ran the tests (14 passing). |
| 4. Database | Compose file, models, migration commands | Ran Postgres in Docker, changed the host port when 5432 was taken, chose a separate learners table and what an attempt stores, ran the migrations and checked the tables in psql. |
| 5. Login and submit | Session dependency, security helpers, services, routes, learner script | Chose dependency-injected sessions and bearer tokens; found with help that my .env had a line glued to DATABASE_URL and fixed it; created a demo learner and ran login and submit end to end on Postgres (two attempt rows kept). |
| 6. Review and quiz endpoint | Review builder, safe quiz endpoint, tests | Chose to return the review with the submit result first, then to store answers; ran the tests (45 passing). |

## December 2026 questions

**Why use `secrets` instead of `random` for access codes?**
`random` is a formula that starts from a seed, so if someone sees enough outputs they can predict the next ones. `secrets` takes its randomness from the operating system's secure source, so codes cannot be predicted.

**Why is a code shown only once, and what if it is lost?**
Only an Argon2 hash is stored, so nobody, including developers, can read a code. A lost code is reset: a new one is generated and the old one stops working.

**After a reset, how long can the old session keep working?**
Up to 60 minutes. A token is valid until it expires, and a reset only changes what can log in from then on.

**A learner opens the quiz, waits over an hour, and submits. What happens?**
The server returns 401 because the token expired. The API helper turns it into an error with that status, the submit handler catches it, clears the session and sends them to the login screen. Their answers are lost, which is a known limitation that saved progress will fix.

**Why is the answer key never sent to the browser?**
I had: grading happens on the backend. What I was missing: the browser belongs to the user and anything sent to it can be read in developer tools, so the server is the only place a score can be trusted. The quiz endpoint sends questions and options without the correct answers, and the review only comes back after submitting.

**Why count only first attempts for the most-missed questions?**
Retries come after the learner has seen the review, so only the first attempt shows what they knew going in.

**Why is "not started" worked out per scenario?**
If a second scenario is added after someone finishes the first, they are still not started on the second.

**Why is the miss-rate calculation part SQL and part Python?**
The answer key is in the content files, not the database, so SQL cannot mark answers right or wrong. The database picks each person's first attempt and Python compares it with the key.

## Still to explain (not yet answered)
- Why the reset button needs a second click.
- Why a new code is kept in separate state and not in the table rows.
- Why the form validates in the browser and the server validates again.
- Why the learner endpoint is /me/results and not /learners/{id}/results.
- Why a changed proxy config needs a dev server restart, and why the tests do not catch a missing proxy entry.
- Why the test checks the exact request body sent to /attempts.
- try/finally and the database session lifecycle; migrations as an append-only history; signed tokens; why build_review sits in services; why the result dataclass is frozen.
