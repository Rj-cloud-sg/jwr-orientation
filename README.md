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
- JWR's 13-module orientation: 20 chapters with a reading and a quiz, then a
  final assessment; modules unlock in order
- Orientation sign-off: the learner acknowledges, HR approves or sends them for
  coaching, and training stays locked until approval
- Safety flags: an unsafe answer must be reviewed by HR before approval, and
  coaching comes with a comment
- Scene questions: a picture with clue hotspots, instant coaching on a wrong
  choice, choose again (the first choice is the one graded)
- React frontend in JWR's look: start page, orientation, my progress, the quiz
  with review, information pages, and the HR dashboard with a track filter

## Planned (not built yet)

- Interactive conversation scenes and the clue-finding practice
- Docker Compose for the whole app, and a CI pipeline

## Run it

Requires Python 3, Node 22, Docker and git. Copy `.env.example` to `.env` and
fill it in first.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d
alembic upgrade head
python -m scripts.create_hr_user hr-demo <password> --name "Demo HR"
python -m scripts.seed_demo          # five fictional people; prints their codes
uvicorn app.main:app --reload
```

In a second terminal: `cd frontend && npm install && npm run dev`, then open
http://localhost:5173. Run the tests with `pytest` and `npm test`.

## Layout

```
app/            application code (imported as app.something)
app/services/   business rules, kept separate from HTTP code
content/        the course: modules, quizzes and pictures
frontend/       the React app
tests/          pytest tests, with their own small course in tests/content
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