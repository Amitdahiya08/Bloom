---
title: Save your work with Git
summary: Give your studio save points. Git remembers every version of your code, so you can always see what changed and go back.
minutes: 7
---

## Why this matters

You just built a whole diary. Now imagine one tired evening you break it, and cannot remember what you changed. Engineers never worry about this, because they use **version control**: a tool that remembers every saved version of the code. **Git** is the version control tool almost every company uses, and it is often the very first thing you touch on day one of a new job.

## The idea

### Save points for code

Think of save points in a video game. You play, you reach a safe spot, you save. If things go wrong later, you load the save. In Git:

- A **repository** (or **repo**) is a folder whose history Git tracks. The history lives in a hidden `.git` folder inside it.
- A **commit** is one save point: a snapshot of your files, with a message saying what changed, your name and the time.
- The **log** is the list of all commits, newest first.

### Three places a change lives

Git does not save every file automatically. You choose what goes into each commit, in two steps:

```mermaid
flowchart LR
  W[Working folder - you edit files] -->|git add| S[Staging area - ready to save]
  S -->|git commit| R[Repository history - saved for good]
```

1. **Working folder**: your files as they are right now.
2. **Staging area**: the changes you have picked for the next commit, with `git add`. Like putting items in a box before you seal it.
3. **History**: `git commit` seals the box and adds it to the log.

`git status` tells you, at any moment, what is changed, what is staged and what is not tracked yet. When in doubt, run `git status`.

### What not to save: .gitignore

Some files must never go into a repo: your `.venv` (thousands of files anyone can recreate with `uv sync`), your `db.sqlite3` (your private diary entries!), and secrets like passwords. A file called `.gitignore` lists them, and Git pretends they do not exist. Your studio already has one.

### Git and GitHub are different things

**Git** is the program on your computer. **GitHub** (and GitLab, Bitbucket) are websites that store a copy of your repository online so teams can share it. Today you use Git only, on your own computer. Nothing leaves your laptop.

## See it in code

Here is a small `recipe-box` folder getting its first save points. Start tracking it:

```sh
git init
```

```text
Initialized empty Git repository in .../recipe-box/.git/
```

Ask what Git sees:

```sh
git status
```

```text
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	.gitignore
	manage.py
	recipes/
```

Stage everything (the `.` means "this folder and everything in it", minus what `.gitignore` lists), then commit with a message:

```sh
git add .
git commit -m "Add recipe list and detail pages"
```

Later, after editing a file, Git shows exactly what changed. Lines starting with `+` were added, `-` removed:

```sh
git diff
```

```text
diff --git a/static/studio.css b/static/studio.css
--- a/static/studio.css
+++ b/static/studio.css
...
 .errorlist { color: #b3261e; }
+/* lavender */
```

And the whole story, one line per commit:

```sh
git log --oneline
```

```text
ec9b10d Make the studio lavender
331a7a7 Add recipe list and detail pages
```

Each commit gets an id (the hash, like `ec9b10d`) that names that exact version forever.

## Clean code corner

A commit message is a note to your future self and your teammates. Good habits: one idea per commit, and a short message that says what the commit does, written like a command.

```text
# Before: says nothing
git commit -m "changes"
git commit -m "fixed stuff finally"

# After: you can read the history like a story
git commit -m "Add delete confirmation page"
git commit -m "Show mood labels on the entry list"
```

> [!CLEAN]
> Commit small and often, and write messages that finish the sentence "This commit will...".

## Interview corner

> [!INTERVIEW]
> "I commit small, focused changes with clear messages, and I keep secrets, databases and virtual environments out of the repo with .gitignore."

Questions you may hear:

- What is the difference between `git add` and `git commit`?
- What is the difference between Git and GitHub?
- What belongs in `.gitignore`, and why?

## Remember

- Git records save points called commits; a repository is a folder with that history.
- The flow is edit, `git add` (stage), `git commit -m "message"` (save).
- `git status` shows where everything is; `git diff` shows what changed; `git log --oneline` shows history.
- `.gitignore` keeps `.venv`, databases and secrets out of the repo.
- Git runs on your computer; GitHub is a website that hosts repositories.
