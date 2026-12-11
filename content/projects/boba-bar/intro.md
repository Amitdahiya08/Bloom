## The story

A little bubble-tea shop around the corner wants a phone app. Customers will scroll the menu, tap "Taro Milk Tea, two please", and pick it up ten minutes later. Someone else is building the app's screens. Your job is the part behind the screens: the **API**, the service that the app talks to, to read the menu and place orders.

Until now your Django views returned web pages for people to read. This time they return **data** for other programs to read. No templates, no HTML: just JSON, status codes and HTTP methods. You will write all of it by hand, with Django's `JsonResponse`, so you understand every byte that goes over the wire. In the next level you will meet Django REST Framework, and you will recognise exactly what it is doing for you. ✿

## What you will build

The Boba Bar API, living at `/api/boba/` in your studio:

| Method and path | What it does |
|---|---|
| `GET /api/boba/drinks/` | The menu, with search, filters and pages |
| `POST /api/boba/drinks/` | Add a drink |
| `GET`, `PATCH`, `DELETE /api/boba/drinks/<id>/` | Read, change or remove one drink |
| `POST /api/boba/orders/` | Place an order with several drinks; the server works out the bill |
| `GET /api/boba/orders/<id>/` | Read an order back |

You will call it from your browser, from the terminal with `curl` (on Mac and on Windows), and from a tiny Python script. By the end, the code is split the way a real team would split it: views that only orchestrate, with validation, JSON shapes and business rules each in their own file.

This is the last project of your first level. Finish it and you earn your first title: **Entry-level Software Engineer**. ♡

## What you will be able to do

- Explain what an API is, what JSON is, and how a request and a response travel
- Use GET, POST, PATCH and DELETE for what each one means, and answer with the right status code (200, 201, 204, 400, 404, 405)
- Try any API from the terminal with `curl`, on Mac and on Windows
- Validate input carefully, and never trust a price sent by a client
- Save an order and all of its lines together, or not at all, with `transaction.atomic`
- Design endpoints with clean names, consistent errors, filters and pagination
- Keep API code clean: thin views, with validation, serialisation and services in their own places
