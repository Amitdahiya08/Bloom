## What you will build

The skeleton of Bloom Salon: a short design doc, four models with their rules enforced by the database, and all of it visible in the admin. Your `salon` app folder already exists (Bloom copied it in when you started the project), with a ready-made `seed_salon` command to fill it with sample data.

| Piece | Contract |
|---|---|
| App | `"salon"` in `INSTALLED_APPS` |
| `salon/DESIGN.md` | `##` sections whose headings contain **Domain model**, **Rules** and **Open questions**, each with some text |
| `Service` | `name` (CharField), `duration_minutes` (PositiveIntegerField), `price` (PositiveIntegerField, whole rupees). The database refuses `duration_minutes` of 0 |
| `Stylist` | `name` (CharField), `services` (ManyToManyField to Service, `related_name="stylists"`, `blank=True`) |
| `Slot` | `stylist` (ForeignKey to Stylist, `related_name="slots"`), `starts_at`, `ends_at` (DateTimeField). The database refuses a slot that ends before it starts, and two slots for one stylist with the same `starts_at` |
| `Booking` | `slot` (ForeignKey to Slot, `related_name="bookings"`, `on_delete=PROTECT`), `service` (ForeignKey to Service, `related_name="bookings"`, `on_delete=PROTECT`), `customer_name`, `customer_email` (EmailField), `status`, `created_at` |
| `Booking.status` | exactly the choices `held`, `confirmed`, `cancelled`, `expired`, default `held` |
| Admin | all four models registered |

Constraint names, `__str__` methods, ordering and admin columns are your choice. The `related_name`s matter: later stages and the seed command use them.

## Steps

1. **Switch the app on.** In `studio/settings.py`, add `"salon",` below the line that says "Your apps go below this line". Run `uv run python manage.py check`: no issues.

2. **Design on paper (10 minutes, really).** Create `salon/DESIGN.md` and fill in this template in your own words. Read the lesson's four parts again if you get stuck.

   ````markdown
   # Bloom Salon: design

   One or two sentences: what the salon API does, and for whom.

   ## Domain model

   - **Service**: ...
   - **Stylist**: ...
   - **Slot**: ...
   - **Booking**: ...

   ```mermaid
   erDiagram
       SERVICE }o--o{ STYLIST : "offered by"
       STYLIST ||--o{ SLOT : has
   ```

   ## Rules

   - A slot ends after it starts.
   - ...

   ## Open questions

   - How long may a customer hold a slot before paying?
   - ...
   ````

   Finish the diagram with the two missing lines: a slot is claimed by many bookings over time, and a service is booked as many bookings. Under Rules, include the big one: *a slot has at most one active (held or confirmed) booking*. You will turn it into a constraint in stage 3.

3. **Service and Stylist.** In `salon/models.py`, write `Service` with a `Meta.constraints` holding a `CheckConstraint` with `condition=models.Q(duration_minutes__gt=0)`. Then `Stylist` with its `services` ManyToManyField.

4. **Slot.** Add `Slot` with two constraints in its `Meta`: a `CheckConstraint` comparing `ends_at` with `models.F("starts_at")`, and a `UniqueConstraint(fields=["stylist", "starts_at"], ...)`.

5. **Booking.** Add `Booking` with a `Status(models.TextChoices)` class inside it (`HELD = "held", "Held"` and so on), and `status = models.CharField(max_length=20, choices=Status.choices, default=Status.HELD)`. Use `on_delete=models.PROTECT` for `slot` and `service`: deleting a slot that has bookings should be refused, not silently wipe a customer's history. `created_at` uses `auto_now_add=True`.

6. **Save the shape.**

   ```sh
   uv run python manage.py makemigrations
   uv run python manage.py migrate
   ```

7. **Admin and sample data.** Register the four models in `salon/admin.py`, then fill the salon:

   ```sh
   uv run python manage.py seed_salon
   ```

   You should see `Salon ready: 168 new slots.` Start your site and open http://127.0.0.1:8000/admin/: three stylists, four services and a week of slots. ✿ Run your checks.

## Done when

- `salon` is installed and its migrations are applied.
- Service, Stylist, Slot and Booking exist with the fields in the table.
- The database refuses a 0-minute service, a slot that ends before it starts, and two slots for one stylist at the same time.
- Booking status has exactly held, confirmed, cancelled, expired, and starts as held.
- All four models are in the admin.
- `salon/DESIGN.md` has Domain model, Rules and Open questions sections, each with something in it.

## Try it

- In the admin, open a slot and change its end time to before its start. Save. Django checks your constraints before saving and shows the error on the form.
- In the shell, try the same thing without the admin's help:

  ```sh
  uv run python manage.py shell
  >>> from salon.models import Slot
  >>> s = Slot.objects.first()
  >>> s.ends_at = s.starts_at
  >>> s.save()
  ```

  You get `IntegrityError: CHECK constraint failed: ...` with your constraint's name. The database said no.
- Push your studio to GitHub one day and open `salon/DESIGN.md` there: GitHub draws the ER diagram from your `mermaid` block.

## If you get stuck

- **"No installed app with label 'salon'"**: the `"salon",` line is missing from `INSTALLED_APPS`, or has a typo.
- **makemigrations says "No changes detected"**: the app is not installed, or you saved `models.py` in a different folder. It must be `salon/models.py` in your studio.
- **`seed_salon` fails with `FieldError` or `TypeError`**: a field name differs from the contract (for example `duration` instead of `duration_minutes`, or `services` missing on Stylist). Fix the name, make and apply the migration, run it again.
- **The design-doc check fails**: headings need two hashes and a space, like `## Rules`, at the very start of the line.
