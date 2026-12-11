## Remember

- **Many-to-many**: many on both sides (an outfit has many items, an item is in many outfits).
- It is stored in a **join table**: one row per link, with two foreign keys (`outfit_id`, `item_id`).
- `models.ManyToManyField(Item, related_name="outfits")` goes on one side only; Django creates the join table in the migration.
- Change links with `.add()`, `.remove()`, `.set([...])`; read with `outfit.items.all()` or `item.outfits.all()`.
- In a ModelForm the field becomes a multiple choice; `forms.CheckboxSelectMultiple` shows tick boxes.
- `form.save()` saves the object and its links. After `form.save(commit=False)` you must call `form.save_m2m()`.
- The outfit pages reuse the diary's patterns: list, detail with `get_object_or_404`, create with GET/POST and redirect.

## Interview questions

<details><summary>How would you store students and the courses they take?</summary>
It is a many-to-many relationship, so I would use three tables: students, courses, and an enrollments join table with a student_id and a course_id, each a foreign key. I would add a unique constraint on the pair so a student cannot enroll in the same course twice. In Django that is a ManyToManyField, which creates the join table for me.
</details>

<details><summary>When would you write your own through model?</summary>
When the link itself has data. For example, an enrollment has a date and a grade, or an item in an outfit has a position. Then I create a model like Enrollment with two foreign keys plus those fields, and point the ManyToManyField at it with through="Enrollment".
</details>

<details><summary>Why does form.save(commit=False) not save many-to-many data?</summary>
A row in the join table needs the id of both objects. With commit=False the main object is not saved yet, so it has no id. Django keeps the chosen links and gives the form a save_m2m() method to call after I save the object myself.
</details>

<details><summary>What is the difference between a ForeignKey and a ManyToManyField?</summary>
A ForeignKey is a column on the "many" side holding one id, so each row links to exactly one other row (one-to-many). A ManyToManyField needs a separate join table because both sides can have many links.
</details>

## Traps

- **Using `get()` on a relationship that can return several rows**: `Outfit.objects.get(items=top)` crashes when the top is in two outfits. Use `top.outfits.all()`.
- **Assigning instead of adding**: `outfit.items = [top]` raises an error. Use `outfit.items.set([top])` or `.add(top)`.
- **`commit=False` without `save_m2m()`**: the outfit saves with no items.
- **Putting the field on both models**: one ManyToManyField is enough; `related_name` gives you the other direction.
