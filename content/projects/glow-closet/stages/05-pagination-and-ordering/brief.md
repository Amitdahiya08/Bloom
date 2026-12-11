## What you will build

Your item list grows up: ten items per page with "Previous" and "Next" links, a sort menu (A to Z, or newest first), and filters that survive when you change page. Nothing the visitor types can break it.

The tests check exactly this, all on `/closet/items/`:

| What | Exact contract |
|---|---|
| Page size | 10 items per page |
| Page number | `?page=2`; the page shows the text `Page 2 of 3` (current page, then total) |
| Bad page numbers | `?page=99` shows the last page, `?page=abc` shows the first page, both with status 200 |
| Default sort | by `name`, A to Z |
| `?sort=newest` | newest `added_at` first |
| Unknown `?sort=` | falls back to A to Z, never an error |
| Filters | `?color=` and `?q=` still work, and pagination counts only the filtered items |

## Steps

1. **Enough clothes to page through.** You need more than ten items to see pages. Add a few in the admin, or paste this into the shell (`uv run python manage.py shell`, which imports your models for you) to make 15 test socks:

   ```python
   socks, _ = Category.objects.get_or_create(name="Socks")
   for n in range(1, 16):
       Item.objects.get_or_create(name=f"Sock {n:02d}", color="pink", category=socks)
   ```

2. **Paginate.** In `closet/views.py`, add `ITEMS_PER_PAGE = 10` near the top. In `item_list`, after filtering and ordering, make the page:

   ```python
   page_obj = Paginator(items, ITEMS_PER_PAGE).get_page(request.GET.get("page"))
   ```

   (import `Paginator` from `django.core.paginator`). Pass `page_obj` to the template instead of `items`, and loop over `page_obj`. Below the list, show `Page {{ page_obj.number }} of {{ page_obj.paginator.num_pages }}`. Reload http://127.0.0.1:8000/closet/items/: ten items. Run your checks.

3. **Previous and next.** Add links that only appear when there is a page to go to:

   ```html
   {% if page_obj.has_next %}
     <a href="?page={{ page_obj.next_page_number }}">Next &rarr;</a>
   {% endif %}
   ```

   Do the same for previous. Try `?page=99` and `?page=abc` in the address bar: no errors.

4. **Sort safely.** Add a `SORT_ORDERS` dictionary near the top of `views.py` (`"name"` and `"newest"`, each with `id` as a tie-breaker). Read `sort` from `request.GET`, fall back to `"name"` if it is not in the dictionary, and order with `items.order_by(*SORT_ORDERS[sort])`. The `*` unpacks the list into separate arguments. Add a `<select name="sort">` with both options to your search form, and pass `sort` to the template.

5. **Keep the filters on every page.** Search for `pink`, go to page 2: does it still say pink? Add the filters to both page links: `&q={{ query|urlencode }}&color={{ color|urlencode }}&sort={{ sort }}`. Now page 2 of pink is still pink. Run your checks.

## Done when

- The item list shows 10 items per page and says "Page X of Y".
- `?page=99` shows the last page and `?page=abc` the first, without errors.
- Items are sorted by name by default, and `?sort=newest` puts the newest first.
- An unknown `?sort=` value falls back to name order.
- Filters still work, and pages count only the filtered items.

## Try it

- Sort by newest, then add a new item in the admin: it jumps to the top of page 1.
- Search for something with many results, go to page 2, and check the address bar: every filter is still there.
- In the shell, print the SQL of one page: `print(Paginator(Item.objects.order_by("name"), 10).get_page(2).object_list.query)` and find `LIMIT` and `OFFSET`.

## If you get stuck

- **Every item still shows on one page**: the template loops over `items`; loop over `page_obj`.
- **`FieldError: Cannot resolve keyword`**: something unexpected reached `order_by()`. Check the value against `SORT_ORDERS` first, and remember the `*` in `order_by(*SORT_ORDERS[sort])`.
- **`EmptyPage` or `PageNotAnInteger` errors**: you used `paginator.page(...)`. Use `paginator.get_page(...)`.
- **Page 2 forgets the search**: add `q`, `color` and `sort` to the previous and next links.
