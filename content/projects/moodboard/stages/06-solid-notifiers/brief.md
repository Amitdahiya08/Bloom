## What you will build

Board sharing: the owner of a board can share it with another user, who gets a notification. The way of notifying is pluggable: in the app or by email today, anything tomorrow, without touching the sharing code. And you prove it with a fake notifier in your own tests.

| Piece | Contract |
|---|---|
| `Notification` model (`pins/models.py`) | `user` (ForeignKey to the user model, `CASCADE`, `related_name="notifications"`), `message` (CharField, max 255), `created_at` (`auto_now_add`) |
| `pins/notifications.py` | `Notifier(ABC)` with `@abstractmethod notify(self, user, message)`; `InAppNotifier(Notifier)` creates a `Notification`; `EmailNotifier(Notifier)` sends one email to `user.email` with the message in the body (`send_mail`) |
| `pins/services.py` | `share_board(board, recipient, notifier)` calls `notifier.notify(recipient, message)` once; the message names the board. It must not mention `EmailNotifier`, `InAppNotifier`, `send_mail` or `Notification.objects` |
| `BoardViewSet` | class attribute `notifier: Notifier = InAppNotifier()` and a `share` action |
| `POST /api/pins/boards/<id>/share/` with `{"to": "<username>"}` | 200 `{"shared_with": "<username>"}`, using `share_board(board=..., recipient=..., notifier=self.notifier)`. Unknown username: 400. Not the owner: 403. Someone else's private board: 404 |
| `pins/tests.py` | a fake notifier class that inherits from `Notifier`, and a test that passes it to `share_board`; at least 4 tests in total |

Bloom calls `share_board` with keyword arguments: `share_board(board=..., recipient=..., notifier=...)`.

## Steps

1. **The model.** Add `Notification` to `pins/models.py`, then `makemigrations` and `migrate`. Register it in the admin.

2. **The interface and two notifiers.** Create `pins/notifications.py`. Write `Notifier` as an abstract base class (the lesson shows it), then `InAppNotifier` and `EmailNotifier`. Try them in the shell:

   ```python
   >>> from django.contrib.auth.models import User
   >>> from pins.notifications import InAppNotifier, Notifier
   >>> InAppNotifier().notify(User.objects.first(), "Hello from the shell")
   >>> Notifier()
   ```

   The first line creates a notification (look in the admin). The last line fails with `TypeError: Can't instantiate abstract class Notifier...`: the interface cannot be used on its own, exactly as intended.

3. **The business rule.** Create `pins/services.py` with `share_board`. It builds a message such as `riya shared the board "Lilac bedroom" with you.` and calls `notifier.notify(recipient, message)`. That is all: it does not know or care *how* the message travels.

4. **The endpoint.** In `pins/serializers.py` add a small `ShareSerializer(serializers.Serializer)` with one field:

   ```python
   to = serializers.SlugRelatedField(slug_field="username", queryset=User.objects.all())
   ```

   It turns a username into a `User`, and answers 400 for unknown names on its own. In `BoardViewSet`, add the `notifier` class attribute and:

   ```python
   @action(detail=True, methods=["post"], serializer_class=ShareSerializer)
   def share(self, request, pk=None):
       board = self.get_object()  # 404 or 403, thanks to get_queryset and IsOwnerOrReadOnly
       ...
   ```

   Validate with `self.get_serializer(data=request.data)`, call `share_board(...)` with `self.notifier`, and return `Response({"shared_with": recipient.username})`. The router adds the URL for you.

5. **See it.** Share one of your boards with your second account in the browsable API (`/api/pins/boards/<id>/share/` shows a form). Optional but lovely: show the last few `request.user.notifications.all()` on the `/pins/` home page, then log in as the second account and read "riya shared the board ..." ♡

6. **Your fake.** In `pins/tests.py` write a `FakeNotifier(Notifier)` that appends every `(user, message)` to a list, and a test that calls `share_board(board=..., recipient=..., notifier=FakeNotifier())` and asserts one message was recorded for the right user and names the board. Run `uv run python manage.py test pins`.

7. **Feel the Open/Closed win.** Change `notifier` on the viewset to `EmailNotifier()`. Nothing else changes. (To see the email while developing, add `EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"` to your settings: the email is printed in the terminal running your site, if the user has an email address.) Switch back to `InAppNotifier()`.

## Done when

- `Notifier` is abstract, and `EmailNotifier` and `InAppNotifier` implement it
- `InAppNotifier` saves a `Notification`; `EmailNotifier` sends one email to the user's address
- `share_board` uses only the notifier it is given, and `services.py` names no concrete notifier
- `POST /api/pins/boards/<id>/share/` answers 200 with `{"shared_with": ...}` and the recipient gets an in-app notification
- Swapping `BoardViewSet.notifier` changes how sharing notifies, with no other edits
- Unknown recipient gives 400, and only the owner may share (403)
- `pins/tests.py` has a fake notifier and a test that uses it with `share_board`

## Try it

- Share a board, then open http://127.0.0.1:8000/admin/ and look at **Notifications**.
- Share with a username that does not exist and read DRF's 400 answer: `{"to": ["Object with username=... does not exist."]}`.

## If you get stuck

- **`TypeError: Can't instantiate abstract class InAppNotifier`**: the subclass is missing `notify`, or its name is misspelled. It must be exactly `def notify(self, user, message)`.
- **Circular import errors**: `pins/notifications.py` may import from `pins.models`, but `pins/models.py` must not import from `pins.notifications`.
- **The share URL is 404 for your own board**: check `@action(detail=True, methods=["post"])` and that the method is named `share`.
- **The fake in Bloom's check is ignored**: the view must pass `self.notifier` to `share_board`, not create `InAppNotifier()` inside `share`.
