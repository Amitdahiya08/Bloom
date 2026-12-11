---
title: Categories and items
summary: Link two tables with a ForeignKey, so every item knows its category and every category knows its items.
minutes: 7
---

## Why this matters

Your closet is not one big pile. Tops live with tops, shoes with shoes. In Petal Diary every entry stood alone; here every item belongs to a category, and you want to ask both "which category is this dress in?" and "show me everything in Shoes". Linking tables like this is the heart of almost every real app: orders belong to customers, comments belong to posts, bookings belong to users.

## The idea

Quick reminder from Petal Diary: a **model** is a Python class that describes one table, and each object of it is one **row**. Django gives every row a number called its **id** (also written `pk`, "primary key").

To link an item to its category, the item's row stores the category's id in one of its columns. That column is a **foreign key**: a column that holds the id of a row in another table.

**Category table**

| id | name |
|---|---|
| 1 | Tops |
| 2 | Shoes |

**Item table**

| id | name | color | category_id |
|---|---|---|---|
| 1 | Lilac Crop Top | lilac | 1 |
| 2 | White Linen Shirt | white | 1 |
| 3 | Pink Ballet Flats | pink | 2 |

Read the last column: items 1 and 2 are Tops, item 3 is Shoes. This shape is called **one-to-many**: one category has many items, and each item has exactly one category. Notice the foreign key lives on the "many" side. A category cannot hold a list of ids in one cell, but each item can easily hold one id.

```mermaid
erDiagram
    CATEGORY ||--o{ ITEM : "has many"
    CATEGORY {
        int id
        string name
    }
    ITEM {
        int id
        string name
        string color
        int category_id
    }
```

In Django you never write `category_id` yourself. You write one line on the "many" side:

```python
category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="items")
```

and Django creates the column, the link and two handy shortcuts:

- **Forwards**: `item.category` gives you the whole Category object. Django looks it up by id for you.
- **Backwards**: `category.items.all()` gives every item in that category. `related_name="items"` chooses that name. Without it, Django would call it `category.item_set`.

### on_delete: what happens to the children?

If you delete the Shoes category, what should happen to your shoes? Django makes you decide, with `on_delete`:

| on_delete | What happens to the items | Good for |
|---|---|---|
| `CASCADE` | They are deleted too | Comments on a deleted post |
| `PROTECT` | Django refuses to delete the category | Your clothes: never lose them by accident |
| `SET_NULL` | Items stay, their category becomes empty (needs `null=True`) | A post whose author left |

For a closet, `PROTECT` is the kind choice. Deleting a category should never quietly throw away your clothes. Empty it first, then delete it.

## See it in code

A different app, same idea: a recipe book where every recipe belongs to one cuisine.

```python
# kitchen/models.py
from django.db import models


class Cuisine(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self) -> str:
        return self.name


class Recipe(models.Model):
    title = models.CharField(max_length=100)
    cuisine = models.ForeignKey(Cuisine, on_delete=models.PROTECT, related_name="recipes")

    def __str__(self) -> str:
        return self.title
```

Try it in the **Django shell**: a Python prompt that already knows your project. Django 5.2 even imports your models for you.

```sh
uv run python manage.py shell
```

```python
>>> italian = Cuisine.objects.create(name="Italian")
>>> pesto = Recipe.objects.create(title="Pesto Pasta", cuisine=italian)
>>> pizza = Recipe.objects.create(title="Margherita Pizza", cuisine=italian)
>>> pesto.cuisine.name                      # forwards
'Italian'
>>> italian.recipes.all()                   # backwards, thanks to related_name
<QuerySet [<Recipe: Pesto Pasta>, <Recipe: Margherita Pizza>]>
>>> italian.delete()
django.db.models.deletion.ProtectedError: ("Cannot delete some instances of model 'Cuisine'
because they are referenced through protected foreign keys: 'Recipe.cuisine'.", ...)
```

(Your shell prints a longer traceback first; the last line is the one that matters.)

In a template you follow the same links, just without the brackets:

```html
{% for recipe in cuisine.recipes.all %}
  <li>{{ recipe.title }}</li>
{% endfor %}
```

## Clean code corner

Field and relation names are read far more often than they are written. Pick names that make the code read like a sentence.

```python
# Before: short, vague, and the way back is Django's default name
cat = models.ForeignKey(Category, on_delete=models.CASCADE)
shoes.item_set.all()

# After: says what it is, and reads like English both ways
category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="items")
shoes.items.all()
```

Also: name the field `category`, not `category_id`. Django adds `_id` to the column itself, and `item.category` should give you a category, not a number.

> [!CLEAN]
> Name things so the code reads like a sentence: `shoes.items.all()` beats `shoes.item_set.all()`.

## Interview corner

> [!INTERVIEW]
> "A foreign key is a column that stores the id of a row in another table. It gives me a one-to-many relationship, and on_delete decides what happens to the children when the parent is deleted."

Questions you may hear:

- What is a foreign key, and what is a one-to-many relationship? Give an example.
- Which table holds the foreign key column in a one-to-many relationship, and why?
- What is the difference between `CASCADE`, `PROTECT` and `SET_NULL`? When would you pick each?

## Remember

- A foreign key is a column holding the id of a row in another table. It lives on the "many" side.
- `models.ForeignKey(Other, on_delete=..., related_name=...)` creates it for you.
- `item.category` goes forwards; `category.items.all()` goes backwards.
- `on_delete` is a real decision: `PROTECT` refuses, `CASCADE` deletes the children, `SET_NULL` empties the link.
- In templates, drop the brackets: `{% for item in category.items.all %}`.
