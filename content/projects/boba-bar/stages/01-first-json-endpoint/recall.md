## Remember

- An **API** gives other programs data, not pages. An **endpoint** is one of its URLs.
- **JSON** is the shared text format: double quotes, `true`/`false`, `null`, objects and lists.
- `JsonResponse(dict)` turns a dict into JSON, sets `Content-Type: application/json`, and answers `200`.
- Wrap lists in an object (`{"drinks": [...]}`) so the response can grow later.
- One `drink_to_dict` function owns the JSON shape of a drink.
- Money is stored as whole numbers (rupees or paise), never as `float`.
- Windows PowerShell: use `curl.exe`, because `curl` there means `Invoke-WebRequest`.

## Interview questions

<details><summary>What is an API?</summary>

An Application Programming Interface: a defined way for one program to talk to another. For a web API, a client sends an HTTP request to an endpoint (a URL plus a method) and the server answers with a status code and data, usually JSON. The phone app, the website and other services can all use the same API.
</details>

<details><summary>What is the difference between JSON and a Python dict?</summary>

A dict is a Python object that lives in memory. JSON is text that any language can read and send over the network. They look alike, but JSON uses only double quotes, `true`/`false` instead of `True`/`False`, and `null` instead of `None`. `json.dumps` turns a dict into JSON text and `json.loads` turns JSON text back into a dict.
</details>

<details><summary>Why should you never store prices as float?</summary>

Floats are binary approximations, so `0.1 + 0.2` gives `0.30000000000000004`. Small errors add up across thousands of orders. Store money as an integer in the smallest unit (paise or whole rupees), or use `Decimal`.
</details>

<details><summary>What does a status code tell the client?</summary>

How the request went, before the client even reads the body. 2xx means success (`200 OK`), 4xx means the client made a mistake (`404 Not Found`), 5xx means the server failed. Apps decide what to show based on it.
</details>

## Traps

- Returning `JsonResponse(a_list)` without `safe=False` raises `TypeError`. Wrap it in a dict instead.
- Using `get_object_or_404` or `render` in an API view sends HTML. API views always return JSON.
- Forgetting `.order_by(...)`: without it the database may return rows in any order, and the menu jumps around.
