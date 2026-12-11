## Remember

- **Environment variables** are text values the operating system gives each program. Same code, different settings per machine.
- Read them with `os.environ.get("NAME", "default")`. Convert or compare: `int(...)`, `== "1"`.
- Secrets (`SECRET_KEY`, API keys, database passwords) never live in code or Git. Defaults are for your own machine only.
- `DEBUG` must be off on any server: debug pages show your code and settings to anyone.
- `logger = logging.getLogger(__name__)` per module; names form a tree by dots (`plants.services` belongs to `plants`).
- Levels: DEBUG < INFO < WARNING < ERROR < CRITICAL. `logger.exception(...)` logs an error with its traceback.
- Configure handlers and levels once in `settings.LOGGING`; check logs in tests with `assertLogs`.

## Interview questions

<details><summary>How do you manage configuration and secrets in a Django app?</summary>

Settings that differ between environments (DEBUG, secret key, database URL, API keys, cache times) are read from environment variables in `settings.py`, with safe defaults only for local development. Secrets are never committed; on servers they come from the platform's secret store or environment. Locally, a `.env` file that is listed in `.gitignore` is a common convenience.
</details>

<details><summary>Why use logging instead of print?</summary>

Log lines carry a level, a timestamp and the source module; they can be filtered by level without code changes, routed to files or log services, and searched later. `print` has none of that, and on a server its output is often lost. Logging also lets tests assert that important events were recorded.
</details>

<details><summary>Which log levels would you use for: a reminder sent, a slow external API, a failed payment?</summary>

Reminder sent: INFO (normal, worth a record). Slow external API that still answered: WARNING (odd, but the app coped). Failed payment: ERROR, logged with `logger.exception` inside the `except` block so the traceback is kept, and usually with an alert.
</details>

<details><summary>What should you never put in a log line?</summary>

Secrets and personal data: passwords, tokens, full card numbers, private messages. Logs are copied to many systems and read by many people, so treat them as semi-public.
</details>

## Traps

- `bool(os.environ.get("DJANGO_DEBUG"))` is True for `"0"`, because any non-empty string is truthy.
- Forgetting `int(...)` and passing a text timeout around.
- Formatting log messages with f-strings everywhere; prefer `logger.info("... %s", value)` so the logger formats only lines it keeps.
- Logging secrets or personal data.
