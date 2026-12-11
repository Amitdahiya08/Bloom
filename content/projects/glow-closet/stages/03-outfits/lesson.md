---
title: Outfits
summary: Model a many-to-many relationship, see the hidden join table Django builds, and save it from a form with tick boxes.
minutes: 7
---

## Why this matters

An outfit is a few items worn together: a crop top, a skirt, white sneakers. But your favourite crop top is in five different outfits. A foreign key cannot describe that, because it points at exactly one thing. This shape is everywhere in real apps: students and courses, songs and playlists, products and tags. Interviewers love asking how it is stored.

## The idea

Two relationships side by side:

- **One-to-many** (last stages): an item has *one* category; a category has many items.
- **Many-to-many**: an outfit has *many* items, and an item is in *many* outfits.

Where would the link column go? Not in the Outfit row (it would need a list of item ids) and not in the Item row (a list of outfit ids). Neither side can hold it. So the database uses a third table, a **join table** (also called a junction or through table). Each row of the join table is one link: "this outfit contains this item".

```mermaid
erDiagram
    OUTFIT ||--o{ OUTFIT_ITEMS : "has"
    ITEM ||--o{ OUTFIT_ITEMS : "appears in"
    OUTFIT_ITEMS {
        int outfit_id
        int item_id
    }
```

| outfit_id | item_id | meaning |
|---|---|---|
| 1 | 4 | Brunch Date has the crop top |
| 1 | 7 | Brunch Date has the skirt |
| 2 | 4 | Errand Run also has the crop top |

Look at it closely: the join table is just two foreign keys. A many-to-many is two one-to-manys meeting in the middle.

In Django you write one line, and Django builds the join table for you:

```python
items = models.ManyToManyField(Item, related_name="outfits")
```

You put the field on **one** side only, whichever reads most naturally ("an outfit has items"). The other side gets the way back through `related_name`: `item.outfits.all()`.

Instead of assigning, you add and remove links:

| You write | What happens in the join table |
|---|---|
| `outfit.items.add(top, skirt)` | adds two rows |
| `outfit.items.remove(skirt)` | deletes one row |
| `outfit.items.set([top, sneakers])` | makes the rows match exactly this list |
| `outfit.items.all()` | the outfit's items |
| `top.outfits.all()` | every outfit that uses the top |

### Forms with many-to-many

A ModelForm turns a ManyToManyField into a multiple-choice field: by default a list box where you hold Ctrl to pick several. Tick boxes are friendlier:

```python
widgets = {"items": forms.CheckboxSelectMultiple}
```

When the form is valid, `form.save()` saves the outfit **and** its links. One trap: if you call `form.save(commit=False)` (to change something before saving), the links are not saved yet, because a join table row needs the outfit's id, and the outfit has no id until it is saved. Then you must call `form.save_m2m()` yourself after `outfit.save()`.

## See it in code

The recipe book: a recipe uses many ingredients, and garlic is in many recipes.

```python
class Ingredient(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self) -> str:
        return self.name


class Recipe(models.Model):
    title = models.CharField(max_length=100)
    ingredients = models.ManyToManyField(Ingredient, related_name="recipes")
    # (cuisine and __str__ as before)
```

```python
>>> pesto = Recipe.objects.get(title="Pesto Pasta")
>>> masala = Recipe.objects.get(title="Pasta Masala")
>>> basil = Ingredient.objects.create(name="Basil")
>>> garlic = Ingredient.objects.create(name="Garlic")
>>> pesto.ingredients.add(basil, garlic)
>>> masala.ingredients.add(garlic)
>>> pesto.ingredients.all()
<QuerySet [<Ingredient: Basil>, <Ingredient: Garlic>]>
>>> garlic.recipes.all()
<QuerySet [<Recipe: Pesto Pasta>, <Recipe: Pasta Masala>]>
>>> Recipe.ingredients.through._meta.db_table
'kitchen_recipe_ingredients'
```

That last line peeks at the join table Django made: `kitchen_recipe_ingredients`, with columns `id`, `recipe_id` and `ingredient_id`. You never wrote it, but it is in your migration and in your database.

A form for it, with tick boxes:

```python
class RecipeForm(forms.ModelForm):
    class Meta:
        model = Recipe
        fields = ["title", "ingredients"]
        widgets = {"ingredients": forms.CheckboxSelectMultiple}
```

## Clean code corner

When you first meet "a list of things", it is tempting to squeeze it into a text field:

```python
# Before: a list hidden inside text
class Outfit(models.Model):
    name = models.CharField(max_length=100)
    item_names = models.TextField()  # "Lilac Crop Top, Pleated Skirt"

# After: a real relationship
class Outfit(models.Model):
    name = models.CharField(max_length=100)
    items = models.ManyToManyField(Item, related_name="outfits")
```

With the text version, renaming the crop top breaks every outfit, a typo creates a "new" item, and "which outfits use this top?" means scanning every outfit's text. With the relationship, each fact is stored once and the database can answer questions about it.

> [!CLEAN]
> Store each fact once, in a shape the database understands. Lists belong in relationships, not in text.

## Interview corner

> [!INTERVIEW]
> "A many-to-many relationship is stored as a join table with two foreign keys, one to each side. Django creates it for me from a ManyToManyField."

Questions you may hear:

- How would you store students and the courses they take in a relational database?
- When would you write your own `through` model instead of letting Django create the join table?
- Why does `form.save(commit=False)` not save many-to-many data?

## Remember

- Many-to-many: many on both sides. It needs a third table, the join table.
- `models.ManyToManyField(Item, related_name="outfits")` on one side only; Django builds the join table.
- Change links with `.add()`, `.remove()` and `.set()`; read them with `.all()` from either side.
- `forms.CheckboxSelectMultiple` turns the choice into tick boxes.
- `form.save()` saves the links too; after `commit=False`, call `form.save_m2m()`.
