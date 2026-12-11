## What you will build

Your closet learns its rules. The database refuses duplicate category names, two items with the same name on one shelf, and negative prices. The outfit form refuses an outfit with fewer than two items, or with anything that is in the laundry, and tells you why.

The tests check exactly this:

| What | Exact contract |
|---|---|
| `Category.name` | `unique=True`: a second "Tops" is refused by the database |
| `Item.price` | new DecimalField, `max_digits=8`, `decimal_places=2`, `default=0` |
| Item uniqueness | a `UniqueConstraint` on `["category", "name"]`: the same name in another category is fine |
| Price rule | a `CheckConstraint` with `condition=models.Q(price__gte=0)`: a negative price is refused by the database |
| Outfit form: size | posting fewer than two items saves nothing, shows the form again (200) with a message containing `at least two items` |
| Outfit form: laundry | posting an item that is in the laundry saves nothing, shows the form again with a message containing `in the laundry` |

Constraint names are your choice. Good ones: `unique_item_name_per_category`, `item_price_not_negative`.

## Steps

1. **Unique categories.** In `closet/models.py` change `Category.name` to `models.CharField(max_length=50, unique=True)`. Run `makemigrations` and `migrate`. (If `migrate` complains about `UNIQUE constraint failed`, you already have two categories with the same name: fix them in the admin and migrate again.) In the admin, try adding a second "Tops": Django refuses with a friendly message. Run your checks: one green.

2. **A price.** Add `price = models.DecimalField(max_digits=8, decimal_places=2, default=0)` to `Item`. `DecimalField` stores exact decimal numbers, which is what money needs.

3. **Item rules.** Give `Item` a `Meta` class with a `constraints` list: a `UniqueConstraint` on `category` and `name`, and a `CheckConstraint` whose condition is "price is at least 0":

   ```python
   class Meta:
       constraints = [
           models.UniqueConstraint(fields=["category", "name"], name="unique_item_name_per_category"),
           models.CheckConstraint(condition=models.Q(price__gte=0), name="item_price_not_negative"),
       ]
   ```

   Run `makemigrations` and `migrate`. In the admin, give an item a price of `-5` and save: refused. Add a friendlier sentence with `violation_error_message="A price cannot be negative."` if you like (it needs another `makemigrations`).

4. **Outfit rules.** In `closet/forms.py`, add a `clean_items(self)` method to `OutfitForm`. Take the items from `self.cleaned_data["items"]`. If there are fewer than two, raise `forms.ValidationError("An outfit needs at least two items.")`. If any of them has `in_laundry` set, raise an error that names it, like `"Denim Shorts is in the laundry."`. Otherwise return the items. Your view does not change at all.

5. **See it.** Open http://127.0.0.1:8000/closet/outfits/new/, tick one item and save: the message appears above the tick boxes. Put an item in the laundry (admin), pick it with another item: refused again. Pick two clean items: saved. Run your checks.

## Done when

- A second category with an existing name is refused by the database.
- Two items with the same name in one category are refused, but the same name in another category is fine.
- Items have a `price` that starts at 0 and stores two decimal places.
- A negative price is refused by the database.
- An outfit with fewer than two items is refused with "at least two items".
- An outfit with an item in the laundry is refused with "in the laundry".

## Try it

- In the shell, try to break the rules on purpose: `Category.objects.create(name="Tops")` twice. Read the `IntegrityError`.
- Run `Item(name="Odd Socks", color="grey", category=Category.objects.first(), price=-1).full_clean()` and read the polite version of the same rule.
- Look at your newest migration file: `AddConstraint` operations, written by Django.

## If you get stuck

- **`migrate` fails with "UNIQUE constraint failed"**: duplicate rows already exist in your own database. Fix them in the admin, then migrate again.
- **`TypeError: CheckConstraint.__init__() got an unexpected keyword argument`**: check the spelling: `condition=` and `name=` are both required.
- **The outfit still saves with one item**: the method must be called exactly `clean_items` (the field name after `clean_`), and it must `raise`, not `return`, the error.
- **"This field is required" when you save the form**: that is Django's own check when no box is ticked. Your rule runs when at least one is.
