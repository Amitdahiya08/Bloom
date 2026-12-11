# Bloom ✿

Bloom is a cosy learning app that grows you from "I know some Python" into an entry-level software engineer, one small project at a time. You build real, cute things with Django (a diary, a wardrobe planner, a bubble-tea shop API, a salon booking system) in your own folder on your own computer, and Bloom checks your work, cheers you on and keeps track of how far you have come.

Everything runs on your computer. No accounts, no cloud, no Docker. Your progress stays in this folder.

<!-- Screenshot: Home -->
<!-- Screenshot: a stage with green checks -->

## What you need

- A Mac or a Windows PC, and an internet connection for the first start.
- [Git](https://git-scm.com/downloads) to download Bloom (or download the ZIP from GitHub and unzip it).
- That is all. Bloom installs Python 3.13 and everything else it needs by itself.

## Start Bloom

### On a Mac

Open the **Terminal** app and run:

```sh
git clone https://github.com/Amitdahiya08/bloom.git
cd bloom
./start.sh
```

### On Windows

Open **PowerShell** and run:

```powershell
git clone https://github.com/Amitdahiya08/bloom.git
cd bloom
.\start.bat
```

Or open the `bloom` folder in File Explorer and double-click **start.bat**.

Next time, just run `./start.sh` (Mac) or double-click `start.bat` (Windows) again.

## What happens the first time

1. The start script installs **uv**, a small tool that installs Python for you (only if you do not have it yet).
2. uv downloads Python 3.13 and Bloom's few packages. This takes a minute or two, once.
3. Bloom opens in your browser at **http://127.0.0.1:4321**.
4. Bloom asks your name (optional), why you want to become a software engineer, and a daily goal.
5. Bloom creates your **studio**: a Django project in `bloom-studio` in your home folder (you can choose another place in Settings first). It downloads Django there. This is where you write all your code.

Keep the terminal window open while you learn; closing it stops Bloom. Press **Ctrl+C** in it to stop Bloom yourself.

When Bloom shows you a command such as `uv run python manage.py migrate`, run it in a terminal **inside your studio folder** (or press the button Bloom shows next to it).

## Where things live

| What | Where |
|---|---|
| Your code (your studio) | `~/bloom-studio` (Windows: `C:\Users\<you>\bloom-studio`) unless you chose another folder |
| Your progress | `data/bloom.db` inside this Bloom folder |
| Your site while it runs | http://127.0.0.1:8000 |

Resetting progress in Settings never deletes your studio or your code.

## Troubleshooting

**"Port 4321 is already in use."** Another program (or another Bloom window) uses that port. Close it, or start Bloom on another port:

```sh
BLOOM_PORT=4322 ./start.sh
```

```powershell
$env:BLOOM_PORT="4322"; powershell -ExecutionPolicy Bypass -File .\start.ps1
```

**"uv was installed, but this window cannot find it yet."** Close the terminal, open a new one, and start Bloom again.

**The first start is very slow on Windows.** Your antivirus scans every new file Python installs. Give it a few minutes; the next starts are fast.

**"Running scripts is disabled on this system."** Use `start.bat` (it runs the PowerShell script with the right permission for this one run), or run `powershell -ExecutionPolicy Bypass -File .\start.ps1`.

**"Something else is already using port 8000."** Your site cannot start because another server runs there (maybe a `runserver` you started in a terminal). Stop that one with Ctrl+C, then press Open my site again.

**Creating the studio failed.** Check your internet connection and press the button again; Bloom picks up where it stopped and never overwrites your files.

**The page says the web app is not built.** Someone removed `web/dist`. Run `git pull` (or `git checkout web/dist`) to get it back.

## For developers

See [AGENTS.md](AGENTS.md) for the layout, commands and rules, and `docs/` for the full spec.

## License

MIT, see [LICENSE](LICENSE).
