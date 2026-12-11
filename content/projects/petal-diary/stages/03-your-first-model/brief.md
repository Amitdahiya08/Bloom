## What you will build

Your diary gets a memory. You design an `Entry` model, save its shape with a migration, and write your first real entries in Django's admin. From now on, what you write survives a restart.

What Bloom checks:

| Piece | Exactly this |
|---|---|
| Model | `Entry` in `diary/models.py` |
| `title` | `models.CharField` (use `max_length=100`) |
| `body` | `models.TextField` |
| `mood` | a `CharField` with choices whose stored values are `happy`, `calm`, `grateful`, `tired`, `sad` |
| `created_at` | `models.DateTimeField`, filled in automatically when an entry is saved |
| `__str__` | returns the entry's title |
| Admin | `Entry` is registered, so entries show at `/admin/diary/entry/` |
| Migration | made with `makemigrations` (Bloom checks it is there) |

The labels people see for each mood, the default mood and anything extra are up to you.

## Steps

1. **Write the model.** In `diary/models.py`, below the import, start the class. The moods are given; the fields are yours to write from the table above (the lesson's `Recipe` model has the same shape):

   ```python
   class Entry(models.Model):
       class Mood(models.TextChoices):
           HAPPY = "happy", "Happy"
           CALM = "calm", "Calm"
           GRATEFUL = "grateful", "Grateful"
           TIRED = "tired", "Tired"
           SAD = "sad", "Sad"

       # title, body, mood and created_at go here
       # tip: mood = models.CharField(max_length=20, choices=Mood.choices, default=Mood.CALM)

       class Meta:
           verbose_name_plural = "entries"  # so the admin says "Entries", not "Entrys"
   ```

   Then add a `__str__` method that returns `self.title`.

2. **Save the shape.** In your terminal, in the studio folder (stop the server with Ctrl+C first, or open a second terminal):

   ```sh
   uv run python manage.py makemigrations
   ```

   You should see `diary/migrations/0001_initial.py` and `+ Create model Entry`. Open that file and have a look: it is your model, written as instructions. (Bloom's **Make migrations** button runs the same command.)

3. **Apply it.**

   ```sh
   uv run python manage.py migrate
   ```

   You should see `Applying diary.0001_initial... OK`. Your database now has an entries table. Run your checks: most of them turn green.

4. **Put it in the admin.** In `diary/admin.py`, import `Entry` and register it with `admin.site.register(Entry)`.

5. **Make yourself a superuser.**

   ```sh
   uv run python manage.py createsuperuser
   ```

   It asks for a username, an email (press Enter to skip) and a password twice. The password stays invisible while you type: that is normal. Use at least 8 characters. (Bloom's **Create superuser** button can do this for you too.)

6. **Write your first entries.** Start the site, open http://127.0.0.1:8000/admin/, log in, click **Entries**, then **Add entry**. Write two entries. Notice the mood dropdown: that is your `TextChoices` at work. The list shows each entry by its title, thanks to `__str__`.

7. **One source of truth.** Your view still has its own `MOODS` list. Delete it, import `Entry` in `diary/views.py`, and pass `Entry.Mood.labels` as `"moods"` instead. Refresh `/diary/`: the same moods, now coming from the model. Run your checks.

## Done when

- `Entry` has `title`, `body`, `mood` and `created_at`, with the field types in the table.
- `mood` offers happy, calm, grateful, tired and sad.
- Saving an entry fills `created_at` by itself.
- `str(entry)` is its title.
- `Entry` is registered in the admin and its list page shows entries.

## Try it

- Add, edit and delete entries at http://127.0.0.1:8000/admin/diary/entry/.
- Stop the server and start it again. Your entries are still there: they live in `db.sqlite3` now.
- Peek from Python: `uv run python manage.py shell`, then `from diary.models import Entry` and `Entry.objects.all()`. Type `exit()` to leave.

## If you get stuck

- **Bloom says "Your models changed, but Django has no migration"**: run `uv run python manage.py makemigrations`, then `migrate`. Do this after every change to `models.py`.
- **`no such table: diary_entry`** in the browser: you made the migration but did not apply it. Run `uv run python manage.py migrate`.
- **Entries are missing from the admin**: check `diary/admin.py` has `from diary.models import Entry` and `admin.site.register(Entry)`, and that you restarted the site if it was started from Bloom.
- **The admin lists "Entry object (1)"**: add the `__str__` method, indented inside the class.
