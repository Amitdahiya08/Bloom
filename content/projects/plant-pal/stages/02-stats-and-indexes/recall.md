## Remember

- **Aggregation** turns many rows into one number: `Count`, `Sum`, `Avg`, `Max`, `Min`.
- `aggregate()` returns one dict for the whole queryset. `annotate()` attaches a value to each object, which is SQL `GROUP BY`.
- `values("kind").annotate(n=Count("id"))` groups by a field and counts each group.
- Follow relations with `__` inside aggregates: `Avg("plants__waterings__amount_ml")`.
- Two joined relations in one query repeat rows. `Count(..., distinct=True)` fixes the inflated count.
- An **index** is a sorted lookup structure (usually a B-tree) that lets the database jump to matching rows instead of scanning every row.
- Add indexes in `Meta.indexes` for columns you filter, sort or join on; ForeignKeys already have one. Check with `.explain()`: `SCAN` vs `SEARCH ... USING INDEX`.

## Interview questions

<details><summary>What is an index, and why not index every column?</summary>

An index is a separate, sorted data structure (usually a B-tree) holding a column's values with pointers to the rows, so the database can find matches in a few steps instead of scanning the whole table. Every insert, update and delete must also update every index, and each index takes disk space and memory. So you index columns that real queries filter, sort or join on, and leave the rest alone.
</details>

<details><summary>What is the difference between aggregate() and annotate()?</summary>

`aggregate()` computes over the whole queryset and returns a plain dict, like `{"avg": 216.7}`. `annotate()` computes per object (per group) and returns a queryset where each object has the new attribute, like `room.plant_count`. In SQL, annotate is a `GROUP BY`.
</details>

<details><summary>How do you know whether a query uses an index?</summary>

Ask the database for its plan with `EXPLAIN` (in Django, `queryset.explain()`). On SQLite, `SCAN table` means a full scan and `SEARCH table USING INDEX name` means the index is used. Postgres shows `Seq Scan` vs `Index Scan`. You check this when a query is slow, before and after adding an index.
</details>

<details><summary>What is a composite index, and does column order matter?</summary>

A composite index covers several columns, like `(plant, watered_on)`. Order matters: it is sorted by the first column, then the second, like a phone book sorted by surname then first name. It helps queries that filter on the first column (or the first and second), but not queries that filter only on the second.
</details>

## Traps

- Looping in Python to count or sum rows the database could aggregate in one query.
- Forgetting `distinct=True` when counting one relation while another relation is joined in the same query.
- Starting a stats query from the child table and silently losing parents that have no children.
- Adding indexes "just in case". Each one slows down writes; add them for real queries and verify with EXPLAIN.
