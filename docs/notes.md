
JWR-Orientation/
├── .gitignore
├── pytest.ini
├── requirements.txt
├── README.md
├── app/
│   ├── __init__.py
│   ├── main.py
│   └── services/
│       ├── __init__.py
│       └── grading.py
├── docs/
│   ├── decisions.md
│   └── interview-notes.md
    └── star-stories.md
└── tests/
    └── test_health.py



The data flow

caller (later: the API route)
   │  answers + answer_key
   ▼
Phase 1: are the two sets of question ids identical?
   │ no  → raise InvalidSubmissionError (nothing is graded)
   ▼ yes
Phase 2: compare each answer to the key → missed → correct
   ▼
GradeResult → back to the caller
              (the route turns it into a response; the database stores the attempt)