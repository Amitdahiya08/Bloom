## What you will build

Your studio becomes a Git repository, and your finished Petal Diary becomes its first commit. Then you make one more change and commit that too, so you see your history grow. This stage is self-checked: there are no automatic tests, you tick the boxes yourself when each one is true.

What you will have at the end:

| Piece | What it looks like |
|---|---|
| Git installed | `git --version` prints a version number |
| Your identity | `git config --global user.name` and `user.email` are set |
| A repository | your studio folder has a hidden `.git` folder (`git status` works there) |
| History | `git log --oneline` shows at least two commits |
| Clean ignores | `git status` never lists `.venv` or `db.sqlite3` |

## Steps

1. **Check whether Git is installed.** In your terminal, run:

   ```sh
   git --version
   ```

   If you see something like `git version 2.50.1`, skip to step 3.

2. **Install Git.**
   - **Mac**: running `git --version` on a Mac without Git opens a window offering to install the "command line developer tools". Click **Install**, wait for it to finish (it can take several minutes), then run `git --version` again.
   - **Windows**: open https://git-scm.com/downloads, choose Windows and run the installer. The default choice on every screen is fine; just keep clicking Next. When it finishes, **close your terminal and open a new one** (old terminals do not know about newly installed programs), then run `git --version`.

3. **Tell Git who you are.** Every commit records a name and email. Use your own (the email can be the one you will use for GitHub later):

   ```sh
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   git config --global init.defaultBranch main
   ```

   The last line names your main line of history `main`, which is what most teams use. `--global` means "for every repository on this computer", so you do this once.

4. **Go to your studio and start a repository.**

   ```sh
   cd ~/bloom-studio
   git init
   ```

   You should see `Initialized empty Git repository in ...`.

5. **Look before you save.** Run `git status`. You see your files listed as "untracked", including `diary/`, `studio/` and `manage.py`. Notice what is **not** there: `.venv` and `db.sqlite3`. Open `.gitignore` in your editor to see why.

6. **Your first commit.**

   ```sh
   git add .
   git commit -m "Build Petal Diary with full CRUD"
   ```

   Git prints a summary with the number of files. Run `git status` again: "nothing to commit, working tree clean". Your diary is saved for good. ✿

7. **Change something and commit again.** Make one small change you like: a new mood, a nicer heading, a colour in `static/studio.css`. Then:

   ```sh
   git status
   git diff
   git add .
   git commit -m "Describe your change here"
   git log --oneline
   ```

   `git diff` shows your change line by line; `git log --oneline` now shows two save points. That is version control.

## Done when

- [ ] `git --version` prints a version in my terminal.
- [ ] I set my `user.name` and `user.email` in Git.
- [ ] My studio folder is a Git repository, and `git status` there does not list `.venv` or `db.sqlite3`.
- [ ] `git log --oneline` in my studio shows at least two commits with clear messages.

## Try it

- Run `git log` (without `--oneline`) to see the full details of each commit: author, date and message. Press `q` to leave the log view.
- Break something on purpose, for example delete a line in `diary/views.py`. Run `git diff` to see the deletion, then undo it with `git restore diary/views.py`. Your file is back, exactly as committed.
- From now on, commit at the end of every stage. A history of small save points is something interviewers like to see on your GitHub later.

## If you get stuck

- **`git` is not recognised (Windows)** after installing: close every terminal and open a new one. If it still fails, run the installer again and keep the option that adds Git to your PATH (it is the default).
- **`Author identity unknown` / `Please tell me who you are`**: you skipped step 3. Run the two `git config` lines, then commit again.
- **`fatal: not a git repository`**: you are not in your studio folder. `cd ~/bloom-studio` and try again.
- **`.venv` or `db.sqlite3` shows up in `git status`**: check that `.gitignore` sits in the studio folder itself (next to `manage.py`) and contains those names. If you already committed them by accident, ask the build prompt's AI tutor for `git rm --cached`.
