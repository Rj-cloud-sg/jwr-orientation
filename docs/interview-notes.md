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

### [Concept] Validate before you score
- What the function does, in my words: [two sentences: what goes in, what is
  checked, what comes out]
- Why validation has to come first: [your words. Hint: what happens to
  answers[q] if a question is missing?]
- What the tests protect against: [pick two from the table, in your words]
- What I'd say in an interview: [one sentence]
- Evidence: [commit link and pytest output]