## Remember

- **REST naming**: plural nouns for resources, ids in the path, the HTTP method as the verb, no verbs in URLs.
- Filters, search and page numbers live in the **query string**.
- Status codes: 200, 201, 204 for success; 400, 404, 405, 409 for client problems; 401/403 for login and permission; 500 is a bug.
- Every error uses the same JSON shape, including 405, which also sends an `Allow` header.
- **Pagination** returns one page plus `count`, `page`, `pages`. Never send an unbounded list.
- Page-number pagination is simple; cursor pagination stays correct for fast-changing feeds.

## Interview questions

<details><summary>Design the REST endpoints for products and orders in a shop.</summary>

`GET /products/` (list, with filters like `?category=` and pagination), `POST /products/`, `GET/PATCH/DELETE /products/{id}/`, `POST /orders/` with a list of product ids and quantities, `GET /orders/{id}/`, and `GET /users/{id}/orders/` or `GET /orders/?user=me` for a user's orders. Plural nouns, methods as verbs, 201 on create, 204 on delete, consistent JSON errors.
</details>

<details><summary>Why paginate? Page numbers or cursors?</summary>

Unbounded lists get slower and bigger as data grows, for the database, the network and the client. Page numbers (`?page=3`) are simple and let users jump to a page, but items can shift between pages when new ones are added. Cursors (`?after=<id>`) are stable and efficient for infinite feeds but cannot jump to page 50.
</details>

<details><summary>What is the difference between 401 and 403?</summary>

401 Unauthorized means the server does not know who you are: log in or send credentials. 403 Forbidden means it knows who you are, and you are not allowed to do this.
</details>

<details><summary>What should an API return for a method a URL does not support?</summary>

405 Method Not Allowed, with an `Allow` header listing the supported methods, and the API's usual error body.
</details>

## Traps

- Verbs in URLs (`/getDrinks`, `/deleteDrink/7`) are a REST smell; use methods.
- Calling `paginator.page()` with unchecked input crashes on `?page=abc` or `?page=99`.
- Changing a response from a list to an object later breaks every client; start with an object.
- Forgetting `@csrf_exempt` on a view means a wrong method gets 403 (CSRF) before your 405.
