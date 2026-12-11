## Remember

- **Version control** remembers every saved version of your code. **Git** is the tool nearly every team uses.
- A **repository** is a folder with history (kept in `.git`). A **commit** is one save point with a message, author and time.
- The flow: edit files, `git add` to stage, `git commit -m "..."` to save.
- `git status` (where is everything?), `git diff` (what changed?), `git log --oneline` (what is the history?).
- `git restore <file>` throws away uncommitted changes to a file.
- `.gitignore` keeps `.venv`, `db.sqlite3` and secrets out of the repo.
- Small commits with messages like "Add delete confirmation page" make history easy to read.
- Git is local; GitHub is a website that hosts repositories for sharing.

## Interview questions

<details><summary>What is the difference between git add and git commit?</summary>

`git add` moves changes into the staging area: it chooses what the next commit will contain. `git commit` records everything staged as a new commit in the repository's history, with a message. The two steps let you commit only part of your changes, keeping each commit focused.

</details>

<details><summary>Why use version control at all?</summary>

It keeps a full history of who changed what and why, lets you go back to any earlier version, lets many people work on the same code without overwriting each other (through branches and merges), and is the base of code review and automated deployment. At work, nothing reaches users without going through Git.

</details>

<details><summary>What should go in .gitignore?</summary>

Anything that is generated, machine-specific or secret: virtual environments (`.venv`), compiled files (`__pycache__`), local databases (`db.sqlite3`), editor settings, logs, and files with passwords or API keys (`.env`). The repo should contain the source code, migrations and the files needed to rebuild everything else.

</details>

<details><summary>What is a branch? (a likely follow-up)</summary>

A branch is a separate line of commits. Teams create a branch for each feature or fix, work there without disturbing `main`, and merge it back after review, usually through a pull request on GitHub or GitLab. You will meet branches as your projects grow.

</details>

## Traps

- Committing without setting `user.name` and `user.email`: Git refuses with "Please tell me who you are".
- Running `git init` in your home folder instead of the studio: Git starts tracking everything you own. Check where you are with `ls` (or `pwd`) first.
- Committing `db.sqlite3` or passwords. Once pushed online, consider a secret leaked even if you delete it later.
- Messages like "update" or "fix": in three weeks nobody, including you, knows what changed.
