## Remember

- **Pagination** splits a long list into pages. `Paginator(queryset, 10).get_page(number)` returns one page (`page_obj`).
- `get_page()` forgives bad input: not a number gives page 1, too big gives the last page. `page()` raises errors instead.
- With a QuerySet, the database sends only one page of rows, using `LIMIT` and `OFFSET`, plus one `COUNT`.
- In the template, loop over `page_obj`; use `page_obj.number`, `page_obj.paginator.num_pages`, `has_next`, `next_page_number`.
- Always `order_by()` before paginating, with a unique tie-breaker such as `id`.
- `"-added_at"`: the minus means descending (newest first).
- Never pass URL text straight to `order_by()`. Use an **allowlist** dictionary of sort options with a default.
- Page links must carry the filters too: `?page=2&q={{ query|urlencode }}&color=...`.

## Interview questions

<details><summary>Why paginate, and what does it do in SQL?</summary>
Loading every row wastes database time, memory and bandwidth, and makes the page slow and huge. Pagination fetches only one page, with LIMIT for the page size and OFFSET for how many rows to skip, plus a COUNT so the UI can show the number of pages.
</details>

<details><summary>What goes wrong if you paginate without a stable ORDER BY?</summary>
Without ORDER BY the database may return rows in any order, and the order can change between requests. Then a row can appear on two pages while another is skipped. I always sort, and add a unique tie-breaker like the id so rows with equal values keep their order.
</details>

<details><summary>What is the problem with OFFSET on deep pages, and what is cursor pagination?</summary>
With OFFSET 100000 the database still has to walk past 100,000 rows before returning ten, so deep pages get slower. Also, if rows are inserted while someone pages, items shift and can repeat. Cursor (keyset) pagination remembers the last row seen, for example "added_at and id of the last item", and asks for rows after it with WHERE, which uses an index and stays fast. Infinite-scroll feeds usually work this way.
</details>

<details><summary>How do you let users choose the sort order safely?</summary>
I accept a small set of named options, like name and newest, and map them to real orderings in a dictionary. Anything else falls back to the default. That avoids errors from unknown fields and stops users sorting by columns I did not mean to expose.
</details>

## Traps

- **Looping over `items` instead of `page_obj`** in the template: you still show everything.
- **Page links that drop the filters**: page 2 of "pink" shows page 2 of everything. Add `q`, `color` and `sort` to every page link.
- **Using `paginator.page()`** with raw URL input: `?page=abc` crashes. Use `get_page()`.
- **Sorting without a tie-breaker**: items with the same timestamp can jump between pages.
