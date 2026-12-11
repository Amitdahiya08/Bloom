## Remember

- The web is **request and response**. The browser asks for a URL; the server answers with HTML and a status code (`200` OK, `404` not found, `500` server error).
- Django's path for every request: `studio/urls.py` → your app's `urls.py` → a **view** function → an `HttpResponse`.
- A **project** is the whole site (your studio). An **app** is one feature folder (`diary`). Switch apps on in `INSTALLED_APPS`.
- `include("diary.urls")` hands every path that starts with `diary/` to the app's own URL list.
- `app_name = "diary"` plus `name="home"` gives the URL the name `diary:home`, so code can find it without typing the path.
- `uv run python manage.py runserver` starts your site at http://127.0.0.1:8000. Ctrl+C stops it. The Up arrow brings back your last command.

## Interview questions

<details><summary>What happens when you type a URL into the browser and press Enter?</summary>

The browser finds the server for that site name and sends it an HTTP request, for example `GET /diary/`. In Django, the request goes through the URL configuration (`urls.py`), which picks a view. The view runs Python code and returns an `HttpResponse`. Django sends that back with a status code, and the browser draws the HTML. (In a bigger interview you can add DNS, which turns the site name into an IP address, and HTTPS, which encrypts the conversation.)

</details>

<details><summary>What is the difference between a Django project and an app?</summary>

A project is the whole website: settings, the root URL configuration, and the list of installed apps. An app is a self-contained feature, like a diary or a blog, with its own models, views, templates and URLs. One project holds many apps, and a well-made app can be reused in another project.

</details>

<details><summary>What is a view in Django?</summary>

A Python function (or class) that receives an `HttpRequest` and returns an `HttpResponse`. It is where the logic for one page or endpoint lives: read the request, fetch data if needed, and build the response.

</details>

<details><summary>What do the status codes 200, 404 and 500 mean?</summary>

`200 OK`: the request worked. `404 Not Found`: there is nothing at that URL (or the object does not exist). `500 Internal Server Error`: the server's code crashed. Codes in the 4xx range mean the client asked for something wrong; 5xx means the server failed.

</details>

## Traps

- Forgetting `include()` in `studio/urls.py`: your app's URLs exist but nothing leads to them.
- Returning a plain string from a view instead of `HttpResponse(...)`: Django raises an error.
- Running `runserver` outside the studio folder: Python cannot find `manage.py`.
- Starting a second server while one is already running: "That port is already in use".
