## Remember

- A **foreign key** is a column that stores the id of a row in another table.
- **One-to-many**: one category has many items, each item has one category. The foreign key lives on the "many" side (Item).
- `models.ForeignKey(Category, on_delete=..., related_name="items")` creates the `category_id` column for you.
- Forwards: `item.category`. Backwards: `category.items.all()`. Without `related_name` it is `category.item_set.all()`.
- `on_delete`: `PROTECT` refuses, `CASCADE` deletes the children too, `SET_NULL` empties the link (needs `null=True`).
- Templates follow relationships without brackets: `{% for item in category.items.all %}`.
- Switching on an app is always the same two moves: `INSTALLED_APPS` plus an `include()` in `studio/urls.py`.

## Interview questions

<details><summary>What is a foreign key? Give an example.</summary>
A foreign key is a column in one table that holds the primary key (id) of a row in another table, which links the two rows. For example, each item in my closet app has a category_id column pointing at its category. The database can also check that the id really exists, so an item can never point at a category that is not there.
</details>

<details><summary>In a one-to-many relationship, which table holds the foreign key, and why?</summary>
The "many" side. Each item has exactly one category, so it can store one id in one column. The category would need a list of item ids, and a relational table cell holds one value, not a growing list.
</details>

<details><summary>What is the difference between CASCADE, PROTECT and SET_NULL?</summary>
They decide what happens to the child rows when the parent is deleted. CASCADE deletes the children too, which suits comments on a deleted post. PROTECT refuses to delete the parent while children exist, which suits anything you would hate to lose by accident. SET_NULL keeps the children and empties their link, which needs null=True on the field and suits things like a post whose author account was removed.
</details>

<details><summary>What does related_name do in Django?</summary>
It names the reverse relationship, the way back from the parent to its children. With related_name="items" I write category.items.all() instead of Django's default category.item_set.all(). It makes queries and templates read naturally.
</details>

## Traps

- **Forgetting `makemigrations`** after changing models. Bloom stops at the "migrations" phase and tells you; run `uv run python manage.py makemigrations` and then `migrate`.
- **Brackets in templates**: `category.items.all()` is Python; in a template it is `category.items.all`.
- **Naming the field `category_id`**: Django would then create a column called `category_id_id`. Name it `category`.
- **Using `Item.objects.all()` on the category page**: that shows every item. Use `category.items`.
