## What you will build

You switch on a new app called `closet`, give it two linked models, and build two pages: a closet home that shows every category with its clothes, and a page for one category. You did the switching-on part for the diary, so it goes fast this time.

The tests check exactly this (everything else is your choice):

| What | Exact contract |
|---|---|
| App | `"closet"` in `INSTALLED_APPS`, and `path("closet/", include("closet.urls"))` in `studio/urls.py`, with `app_name = "closet"` in `closet/urls.py` |
| Model `Category` | `name` (CharField, max_length=50) |
| Model `Item` | `name` (CharField, max_length=100), `color` (CharField, max_length=30), `category` (ForeignKey to Category, `on_delete=models.PROTECT`, `related_name="items"`), `added_at` (DateTimeField, `auto_now_add=True`, like the diary's `created_at`; you will sort by it later) |
| Closet home | `/closet/`, URL name `closet:home`: every category name, and under each one the names of its items |
| Category page | `/closet/categories/<id>/`, URL name `closet:category_detail`: that category's items only; 404 if the id does not exist |
| Deleting | Deleting a category that still has items is refused |

## Steps

1. **Switch on the app.** The `closet` folder is already in your studio (Bloom copied it in). Open `studio/settings.py` and add `"closet",` to `INSTALLED_APPS`, below the "Your apps go below this line" comment, just like `"diary",`.

2. **A first page.** Create `closet/urls.py` with `app_name = "closet"` and one path: `path("", views.home, name="home")`. In `studio/urls.py` add `path("closet/", include("closet.urls")),`. In `closet/views.py` write `home(request)` that renders `closet/home.html`. Create that template at `closet/templates/closet/home.html`: extend `base.html` and put a `<h1>Glow Closet</h1>` in the content block. Start your site and open http://127.0.0.1:8000/closet/ : you should see your heading. Press **Run my checks** now: the first check turns green. ✿

3. **The models.** In `closet/models.py` write `Category` and `Item` with the fields in the table. A starting shape:

   ```python
   class Item(models.Model):
       name = models.CharField(max_length=100)
       color = models.CharField(max_length=30)
       category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="items")
       added_at = models.DateTimeField(auto_now_add=True)
   ```

   Give both a `__str__` (you will thank yourself in the admin). Then save the shape of your data:

   ```sh
   uv run python manage.py makemigrations
   uv run python manage.py migrate
   ```

   Open `closet/migrations/0001_initial.py` and find the line with `ForeignKey`: that is your link.

4. **Fill your closet.** In `closet/admin.py` register both models with `admin.site.register(...)`. Open http://127.0.0.1:8000/admin/ (log in with the admin user you made for the diary; no admin user yet? run `uv run python manage.py createsuperuser`, or use Bloom's createsuperuser helper). Add three categories (Tops, Shoes, Dresses) and five or six items. Notice the item form has a drop-down to pick the category: that is the foreign key.

5. **Show it on the home page.** In `home`, pass `Category.objects.order_by("name")` to the template as `categories`. In the template, loop over the categories, and inside, loop over `category.items.all` to list each item's name (and color, if you like). Reload `/closet/`: your closet, shelf by shelf.

6. **One category's page.** Add `path("categories/<int:pk>/", views.category_detail, name="category_detail")`. The view takes `pk`, fetches the category with `get_object_or_404`, and passes `category.items.order_by("name")` to `closet/category_detail.html`. Then turn each category name on the home page into a link: `{% url 'closet:category_detail' category.pk %}`. Click one: only its clothes show.

7. **See PROTECT work.** In the admin, try to delete a category that has items. Django shows a page saying it cannot, and lists the items in the way. Run your checks.

## Done when

- `/closet/` loads and shows every category with the items inside it.
- `Category` has `name`; `Item` has `name`, `color`, `category` and `added_at`.
- `Item.category` is a ForeignKey to `Category`, and `category.items` lists that category's items.
- Deleting a category that still has items is refused.
- `/closet/categories/<id>/` shows only that category's items, and a missing id gives 404.

## Try it

- Open http://127.0.0.1:8000/closet/ and click a category name.
- In the admin, change an item's category from the drop-down and reload the home page: it moves shelves.
- In the shell (`uv run python manage.py shell`) try `Category.objects.get(name="Tops").items.all()` and `Item.objects.first().category`.

## If you get stuck

- **"The app closet is not switched on yet"**: `"closet",` is missing from `INSTALLED_APPS`, or has a typo, or the comma is missing.
- **"Your models changed, but Django has no migration"**: run `uv run python manage.py makemigrations`, then `migrate`.
- **`TemplateDoesNotExist`**: the template must sit at `closet/templates/closet/home.html` (the app name appears twice), and the view must ask for `"closet/home.html"`.
- **The category page shows every item**: you used `Item.objects.all()`. Use `category.items` instead.
