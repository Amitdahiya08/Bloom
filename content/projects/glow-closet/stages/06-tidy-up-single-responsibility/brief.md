## What you will build

A refactor: every page works exactly as before, but the code is organised the way a product team expects. The closet's rules move into a new file, `closet/services.py`. Views become thin, and the outfit form asks the service instead of holding the rules itself. A **refactor** means changing how code is organised without changing what it does, and your earlier checks prove you did not break anything.

This is a quality stage: the tests check the behaviour of your service functions and also the structure of your files.

| What | Exact contract |
|---|---|
| `closet/services.py` | a new file with the two functions below |
| `filter_items(color="", query="", sort="name")` | returns a QuerySet of items not in the laundry, filtered by color (ignoring capitals) and by search text (item name or category name), ordered by `"name"` or `"newest"`; an unknown sort falls back to name |
| `outfit_problems(items)` | takes a list of items, returns a `list` of messages; `[]` when the outfit is fine; a message containing `at least two items` when there are fewer than two; a message like `Denim Shorts is in the laundry.` (the item's name and `in the laundry`) for each item in the laundry |
| `item_list` view | gets its items by calling `filter_items(color=..., query=..., sort=...)` with the values from the URL |
| `closet/views.py` | contains none of: `icontains`, `iexact`, `Q(`, `in_laundry`, `.exclude(` |
| `OutfitForm.clean_items` | calls `outfit_problems`; `closet/forms.py` does not mention `in_laundry` |
| View size | every function in `closet/views.py` is at most 15 lines (blank lines do not count) |

## Steps

1. **Run your checks first.** Everything from earlier stages should be green except this stage. That is your safety net: after every step below, run them again.

2. **Create `closet/services.py`** with a short docstring at the top saying what lives here (the closet's rules).

3. **Move the search.** Write `filter_items(color: str = "", query: str = "", sort: str = "name")`. Cut the laundry, color, search and sort code out of `item_list` and paste it in, together with the `SORT_ORDERS` dictionary. It returns the ordered QuerySet. Try it in the shell before touching the view:

   ```python
   >>> from closet.services import filter_items
   >>> filter_items(color="pink", sort="newest")
   ```

4. **Thin the view.** `item_list` now reads `color`, `q` and `sort` from `request.GET`, calls `services.filter_items(color=color, query=query, sort=sort)`, paginates and renders. Delete the imports it no longer needs (`Q`, maybe `Item`). Open http://127.0.0.1:8000/closet/items/?color=pink: same page as before. Run your checks.

5. **Move the outfit rules.** Write `outfit_problems(items)` in `services.py`: collect every problem in a list and return it. Then make `clean_items` in `closet/forms.py` short:

   ```python
   def clean_items(self):
       items = self.cleaned_data["items"]
       problems = outfit_problems(items)
       if problems:
           raise forms.ValidationError(problems)
       return items
   ```

   Passing a list to `ValidationError` shows every message. Plan an outfit with one laundry item: still refused.

6. **Polish.** Read `views.py` top to bottom. Is every name honest? Is every view short? Is there a magic number left? Run your checks one last time.

## Done when

- `closet/services.py` has `filter_items` and `outfit_problems`, and both behave as in the table.
- The item list view gets its items from `filter_items`.
- `closet/views.py` has no query rules left (`icontains`, `iexact`, `Q(`, `in_laundry`, `.exclude(`).
- `OutfitForm` checks its items with `outfit_problems`, and `forms.py` no longer mentions `in_laundry`.
- Every view is at most 15 lines.
- All earlier pages behave exactly as before.

## Try it

- Read `item_list` aloud. It should sound like: "read the filters, ask the service for items, make a page, render".
- In the shell, call `outfit_problems([...])` with different items and read the messages, no browser needed.
- Change `MIN_OUTFIT_ITEMS` (or the `2` in your service) to 3 and try the outfit form: one change, and the rule moves everywhere. Then change it back.

## If you get stuck

- **`ImportError` or circular import**: `services.py` imports from `models.py`, and `forms.py`/`views.py` import from `services.py`. Never import views or forms inside `services.py`.
- **"closet/views.py still contains Q("**: the import line `from django.db.models import Q` counts too. Delete it once nothing uses it.
- **"The view did not call services.filter_items"**: call it with keyword arguments named exactly `color`, `query` and `sort`.
- **A view is longer than 15 lines**: look for logic that is not about the request or the response, and move it into `services.py`.
