
## A secret caught before it reached GitHub

**Situation:** While building the backend I kept a private notes file in the repo's docs folder, and I pasted a GitHub access token into it. When I pushed, GitHub's push protection blocked the push.

**Task:** Get my commits to GitHub without the token ever reaching the remote, and make sure the notes file could not leak again.

**Action:** I revoked the token first. I deleted the line from the notes file and used git reset --mixed origin/main to undo my local commits while keeping the files, then recommitted without the token. I changed .gitignore from ignoring the whole docs folder to ignoring only docs/notes.md, and used git rm --cached to stop tracking the notes file. I worked through the steps with an AI mentor and can explain what each command does.

**Result:** The push succeeded and the token never reached the remote. The notes stay private, my interview notes and decisions are tracked, and since then the rule is that secrets live only in a gitignored .env file and tokens are typed only at the password prompt.

## Candidates (not complete yet)
- Reworking the plan after the company shared two example apps: comparing them with my build, deciding what to match, and agreeing a smaller demo scope. This becomes a story once the demo is built.

## Reviewing a contributor's pull request and fixing a bug it shipped

**Situation:** A cloud AI coding session (Claude Code) built the learner hub and module screens on its own branch and opened a pull request. The branch had been built without the repo's working rules: no CLAUDE.md, and it committed without showing me the code. All its tests passed (174 backend, 19 frontend).

**Task:** Decide whether the pull request was safe to merge, since the person merging is responsible for what lands on main.

**Action:** I downloaded the branch and read the diff against the design decisions already in docs/decisions.md. In that review (done together with Claude in a separate chat) we found a real bug the tests did not cover. The module screen read a quiz's saved draft once, when the screen loaded. If a learner chose "Leave for now" and reopened the same quiz in the same visit, it started empty, and their next answer overwrote the draft saved on the server. I fixed it in frontend/src/screens/Module.jsx: a setDraftLocally helper keeps the screen's copy of the draft in step after every save and clears it on submit, and the quiz now starts from that copy. I added a regression test file (DraftResume.test.jsx) with a small fake server that remembers the saved draft like the real one. One test checks that reopening resumes the saved answers. The other checks that a fresh attempt after submitting starts empty. I confirmed the new test failed on the original code and passed with the fix. I applied the fix on the pull request branch, ran the frontend tests (12 + 7 + 2 = 21 passing), committed, merged the pull request on GitHub, and committed a CLAUDE.md with working rules so the next session starts with them.

**Result:** The bug was fixed before it reached main, and a test now guards it. The pull request was merged with the review, the fix and the test included. The working rules are in the repo for any later contributor, human or AI.

**What I would say about my part:** I did not find the bug alone. The review was done with Claude. My part was reading the diff, deciding not to merge until the problem was fixed, applying and verifying the fix, running the tests, merging, and setting the rules afterward.
