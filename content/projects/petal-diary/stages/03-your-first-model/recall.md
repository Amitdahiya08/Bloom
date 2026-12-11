## Remember

- A **database** keeps data after the server stops. Your studio uses **SQLite**: one file, `db.sqlite3`.
- A **model** class is a table, a **field** is a column, an object is a **row**. Every row gets an `id`, also called `pk` (primary key).
- `CharField(max_length=...)` for short text (always give the limit), `TextField` for long text, `DateTimeField(auto_now_add=True)` for "when was this created".
- `makemigrations` writes the change to a migration file; `migrate` applies it. Run both after every model change.
- Migration files are code: commit them so every database gets the same changes.
- `__str__` controls how a row is shown (admin, shell, logs).
- `TextChoices` lists allowed values once: the value is stored, the label is shown.
- `admin.site.register(Model)` gives you add/edit/delete pages for free at `/admin/`.

## Interview questions

<details><summary>What is an ORM? Pros and cons?</summary>

An object-relational mapper lets you work with database rows as Python objects: `Entry.objects.filter(mood="happy")` instead of writing SQL by hand. Pros: less code, protection against SQL injection, the same code works on SQLite and PostgreSQL, and models document the data. Cons: it can hide slow queries (you may run many queries without noticing), and very complex reports are sometimes clearer in raw SQL. Good engineers use the ORM but know what SQL it produces.

</details>

<details><summary>What is a migration, and what is the difference between makemigrations and migrate?</summary>

A migration is a file describing one change to the database schema (its tables and columns). `makemigrations` compares your models with the existing migrations and writes a new file. `migrate` runs the migration files the database has not applied yet, and records which ones ran.

</details>

<details><summary>What is a primary key?</summary>

A column whose value is unique for every row and never empty, used to identify that row. Django adds an auto-incrementing `id` for you. Other tables point to a row through its primary key.

</details>

<details><summary>What is the difference between CharField and TextField?</summary>

`CharField` is for short text with a maximum length you set with `max_length` (names, titles); most databases need that limit. `TextField` is for long text with no fixed limit (a diary body, a description). Forms show a CharField as a one-line input and a TextField as a multi-line textarea.

</details>

## Traps

- Changing `models.py` and forgetting `makemigrations` / `migrate`: "no such column" or "no such table".
- Editing a migration file that teammates have already applied. Make a new migration instead.
- Deleting `db.sqlite3` to "fix" a migration problem: it works, but every entry you wrote is gone. Read the error first; it usually says which command to run.
- Putting `__str__` outside the class (wrong indentation): the admin still shows "Entry object (1)".
