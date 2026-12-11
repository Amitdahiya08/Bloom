---
title: "Tidy up: Single Responsibility"
summary: Give every piece of code one job. Move the closet's rules into services.py, keep views thin, and name things so they explain themselves.
minutes: 8
---

## Why this matters

Open your `item_list` view. It reads the URL, hides the laundry, filters by color, searches two fields, checks the sort, sorts, paginates and renders. That is a lot of jobs for one function. Soon you will build JSON APIs, and the same search will be needed there. Copy and paste it, and the day you change the laundry rule you will fix it in one place and forget the other. Clean structure is what separates "it works" from "a team can work on it", and interviewers ask about it all the time.

## The idea

The **Single Responsibility Principle** (the S in SOLID, a famous set of five design principles) says: a function, class or file should have **one reason to change**. Not "one line", but one job, one kind of decision.

Ask of each line: *if this changed, who asked for the change?*

- "Search should also look at colors" is a closet rule. Shop logic.
- "Show 20 items per page" or "the URL parameter is called q" is about the web page.
- "Add a price field" is about the shape of the data.

Different reasons, so they belong in different places. Django already gives you most of the places; the one it does not give you is a home for your app's own rules. Engineers usually call it `services.py`: a plain Python file with plain functions. Nothing magic, Django does not even know it exists.

```mermaid
flowchart LR
    A["urls.py: which view?"] --> B["views.py: read request, render page"]
    B --> C["forms.py: clean the input"]
    B --> D["services.py: the closet's rules"]
    C --> D
    D --> E["models.py: shape of the data"]
```

| File | Its one job |
|---|---|
| `views.py` | HTTP: read the request, call a service, return a response |
| `forms.py` | Turn form input into clean Python values and show errors |
| `services.py` | Business logic: the rules of *your* closet |
| `models.py` | What the data looks like, and rules the database enforces |

A view that only reads the request, calls one service and renders is called a **thin view**. You can read it in five seconds.

### Three habits that come with it

- **DRY** ("Don't Repeat Yourself"): every rule lives in exactly one place. The laundry rule is written once, in `services.py`, and both the item search and the outfit check use it.
- **Names that tell the truth**: a function name says what it gives back or does. `filter_items` returns items. `outfit_problems` returns a list of problems. `process()`, `handle()` and `do_stuff()` tell the reader nothing.
- **Small functions**: if a function needs a comment saying "now we do the second thing", the second thing wants to be its own function.

### Why it pays off

- **Testable**: you can test `filter_items(color="pink")` by calling it, with no requests, URLs or templates.
- **Reusable**: an API view, a nightly job or the shell can call the same function.
- **Safe to change**: change the rule in one place, and every page follows.

## See it in code

The recipe book's search view, before:

```python
def recipe_list(request):
    query = request.GET.get("q", "").strip()
    recipes = Recipe.objects.exclude(is_spicy=True)
    if query:
        recipes = recipes.filter(
            Q(title__icontains=query) | Q(cuisine__name__icontains=query)
        )
    recipes = recipes.order_by("title")
    return render(request, "kitchen/recipe_list.html", {"recipes": recipes, "query": query})
```

After: the rule moves out, the view keeps only web work.

```python
# kitchen/services.py
def search_recipes(query: str = "") -> QuerySet[Recipe]:
    """Mild recipes whose title or cuisine contains the text, A to Z."""
    recipes = Recipe.objects.exclude(is_spicy=True)
    if query:
        recipes = recipes.filter(Q(title__icontains=query) | Q(cuisine__name__icontains=query))
    return recipes.order_by("title")
```

```python
# kitchen/views.py
from kitchen import services


def recipe_list(request: HttpRequest) -> HttpResponse:
    query = request.GET.get("q", "").strip()
    recipes = services.search_recipes(query=query)
    return render(request, "kitchen/recipe_list.html", {"recipes": recipes, "query": query})
```

And now the rule can be checked from the shell, with no browser:

```python
>>> from kitchen import services
>>> services.search_recipes(query="pasta")
<QuerySet [<Recipe: Pesto Pasta>]>
```

(Pasta Masala is spicy, so the "mild recipes" rule hides it.)

A form can lean on a service too. It keeps its own job, turning problems into form errors, and leaves the deciding to the service:

```python
def clean_ingredients(self):
    ingredients = self.cleaned_data["ingredients"]
    problems = services.recipe_problems(ingredients)
    if problems:
        raise forms.ValidationError(problems)  # a list shows every message
    return ingredients
```

## Clean code corner

Naming is the cheapest clean-code win there is. A name is a promise about what the code does.

```python
# Before: what does it return? what is x? what is "data"?
def get_data(x, s):
    ...

items = get_data(request.GET.get("color"), request.GET.get("sort"))

# After: the call reads like a sentence
def filter_items(color: str = "", query: str = "", sort: str = "name") -> QuerySet[Item]:
    ...

items = filter_items(color="pink", sort="newest")
```

Type hints (`color: str`, `-> QuerySet[Item]`) are part of the name: they tell the reader what goes in and what comes out, and your editor checks them for you.

> [!CLEAN]
> One function, one job, one honest name. If you cannot name it without "and", split it.

## Interview corner

> [!INTERVIEW]
> "I keep views thin: they handle HTTP and call a service function, and the business rules live in one place where I can test and reuse them. That is the Single Responsibility Principle."

Questions you may hear:

- What is the Single Responsibility Principle? Give an example from your own code.
- Where do you put business logic in a Django project, and why not in the views?
- What does DRY mean? Is repeating code ever acceptable?

## Remember

- Single Responsibility: one reason to change per function, class or file.
- Views do web work; forms clean input; `services.py` holds your app's rules; models hold the data's shape.
- A thin view: read the request, call a service, render.
- DRY: each rule lives in exactly one place.
- Honest names and type hints make code explain itself; a function you cannot name without "and" wants splitting.
