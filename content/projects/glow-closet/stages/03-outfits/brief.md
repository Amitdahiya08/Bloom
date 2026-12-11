## What you will build

An outfit planner. An `Outfit` has a name and many items, and one item can star in many outfits. You build a list of your outfits, a page for each one, and a form with tick boxes to plan a new one.

The tests check exactly this:

| What | Exact contract |
|---|---|
| Model `Outfit` | `name` (CharField, max_length=100), `items` (ManyToManyField to Item, `related_name="outfits"`) |
| Form | `OutfitForm` in `closet/forms.py`, a ModelForm with fields `name` and `items` |
| Outfit list | `/closet/outfits/`, URL name `closet:outfit_list`: each outfit's name and the names of its items |
| Outfit page | `/closet/outfits/<id>/`, URL name `closet:outfit_detail`: that outfit's items; 404 if missing |
| New outfit | `/closet/outfits/new/`, URL name `closet:outfit_create`: GET shows a form listing your items; a valid POST (`name`, `items`) saves the outfit with its items and redirects (302) to its page |

## Steps

1. **The model.** In `closet/models.py`, below `Item`, add `Outfit` with `name` and `items = models.ManyToManyField(Item, related_name="outfits")`, plus a `__str__`. Run `makemigrations` and `migrate`. Open the new migration file: Django describes the join table for you. Register `Outfit` in `closet/admin.py`, then create one outfit in the admin (hold Ctrl or Cmd to pick several items).

2. **The list.** Add `path("outfits/", views.outfit_list, name="outfit_list")` and a view that passes `Outfit.objects.order_by("name")` to `closet/outfit_list.html`. In the template, show each outfit's name, and inside, loop over `outfit.items.all` to list its items. Open http://127.0.0.1:8000/closet/outfits/ and run your checks.

3. **One outfit's page.** Add `path("outfits/<int:pk>/", views.outfit_detail, name="outfit_detail")`, a view with `get_object_or_404`, and a template that lists `outfit.items.all`. Link each name on the list page to it. Bonus: next to each item, show in how many outfits it appears with `{{ item.outfits.count }}`.

4. **The form.** Create `closet/forms.py`:

   ```python
   from django import forms

   from closet.models import Outfit


   class OutfitForm(forms.ModelForm):
       class Meta:
           model = Outfit
           fields = ["name", "items"]
           widgets = {"items": forms.CheckboxSelectMultiple}
   ```

5. **The create page.** Add `path("outfits/new/", views.outfit_create, name="outfit_create")`. (Putting fixed paths like `new/` before `<int:pk>/` is a good habit, although here they cannot clash: `new` is not a number.) Write `outfit_create` exactly like the diary's create view: on POST, validate, `form.save()`, redirect to `closet:outfit_detail`; on GET, an empty form. The template needs `method="post"`, `{% csrf_token %}` and `{{ form.as_p }}`. Add a "Plan a new outfit" link on the list page. Plan an outfit with tick boxes and press Save: you land on its page.

6. **See both directions.** Put the same item in two outfits and look at the "in N outfits" count. Run your checks.

## Done when

- `Outfit` has a `name` and `items`, a ManyToManyField to `Item` with `related_name="outfits"`.
- One item can be in many outfits, and `item.outfits.all()` lists them.
- `/closet/outfits/` shows each outfit with its items.
- `/closet/outfits/<id>/` shows one outfit's items, and 404 for a missing id.
- `/closet/outfits/new/` shows a form, and posting it saves the outfit with its items, then redirects to its page.

## Try it

- Plan three outfits that share your favourite item, then open that item's outfits in the shell: `Item.objects.get(name="...").outfits.all()`.
- Edit an outfit in the admin and untick an item: the outfit page updates, and the item is still in your closet (only the link was removed).
- In the shell: `Outfit.items.through.objects.count()` counts the rows in the join table.

## If you get stuck

- **The outfit saves without items**: you used `form.save(commit=False)` and forgot `form.save_m2m()`. Plain `form.save()` saves both.
- **`TypeError: Direct assignment to the forward side of a many-to-many set is prohibited`**: use `outfit.items.set([...])` or `.add(...)`, not `outfit.items = [...]`.
- **403 Forbidden when you press Save**: the form is missing `{% csrf_token %}`.
- **Nothing shows under an outfit**: in templates it is `outfit.items.all` (no brackets), and the outfit needs items ticked.
