---
title: Rules your data must follow
summary: Stop bad data at three doors, the form, the model and the database, with clean_items(), unique, UniqueConstraint and CheckConstraint.
minutes: 8
---

## Why this matters

Two categories called "Tops". A price of minus 500. An "outfit" made of one sock. An outfit planned around the jeans that are in the laundry. None of these crash your site today, but each one quietly makes every page, total and search a little wrong. Real teams spend whole weeks cleaning up bad data. The cheap fix is to make it impossible in the first place.

## The idea

Think of a concert with three checks: the friendly person at the door who looks at your ticket, the scanner that checks the barcode, and the locked fence around the venue. Your data gets the same three layers:

```mermaid
flowchart LR
    A["Someone submits data"] --> B["1 Form validation"]
    B -- "friendly message" --> A
    B --> C["2 Model validation full_clean"]
    C --> D["3 Database constraint"]
    D -- "IntegrityError" --> E["Nothing saved"]
    D --> F["Row saved"]
```

1. **Form validation** speaks to people. It shows a friendly message next to the field. Your own rules go in methods on the form.
2. **Model validation** (`full_clean()`) checks the model's own rules. ModelForms and the admin run it for you, so your constraints become friendly messages there too.
3. **Database constraints** are the fence. The database itself refuses the row and Django raises `IntegrityError`. Nothing gets past it: not the shell, not a script, not a bug in a view, not two requests arriving at the same moment.

Why have all three? The form gives the nicest message. The database is the only layer that cannot be skipped. You want both.

### Database rules

| Rule | How you write it |
|---|---|
| No two rows with the same value in one field | `name = models.CharField(max_length=50, unique=True)` |
| No two rows with the same *combination* of fields | `models.UniqueConstraint(fields=["category", "name"], name="...")` in `Meta.constraints` |
| A condition every row must meet | `models.CheckConstraint(condition=models.Q(price__gte=0), name="...")` in `Meta.constraints` |

Every constraint needs a `name`, unique across your database. Choose one that says the rule out loud, like `item_price_not_negative`: when it fires, that name appears in the error. An optional `violation_error_message` gives the admin and your forms a friendlier sentence. (Older tutorials write `check=` instead of `condition=`; Django 5.2 uses `condition=`.)

Constraints are part of your table's shape, so they need `makemigrations` and `migrate` like a new field.

### Form rules: clean methods

Some rules are about what a person picked, for example "an outfit needs at least two items". Put those on the form:

- `clean_<fieldname>(self)` checks one field. Django calls it after its own checks for that field; the value is in `self.cleaned_data`. Raise `forms.ValidationError("message")` to refuse, or return the value to accept it.
- `clean(self)` checks several fields together, like "the end date must be after the start date".

When a `clean` method raises, `form.is_valid()` is `False`, nothing is saved, and your view's usual code shows the form again with the message. You already wrote that view: no changes needed.

## See it in code

The recipe book gets reviews: each person reviews a recipe once, and stars go up to 5.

```python
class Review(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.CharField(max_length=50)
    stars = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["recipe", "reviewer"], name="one_review_per_person"),
            models.CheckConstraint(condition=models.Q(stars__lte=5), name="stars_at_most_5"),
        ]
```

The database says no:

```python
>>> first = Review.objects.create(recipe=pesto, reviewer="Asha", stars=5)
>>> Review.objects.create(recipe=pesto, reviewer="Asha", stars=4)
django.db.utils.IntegrityError: UNIQUE constraint failed: kitchen_review.recipe_id, kitchen_review.reviewer
>>> Review.objects.create(recipe=masala, reviewer="Asha", stars=9)
django.db.utils.IntegrityError: CHECK constraint failed: stars_at_most_5
```

Model validation says the same thing politely (this is what the admin shows):

```python
>>> Review(recipe=masala, reviewer="Ben", stars=9).full_clean()
django.core.exceptions.ValidationError: {'__all__': ['Constraint “stars_at_most_5” is violated.']}
```

And a form rule:

```python
class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["recipe", "reviewer", "stars"]

    def clean_reviewer(self):
        reviewer = self.cleaned_data["reviewer"].strip()
        if reviewer.lower() == "anonymous":
            raise forms.ValidationError("Please use your real name.")
        return reviewer
```

## Clean code corner

A rule that lives only in your head, or only in one view, is a rule waiting to be broken. Write it where it is enforced every time.

```python
# Before: the rule is a hope, checked in one view only
def add_item(request):
    if Decimal(request.POST["price"]) >= 0:
        ...  # every other way of saving an item ignores this

# After: the rule is part of the table
class Meta:
    constraints = [
        models.CheckConstraint(condition=models.Q(price__gte=0), name="item_price_not_negative"),
    ]
```

> [!CLEAN]
> Make bad data impossible, not just unlikely. Fail loudly at the door instead of quietly later.

## Interview corner

> [!INTERVIEW]
> "Form validation gives users a friendly message, but the database constraint is the real guarantee, because it also catches scripts, bugs and two requests that arrive at the same time."

Questions you may hear:

- If your form already checks for duplicates, why add a unique constraint in the database too?
- What is the difference between `unique=True` and a `UniqueConstraint`?
- Where would you put a rule that compares two fields, and where would you put a rule about one field?

## Remember

- Three layers: form (friendly), model `full_clean()` (ModelForms and admin run it), database constraint (cannot be skipped).
- `unique=True` for one field; `UniqueConstraint(fields=[...], name=...)` for a combination.
- `CheckConstraint(condition=Q(...), name=...)` for "every row must meet this".
- Constraints change the table: `makemigrations` and `migrate`.
- `clean_<field>()` for one field, `clean()` for several; raise `forms.ValidationError`.
