
## A secret caught before it reached GitHub

**Situation:** While building the backend I kept a private notes file in the repo's docs folder, and I pasted a GitHub access token into it. When I pushed, GitHub's push protection blocked the push.

**Task:** Get my commits to GitHub without the token ever reaching the remote, and make sure the notes file could not leak again.

**Action:** I revoked the token first. I deleted the line from the notes file and used git reset --mixed origin/main to undo my local commits while keeping the files, then recommitted without the token. I changed .gitignore from ignoring the whole docs folder to ignoring only docs/notes.md, and used git rm --cached to stop tracking the notes file. I worked through the steps with an AI mentor and can explain what each command does.

**Result:** The push succeeded and the token never reached the remote. The notes stay private, my interview notes and decisions are tracked, and since then the rule is that secrets live only in a gitignored .env file and tokens are typed only at the password prompt.

## Candidates (not complete yet)
- Reworking the plan after the company shared two example apps: comparing them with my build, deciding what to match, and agreeing a smaller demo scope. This becomes a story once the demo is built.
