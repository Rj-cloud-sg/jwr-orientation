# JWR Orientation Practice

A practice app for new home care caregivers. A caregiver plays through a
realistic home visit, makes a few decisions with supervisor coaching, then
takes a short quiz. The server grades it and keeps each attempt, and HR can
see who has started, who needs a retry, and who has passed.

**Status: work in progress.** This is a demo for a home care company. It is
not in use, and all names, scores, and employee numbers in it are fictional.

## What exists today

- FastAPI backend with PostgreSQL (SQLAlchemy and Alembic)
- Learner and HR logins with role-checked tokens; HR adds people and gets a
  one-time access code
- Quiz grading on the server, with a pass mark per quiz; every attempt is
  kept, with the quiz version it was graded against
- Tracks, modules and items (reading, video, quiz) loaded from files in
  `content/`
- Saved progress: finished readings and videos, unsubmitted quiz answers, and
  where to pick up; steps unlock in order, checked by the server
- Scene questions: a picture with clickable spots, instant coaching on a wrong
  choice, choose again (the first choice is the one graded)
- React frontend: a hub with a progress bar per track, a module screen that
  walks through each step, the quiz with review, and the HR dashboard

## Planned (not built yet)

- Real scene photos, and the clue-finding practice
- A track filter on the HR view
- Docker Compose for the whole app, and a CI pipeline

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
- It is a practice tool. It does not claim to satisfy any Michigan or CMH
  training requirement.
- Where real results would be stored is the company's decision and has not
  been made.