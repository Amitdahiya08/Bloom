---
title: Mine, not yours
summary: Authorization, ownership, and when a stranger should get a 404 instead of a 403.
minutes: 7
---

## Why this matters

Logging in tells the site *who* you are. It says nothing about *what* you may touch. If board 12 is Meera's private board and Riya simply types `/pins/boards/12/` into her address bar, the site must not show it. This kind of bug, where changing a number in a URL shows someone else's data, is one of the most common security bugs in real products, and interviewers love to ask how you prevent it.

## The idea

**Authorization** means deciding what a logged-in user is allowed to do. It always comes after authentication:

1. **Authentication**: who are you? (stage 1)
2. **Authorization**: may *you* do *this* to *this thing*?

The usual way to answer is **ownership**: every board has an `owner`, a ForeignKey to `User`. A board is hers if `board.owner == request.user`.

Moodboard has one more twist: a board can be **public**. Then the rules are:

| Who | Private board | Public board |
|---|---|---|
| The owner | see and change | see and change |
| Anyone else | not even know it exists | see, but not change |

### 404 or 403?

When a stranger asks for something, you have two honest answers:

- **404 Not Found**: "there is nothing here for you". Use it when she should not even learn that the thing exists. If private boards answered 403, anyone could try ids 1, 2, 3... and count your users' secret boards.
- **403 Forbidden**: "this exists, and you may not do that". Use it when she can already see the thing, like Meera's public board, and tries to change it. Pretending it does not exist would just be confusing.

```mermaid
flowchart TD
    A[Request for board 12] --> B{Logged in?}
    B -- no --> C[302 to the login page]
    B -- yes --> D{Her own, or public?}
    D -- no --> E[404 Not Found]
    D -- yes --> F{Wants to change it?}
    F -- no --> G[200 show it]
    F -- yes --> H{She is the owner?}
    H -- yes --> G
    H -- no --> I[403 Forbidden]
```

### Look it up among the things she may see

The safest habit: never fetch "board 12" and then check. Fetch "board 12 *among the boards this user may see*". `get_object_or_404` accepts a QuerySet (a lazy, filterable list of rows) as well as a model, so the permission check and the lookup become one step, and a forgotten `if` cannot leak anything.

To say "her own OR public" you need a **`Q` object**, which you met in Glow Closet: `Q(owner=user) | Q(is_public=True)`.

### The owner comes from the login, never from the form

If your board form had an `owner` field, anyone could POST `owner=7` and create boards in someone else's name. So the form lists only `name` and `is_public`, and the view sets the owner itself with `commit=False`, a trick you know from Petal Diary.

## See it in code

A recipe box where recipes can be shared. Different app, same pattern:

```python
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404

from recipes.models import Recipe


def get_visible_recipe(user, pk: int) -> Recipe:
    """Her own recipes and shared ones. Anything else is a 404."""
    visible = Recipe.objects.filter(Q(owner=user) | Q(is_shared=True))
    return get_object_or_404(visible, pk=pk)


def get_editable_recipe(user, pk: int) -> Recipe:
    """404 if she cannot see it, 403 if she can see it but it is not hers."""
    recipe = get_visible_recipe(user, pk)
    if recipe.owner != user:
        raise PermissionDenied("Only the owner can edit this recipe.")
    return recipe
```

Raising `PermissionDenied` anywhere in a view makes Django answer **403**, just like raising `Http404` (or calling `get_object_or_404`) answers 404.

And the create view never trusts the form with the owner:

```python
@login_required
def recipe_create(request):
    form = RecipeForm(request.POST or None)  # fields = ["title", "is_shared"]
    if request.method == "POST" and form.is_valid():
        recipe = form.save(commit=False)
        recipe.owner = request.user
        recipe.save()
        return redirect("recipes:detail", pk=recipe.pk)
    return render(request, "recipes/form.html", {"form": form})
```

`request.POST or None` gives an empty, unbound form on GET and a filled one on POST, so one line covers both.

## Clean code corner

> [!CLEAN]
> Write each rule once, in a function with a name that says the rule.

Before, the same check is copied into every view, and one copy is already wrong:

```python
def board_detail(request, pk):
    board = get_object_or_404(Board, pk=pk)
    if board.owner != request.user and not board.is_public:
        raise Http404

def pin_create(request, pk):
    board = get_object_or_404(Board, pk=pk)
    if board.owner != request.user:  # forgot the private case: should be 404, not 403
        raise PermissionDenied
```

After, two small named helpers, `get_visible_board(user, pk)` and `get_own_board(user, pk)`, hold the rules, and each view is one readable line. When the rules change (say, boards shared with friends), you change one function.

## Interview corner

> [!INTERVIEW]
> "Authentication is who you are, authorization is what you may do. I scope every query to what the user may see, and answer 404 when she should not even know the object exists."

Questions you may be asked:

- What is an IDOR (insecure direct object reference) and how do you prevent it?
- When would you return 404 instead of 403 for something a user may not access?
- Why should the owner of a new object never come from the request body?

## Remember

- Authorization = what a logged-in user may do. It comes after authentication.
- Give objects an `owner` ForeignKey and set it from `request.user`, never from the form.
- Look objects up *among what she may see*: `get_object_or_404(queryset, pk=pk)`.
- 404 when she must not know it exists; 403 (`raise PermissionDenied`) when she can see it but may not change it.
