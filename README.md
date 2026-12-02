# JWR Orientation Practice

A practice app for new home care caregivers. A caregiver plays through a
realistic home visit, makes a few decisions with supervisor coaching, then
takes a short quiz. The server grades it and keeps each attempt, and HR can
see who has started, who needs a retry, and who has passed.

**Status: work in progress.** This is a demo for a home care company. It is
not in use, and all names, scores, and employee numbers in it are fictional.

## What exists today

- A FastAPI app with a `/health` endpoint
- A pytest setup with one passing test
- A module stub for the quiz grading logic (not implemented yet)

## Planned (not built yet)

- Quiz grading on the server, with pass and perfect-score rules
- Attempts saved in PostgreSQL as append-only records, with best score,
  latest score, and badge derived from them
- Scenario content loaded from editable files
- A browser player for the scenario, review screen, quiz, and results
- A simple HR status view
- Docker Compose and a CI pipeline

## Run it

Requires Python 3 and git.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs.

## Layout

```
app/            application code (imported as app.something)
app/services/   business rules, kept separate from HTTP code
tests/          pytest tests
docs/           design decisions and project notes
```

## Intended design

Routers handle HTTP only. Services hold the rules (grading, pass status,
badges) and know nothing about HTTP or the database, so they can be tested
alone. Models and the database come after that.

## Limitations

- Demo only. No real employee or client data.
- No login yet, and no database yet.
- It is a practice tool. It does not claim to satisfy any Michigan or CMH
  training requirement.
- Where real results would be stored is the company's decision and has not
  been made.