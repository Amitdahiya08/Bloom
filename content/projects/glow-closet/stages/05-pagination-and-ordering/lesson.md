---
title: Pagination and ordering
summary: Show long lists ten rows at a time with Paginator, sort them safely, and never load 10,000 rows into one page.
minutes: 7
---

## Why this matters

Twenty items on one page is fine. Now imagine the closet of a clothing shop with 10,000 items: the database sends every row, Python builds 10,000 objects, the browser draws a page as long as a novel, and your visitor scrolls for a minute. Every feed, shop and inbox you use splits lists into pages. It is one of the first things a reviewer checks on a list page at work.

## The idea

**Pagination** means splitting a long list into pages and showing one page at a time. Django's `Paginator` does the maths for you:

```python
from django.core.paginator import Paginator

paginator = Paginator(items, 10)                   # 10 rows per page
page_obj = paginator.get_page(request.GET.get("page"))
```

`page_obj` is one page. Loop over it in your template like a list, and ask it about its neighbours:

| On `page_obj` | Gives |
|---|---|
| `page_obj.number` | this page's number |
| `page_obj.paginator.num_pages` | how many pages there are |
| `page_obj.has_next` / `has_previous` | `True` or `False` |
| `page_obj.next_page_number` / `previous_page_number` | the numbers for your links |

The page number arrives in the query string, `?page=2`, like your filters. And visitors type strange things into URLs. `get_page()` forgives them: `?page=abc` gives page 1 and `?page=99` gives the last page. (Its strict sibling `page()` raises an error instead.)

### Only ten rows leave the database

Here is the part interviewers care about. When you hand `Paginator` a QuerySet, it does **not** load everything and slice it in Python. It asks the database for a count, and then for just one page, using SQL's `LIMIT` (how many rows) and `OFFSET` (how many to skip):

```mermaid
flowchart LR
    A["?page=3"] --> B["Paginator"]
    B --> C["COUNT of all matching rows"]
    B --> D["LIMIT 10 OFFSET 20"]
    D --> E["10 rows to the template"]
```

Ten rows travel, not ten thousand.

### Order before you paginate

Pages only make sense if the order is the same every time. A database without `ORDER BY` may return rows in any order it likes, and then an item can show up on page 1 and again on page 2, while another is never shown. So:

1. Always `order_by()` before paginating (Django even warns you if you forget).
2. Add a **tie-breaker**: if two items share a name or a timestamp, sort by `id` as well, so their order never flips. `order_by("-added_at", "-id")`: the minus sign means descending, newest first.

### Never trust the sort parameter

Letting visitors choose the order with `?sort=newest` is great. Passing their text straight into `order_by()` is not: `?sort=banana` raises an error (a 500 page), and it lets anyone sort by any column. Map the allowed words to real orderings instead, and fall back to a default:

```python
SORT_ORDERS = {"name": ["name", "id"], "newest": ["-added_at", "-id"]}
sort = request.GET.get("sort", "name")
if sort not in SORT_ORDERS:
    sort = "name"
items = items.order_by(*SORT_ORDERS[sort])
```

This kind of list of allowed values is called an **allowlist**.

## See it in code

`Paginator` works on plain Python lists too, which makes it easy to explore in the shell:

```python
>>> from django.core.paginator import Paginator
>>> p = Paginator(list(range(1, 26)), 10)
>>> p.count, p.num_pages
(25, 3)
>>> page = p.get_page(2)
>>> list(page), page.number, page.has_next(), page.has_previous()
([11, 12, 13, 14, 15, 16, 17, 18, 19, 20], 2, True, True)
>>> p.get_page("abc").number, p.get_page(99).number
(1, 3)
>>> p.page(99)
django.core.paginator.EmptyPage: That page contains no results
```

With a QuerySet, look at the SQL for page 2 of the recipes, two per page:

```python
>>> page = Paginator(Recipe.objects.order_by("title"), 2).get_page(2)
>>> print(page.object_list.query)
SELECT ... FROM "kitchen_recipe" ORDER BY "kitchen_recipe"."title" ASC LIMIT 2 OFFSET 2
```

Page links must keep the filters, or page 2 forgets you searched for pink:

```html
<a href="?page={{ page_obj.next_page_number }}&q={{ query|urlencode }}&sort={{ sort }}">Next</a>
```

The `urlencode` filter makes text safe inside a URL (a space becomes `%20`).

## Clean code corner

A bare `10` in the middle of a view is a **magic number**: a value whose meaning you have to guess. Give it a name, once, at the top of the file.

```python
# Before: what is 10? Is the 10 in the template the same 10?
page_obj = Paginator(items, 10).get_page(request.GET.get("page"))

# After: the name explains it, and there is one place to change it
ITEMS_PER_PAGE = 10
page_obj = Paginator(items, ITEMS_PER_PAGE).get_page(request.GET.get("page"))
```

The `SORT_ORDERS` dictionary follows the same idea: the allowed sorts live in one named place, not in a chain of `if`s.

> [!CLEAN]
> Name your numbers and your options. `ITEMS_PER_PAGE` explains itself; `10` does not.

## Interview corner

> [!INTERVIEW]
> "I paginate every list endpoint with a stable order and a tie-breaker, so the database only sends one page of rows and nothing appears twice or goes missing between pages."

Questions you may hear:

- Why should a list page never load every row? What does pagination do in SQL?
- What can go wrong if you paginate without an `ORDER BY`?
- What is the problem with `OFFSET` on very deep pages, and what is cursor (keyset) pagination?

## Remember

- `Paginator(queryset, per_page).get_page(number)` gives one page; loop over `page_obj` in the template.
- `get_page()` turns bad page numbers into the first or last page instead of an error.
- With a QuerySet, only one page of rows is fetched: `LIMIT` and `OFFSET`.
- Order before paginating, with a tie-breaker like `id`.
- Map `?sort=` through an allowlist; never pass raw text to `order_by()`. Keep filters in your page links.
