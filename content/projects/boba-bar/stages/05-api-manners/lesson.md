---
title: API design manners
summary: REST naming, a status code cheat sheet, one error shape for everything, filters and pages.
minutes: 7
---

## Why this matters

An API is used by people you may never meet: the app developer, a teammate next year, another company. They cannot read your code, only your URLs, status codes and JSON. A well-mannered API is predictable: once you have used one endpoint, you can guess the rest. Interviewers love asking "design the endpoints for…", and these manners are what they listen for.

## The idea

**REST naming.** REST is a common style for web APIs: URLs name *things* (resources), and the HTTP method says what to do with them. A few rules cover most of it:

| Do | Avoid |
|---|---|
| `GET /api/boba/drinks/` | `GET /api/boba/getAllDrinks/` |
| `POST /api/boba/drinks/` | `POST /api/boba/createDrink/` |
| `DELETE /api/boba/drinks/7/` | `POST /api/boba/drinks/7/delete/` |
| `GET /api/boba/drinks/?available=true` | `GET /api/boba/available-drinks/` |

Nouns, in the plural, with the id in the path. The verb is the method, never part of the URL. Filters and search go in the **query string** (the part after `?`), as you did in Glow Closet.

**Status code cheat sheet.** The numbers you now use, plus two you will meet next level:

| Code | Name | Use it when |
|---|---|---|
| `200` | OK | a read or update worked |
| `201` | Created | a POST made something new |
| `204` | No Content | it worked and there is nothing to send (DELETE) |
| `400` | Bad Request | the input is wrong |
| `401` | Unauthorized | you are not logged in (next level) |
| `403` | Forbidden | logged in, but not allowed (next level) |
| `404` | Not Found | no such thing |
| `405` | Method Not Allowed | this URL does not do that method |
| `409` | Conflict | the request clashes with the current state |
| `500` | Internal Server Error | our bug; never on purpose |

**One error shape, everywhere.** Right now a wrong method gets Django's `HttpResponseNotAllowed`, which has an empty body, while your other errors are JSON. The app developer would need two kinds of error handling. Good manners: every error, including 405, uses `{"error": ..., "details": ...}`. HTTP also asks that a 405 carries an **`Allow` header** listing the methods that do work, like `Allow: GET, POST`.

**Pagination.** A real menu, or a real list of anything, grows. Sending 10,000 rows in one response is slow for the database, the network and the phone. **Pagination** sends one page at a time and says where you are:

```json
{"drinks": [...10 drinks...], "count": 23, "page": 1, "pages": 3}
```

The client asks for the next one with `?page=2`. Because you wrapped the list in an object back in stage 1, adding `count`, `page` and `pages` breaks no one. That was the "room to grow". Django's `Paginator` (from Glow Closet) does the counting.

> [!TIP]
> This style is **page-number** pagination. Big feeds (Instagram, X) use **cursor** pagination: the server returns a pointer to "after this item", which stays correct when new items are added while you scroll. Knowing both names is a nice interview bonus.

## See it in code

A library API's book list with a filter, a search and pages:

```python
from django.core.paginator import Paginator

PAGE_SIZE = 10


def list_books(request: HttpRequest) -> JsonResponse:
    books = Book.objects.order_by("title")
    language = request.GET.get("language")
    if language:
        books = books.filter(language=language)
    paginator = Paginator(books, PAGE_SIZE)
    page_number = request.GET.get("page", "1")
    if not page_number.isdigit() or not 1 <= int(page_number) <= paginator.num_pages:
        return error_response("That page does not exist.", {"page": f"Use 1 to {paginator.num_pages}."})
    page = paginator.page(int(page_number))
    return JsonResponse({"books": [book_to_dict(b) for b in page], "count": paginator.count,
                         "page": page.number, "pages": paginator.num_pages})
```

And a JSON 405 with its `Allow` header. A response object works like a dict for headers:

```python
def method_not_allowed(request: HttpRequest, allowed: list[str]) -> JsonResponse:
    response = error_response(f"{request.method} is not allowed here.", {"allowed": allowed}, status=405)
    response["Allow"] = ", ".join(allowed)
    return response
```

```sh
curl -i -X PUT http://127.0.0.1:8000/api/boba/drinks/
# HTTP/1.1 405 Method Not Allowed
# Allow: GET, POST
# {"error": "PUT is not allowed here.", "details": {"allowed": ["GET", "POST"]}}
```

## Clean code corner

Consistency is a design principle of its own, sometimes called the **principle of least surprise**: code and APIs should behave the way people expect from what they have already seen.

```python
# Before: three ways to say "error", the client must handle all three
return HttpResponseNotAllowed(["GET"])            # empty body
return JsonResponse({"message": "bad price"}, status=400)
return JsonResponse({"error": "not found"}, status=404)

# After: one helper, one shape, every time
return error_response("Some fields need fixing.", {"price": "..."})
```

> [!CLEAN]
> Be boringly consistent. Same shapes, same names, same helpers: surprises are where bugs live.

## Interview corner

> [!INTERVIEW]
> "I name resources with plural nouns, let the HTTP method be the verb, put filters in the query string, paginate every list, and return the same error shape with the right status code everywhere."

Questions you may hear:
- Design the endpoints for a shop's products and orders.
- Why paginate an API? What is the difference between page-number and cursor pagination?
- What is the difference between 401 and 403? When would you use 409?

## Remember

- URLs are plural nouns; the method is the verb; filters go in the query string.
- Know the status code cheat sheet by heart.
- Every error, even 405, uses the same JSON shape; 405 also sends an `Allow` header.
- Paginate lists: `count`, `page`, `pages`, and `?page=N`.
- Wrapping lists in an object is what lets responses grow without breaking clients.
