## What you will build

A page with every wearable item in your closet, plus a search box and a color filter. The filters live in the URL, like `/closet/items/?color=pink&q=dress`, so you can bookmark "all my pink things". Items in the laundry are hidden: they are not ready to wear.

The tests check exactly this:

| What | Exact contract |
|---|---|
| New field | `Item.in_laundry`: BooleanField, `default=False` |
| Item list | `/closet/items/`, URL name `closet:item_list`: every item's name, except items in the laundry |
| `?color=pink` | only items whose color is "pink", ignoring capitals ("Pink" works too) |
| `?q=dress` | items whose **name** or **category name** contains the text, ignoring capitals |
| Both together | `?color=pink&q=flats` applies both filters |
| Empty values | `?color=&q=` filters nothing |
| No results | the page shows the words `No items match` |

## Steps

1. **The laundry field.** Add `in_laundry = models.BooleanField(default=False)` to `Item` in `closet/models.py`. Run:

   ```sh
   uv run python manage.py makemigrations
   uv run python manage.py migrate
   ```

   In the admin, open an item: there is a new tick box.

2. **The page.** In `closet/urls.py` add `path("items/", views.item_list, name="item_list")`. In `closet/views.py` write `item_list(request)` that renders `closet/item_list.html` with every item not in the laundry: `Item.objects.exclude(in_laundry=True).order_by("name")`. In the template, loop over the items and show each name, color and `item.category.name`. Add `{% empty %}<li>No items match.</li>` inside the loop. Open http://127.0.0.1:8000/closet/items/ and run your checks: the first ones go green.

3. **A search form.** At the top of the template add a form that sends GET, not POST (searching changes nothing, so no CSRF token needed):

   ```html
   <form method="get">
     <input type="text" name="q" value="{{ query }}" placeholder="dress, tops...">
     <input type="text" name="color" value="{{ color }}" placeholder="pink">
     <button type="submit">Find</button>
   </form>
   ```

   Type `pink` in the color box and press Find. Look at the address bar: `?q=&color=pink`. Nothing filters yet; that is the next step.

4. **Filter by color.** In the view, read `color = request.GET.get("color", "").strip()`. If it is not empty, narrow the items with `color__iexact`. Pass `color` to the template too, so the box keeps what you typed. Try `?color=PINK`.

5. **Search by name or category.** Read `q` the same way (call it `query` in Python). If it is not empty, filter with a `Q` object: the name contains the text OR the category's name contains it. Try `?q=shoes`: you get everything in Shoes, even items without "shoes" in their name.

6. **Hide the laundry.** Tick "in laundry" on one item in the admin and reload: it disappears from the list. Run your checks.

## Done when

- `/closet/items/` lists every item that is not in the laundry.
- `?color=Pink` shows only pink items, whatever the capitals.
- `?q=` searches item names and category names, ignoring capitals.
- Color and search work together, and empty values filter nothing.
- A search with no results says "No items match".

## Try it

- Bookmark http://127.0.0.1:8000/closet/items/?color=pink and open it later: the filter is in the URL.
- Search for a category name (`?q=dresses`) and for part of a word (`?q=sneak`).
- In the shell, print the SQL behind a search: `print(Item.objects.filter(name__icontains="top").query)`.

## If you get stuck

- **Searching for "pink" shows nothing**: check the value you saved in the admin (`pink` vs `pink ` with a space) and use `color__iexact`, not `color__icontains` or `color=`.
- **`NameError: name 'Q' is not defined`**: add `from django.db.models import Q` at the top of `views.py`.
- **Empty search shows nothing**: you filter even when the value is `""`. Wrap each filter in `if color:` / `if query:`.
- **`no such column: closet_item.in_laundry`**: you skipped `migrate` after `makemigrations`.
