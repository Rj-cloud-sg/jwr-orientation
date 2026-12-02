# Interview notes

### [Concept] Virtual environments and pinned dependencies
- Learned: A virtual environment isolates a project's packages. requirements.txt
  pins exact versions so other machines, Docker, and CI match mine.
- Why it matters here: Docker and CI install from requirements.txt.
- Evidence: [commit link]

### [Concept] Health check endpoint
- Learned: /health does no real work; it proves the app is alive. Docker and
  hosting platforms can poll it.
- Evidence: [commit link]

### [Concept] Python import paths and package layout
- Learned: Import names are folder paths from a folder on sys.path, written
  with dots. With the project root on the path, app/main.py is app.main.
- Why this layout: it namespaces my modules, so app.email can't shadow Python's
  built-in email, and uvicorn, Docker, and CI find the code the same way.
- Evidence: [commit link]

### Contribution log
| Step | Provided by Claude | What I did |
|---|---|---|
| 1 | Setup commands, skeleton code, test, config | [fill in what you ran and verified] |
| 2 (so far) | Stub for grade_quiz | [fill in] |