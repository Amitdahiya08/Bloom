## Remember

- Three layers of defence: **form validation** (friendly messages), **model validation** with `full_clean()` (ModelForms and the admin run it), **database constraints** (cannot be bypassed).
- `unique=True` makes one field unique across the table.
- `models.UniqueConstraint(fields=["category", "name"], name="...")` makes a *combination* unique.
- `models.CheckConstraint(condition=models.Q(price__gte=0), name="...")` makes every row meet a condition.
- Constraints live in `class Meta: constraints = [...]`, need a clear `name`, and need `makemigrations` + `migrate`.
- A broken constraint raises `IntegrityError` from the database; `full_clean()` turns it into a `ValidationError` first.
- `clean_<field>()` on a form checks one field; `clean()` checks several. Raise `forms.ValidationError`, or return the value.
- Money uses `DecimalField`, never `FloatField`: floats cannot store 0.1 exactly.

## Interview questions

<details><summary>If the form already checks for duplicates, why add a unique constraint in the database?</summary>
Because the form only protects that one page. Data can also arrive from the admin, the shell, scripts, an API or a bug in other code. And two requests can pass the form check at the same moment and both insert. The database constraint is checked on every write, so it is the only real guarantee. The form check is still useful for a friendly message.
</details>

<details><summary>What is the difference between unique=True and a UniqueConstraint?</summary>
unique=True makes a single column unique across the table. UniqueConstraint lives in Meta.constraints and can cover several fields together, like category plus name, and it can have a name, a custom error message and even a condition, so it only applies to some rows.
</details>

<details><summary>What is a CheckConstraint? Give an example.</summary>
A rule the database checks on every insert and update, written as a condition. For example CheckConstraint(condition=Q(price__gte=0), name="item_price_not_negative") means no row can ever have a negative price, whatever code tries to save it.
</details>

<details><summary>Where do you put a rule about one field, and a rule that compares two fields?</summary>
In a Django form, a one-field rule goes in clean_<fieldname>(), and a rule that needs several fields goes in clean(), because by then all the single fields are cleaned. If the rule must hold for every row no matter where it comes from, I also add a database constraint.
</details>

<details><summary>Why use DecimalField for prices instead of FloatField?</summary>
Floats store numbers in binary and cannot represent many decimals exactly, so 0.1 + 0.2 is not exactly 0.3. Decimals store exact decimal digits, which is what money needs.
</details>

## Traps

- **`migrate` fails with "UNIQUE constraint failed"**: your own database already has two categories with the same name (or duplicate items). Rename or delete one in the admin, then run `migrate` again.
- **`check=` vs `condition=`**: Django 5.2 uses `condition=` in `CheckConstraint`. Old tutorials show `check=`.
- **Forgetting to return the value** from `clean_items()`: the field becomes `None`. Always `return items`.
- **Limiting the form's choices instead of validating**: hiding laundry items from the tick boxes does not stop a hand-made POST. Validate in `clean_items()`.
