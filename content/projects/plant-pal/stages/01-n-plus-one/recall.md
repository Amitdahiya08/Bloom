## Remember

- A **query** is one round trip to the database. Count them, because each one costs time.
- **N+1**: 1 query for a list, then 1 more per item when a loop touches related data. Django loads related objects lazily, so this hides inside innocent code like `{{ plant.room.name }}`.
- `select_related("room")`: for "one" relations (ForeignKey forwards). One query with a SQL JOIN.
- `prefetch_related("waterings")`: for "many" relations (reverse ForeignKey, ManyToMany). One extra query with `WHERE ... IN (...)`, matched up in Python.
- A prefetch fills `.all()` only. `.filter()`, `.order_by()`, `.first()` or `.latest()` on the relation sends a new query.
- See queries with `connection.queries` (needs `DEBUG = True`) and `reset_queries()` in the shell.
- Lock in the fix with `assertNumQueries(n)` or by comparing query counts for small and large data.

## Interview questions

<details><summary>What is the N+1 query problem?</summary>

Loading a list takes 1 query, and then code touches a related object for each item, which triggers 1 more query per item: N+1 in total. It is invisible with test data of 3 rows and painful with 3,000. In Django it usually comes from a template or serializer reading `obj.foreign_key.field` or `obj.related_set.all()` inside a loop.
</details>

<details><summary>select_related vs prefetch_related: when do you use each?</summary>

`select_related` follows single-valued relations (ForeignKey, OneToOne) with a SQL JOIN, so the related rows come back in the same query. `prefetch_related` handles multi-valued relations (reverse ForeignKey, ManyToMany): it runs one separate query for all related rows using `IN (...)` and joins them in Python, because a JOIN would duplicate the parent row once per child.
</details>

<details><summary>How do you find N+1 problems in a real project?</summary>

Count queries per request. Locally: `connection.queries` with DEBUG on, or a tool like Django Debug Toolbar, which lists every query of a page. In tests: `assertNumQueries`, or capture the count for a small and a large dataset and assert they are equal. In production: APM tools and slow-query logs show endpoints with many similar queries.
</details>

<details><summary>Why does Django load related objects lazily at all?</summary>

Because most of the time you do not need them, and loading every relation of every object would be far slower. Lazy loading is a good default for single objects. The engineer's job is to tell Django up front when a list will need related data.
</details>

## Traps

- Adding `prefetch_related` and then calling `.order_by()` or `.first()` on the relation. The prefetch is ignored and N+1 returns.
- Using `select_related` on a reverse or many-to-many relation. Django raises a `FieldError`; that relation needs `prefetch_related`.
- Testing performance with 2 rows only. N+1 looks fine until the data grows, so compare small and large datasets.
- Forgetting that serializers (DRF) and templates trigger queries too, not just views.
