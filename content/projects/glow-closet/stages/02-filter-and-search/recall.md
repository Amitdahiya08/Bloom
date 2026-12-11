## Remember

- The **query string** is the part of the URL after `?`: `key=value` pairs joined by `&`. A `<form method="get">` builds it from its inputs.
- `request.GET.get("q", "")` reads one value. Values are always text; the default keeps a missing key from crashing the page.
- `filter()` keeps matching rows; `exclude()` drops them. Several conditions in one `filter()`, or chained `filter()` calls, mean AND.
- **Lookups** come after a double underscore: `icontains` (contains, any case), `iexact` (equals, any case), `gt`, `lte` and more.
- `category__name` follows the foreign key and compares the category's name.
- `Q(a) | Q(b)` means OR.
- QuerySets are **lazy**: no database work until the rows are used, then one query.
- Only add a filter when the visitor gave a value: start wide, narrow step by step.

## Interview questions

<details><summary>What does it mean that Django QuerySets are lazy?</summary>
Creating or chaining a QuerySet does not run any SQL. Django builds up a description of the query and only runs it when the results are needed, for example when you loop over it, call list() or len(), or a template uses it. That lets me add filters step by step and still send one query to the database.
</details>

<details><summary>How do you write an OR condition with the Django ORM?</summary>
With Q objects joined by the | operator, for example Item.objects.filter(Q(name__icontains=q) | Q(category__name__icontains=q)). Plain keyword arguments in filter() are always combined with AND. Q objects can also use & for AND and ~ for NOT.
</details>

<details><summary>Is it safe to pass a search box's text into filter()? What about SQL injection?</summary>
Yes. SQL injection is when user text is pasted into an SQL string and changes the meaning of the query. The ORM never does that: it sends the value separately from the SQL as a parameter, so the database treats it as plain data. The danger comes back if you build raw SQL strings yourself with f-strings.
</details>

<details><summary>What is the difference between filter() and exclude()?</summary>
filter() keeps the rows that match the condition; exclude() keeps the rows that do not match. Both return a new QuerySet, so you can chain them, like Item.objects.exclude(in_laundry=True).filter(color__iexact="pink").
</details>

<details><summary>What is a query string, and when would you use one instead of a URL path parameter?</summary>
The query string is the ?key=value part of a URL. Path parameters like /items/7/ identify which resource you want; query strings describe how you want to see a list: filters, search text, sort order, page number. They are optional, so the page must work when they are missing.
</details>

## Traps

- **Filtering on an empty value**: `?color=` gives `""`, and `filter(color__iexact="")` finds nothing. Only filter when the value is not empty.
- **Forgetting the import**: `Q` comes from `django.db.models`.
- **Using `=` with `|` instead of Q**: `filter(name="a" | "b")` is not valid. Wrap each condition in `Q(...)`.
- **New field, no migration**: after adding `in_laundry`, run `makemigrations` and `migrate`.
