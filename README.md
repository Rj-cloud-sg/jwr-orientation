# JWR CARE Academy

[![CI](https://github.com/Rj-cloud-sg/jwr-orientation/actions/workflows/ci.yml/badge.svg)](https://github.com/Rj-cloud-sg/jwr-orientation/actions/workflows/ci.yml)

An orientation and training web app for new home care caregivers, built as a demo for JWR Health Services in Lansing, Michigan. Caregivers work through 13 modules and take graded quizzes. Supervisors see everyone's progress, review unsafe answers and approve people for training.

**FastAPI · PostgreSQL · SQLAlchemy · React · pytest · Vitest · GitHub Actions**

![Start page](docs/screenshots/start-page.jpg)

| Modules unlock in order | Find the hazards, then answer |
|---|---|
| ![Orientation modules](docs/screenshots/orientation.jpg) | ![Kitchen safety question with clues](docs/screenshots/clue-question.jpg) |

| A safety flag blocks approval until it is reviewed |
|---|
| ![HR review screen](docs/screenshots/hr-review.jpg) |

## What it does

**Caregivers**
- Sign in with an employee number and an access code
- Read each chapter, pass its quiz at 80%, and unlock the next module
- Leave a quiz and come back to their saved answers
- Look for clues in a picture question and get coaching on a wrong choice
- Acknowledge orientation, then wait for a supervisor's approval

**HR and supervisors**
- Add people and issue or reset access codes, which are shown once
- See each person's progress and the most-missed questions
- Review safety flags, then approve someone or send them for coaching with a comment

## Design decisions worth a look

- **The server decides everything that matters.** Grades, locked modules and permissions are checked on the server, and correct answers are never sent to the browser before a quiz is submitted.
- **History is added, not overwritten.** Every quiz attempt and sign-off step is a new row. Best score, pass status and approval are worked out from those rows, so a later low score never erases a pass.
- **Old results stay accurate.** Each attempt points to the exact version of the quiz it was graded against, so editing a quiz does not change past reviews.
- **Unsafe answers need a person.** Missing a safety question raises a flag even if the learner passes. Retrying does not clear it, and the server refuses approval until it is reviewed.
- **Course content lives in files.** Modules and quizzes are JSON, checked by Pydantic when they load. Tests use their own small course, so changing a lesson does not break them.

The options considered and the trade-offs are in [docs/decisions.md](docs/decisions.md).

## How it is organized

```mermaid
flowchart LR
  UI[React app] -->|JSON and JWT| R[Routers: HTTP only]
  R --> S[Services: rules]
  S --> M[SQLAlchemy models] --> DB[(PostgreSQL)]
  S --> C[Content files, checked by Pydantic]
```

```
app/routers/    HTTP: read the request, call a service, return a response
app/services/   the rules: grading, progress, sign-off, safety flags
content/        modules, quizzes and pictures
frontend/       the React app
migrations/     Alembic database migrations
tests/          backend tests, with a small sample course
```

## Run it

You need Python 3.12 or newer, Node 22 and Docker. Copy `.env.example` to `.env` and fill it in.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
(cd frontend && npm install)
docker compose up -d
alembic upgrade head
python -m scripts.create_hr_user hr-demo <password> --name "Demo HR"
bash scripts/start_demo.sh
```

`start_demo.sh` clears the local learners, adds five fictional ones, prints their access codes and starts both servers. Then open http://localhost:5173. The API documentation is at http://127.0.0.1:8000/docs.

## Tests

```bash
python -m pytest             # backend
cd frontend && npm test      # frontend
```

GitHub Actions runs both on every push, applies the migrations to an empty PostgreSQL database, checks that they match the models, and builds the frontend.

## Status

This is a demo and is not in use. All people and scores in it are fictional, and the people in the photos are AI-generated. Logo, text and photos are used with JWR's permission. Some quiz answers were added for the demo and are waiting for JWR's approval.

**Next:** Docker for the whole app, interactive conversation scenes, and login rate limits, HTTPS and backups before any real use. Known limitations are listed in [docs/decisions.md](docs/decisions.md).
