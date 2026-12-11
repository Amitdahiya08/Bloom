## What you will build

Your diary's very first page. You start your studio site from the terminal, switch on the `diary` app, and make http://127.0.0.1:8000/diary/ say hello. Small, but it is a real web page served by your own server.

What Bloom checks:

| Piece | Exactly this |
|---|---|
| App switched on | `"diary"` is in `INSTALLED_APPS` in `studio/settings.py` |
| URL | path `/diary/`, URL name `diary:home` (so `app_name = "diary"` and `name="home"`) |
| Page | `GET /diary/` answers with status `200` |
| Text | the page shows the words `Petal Diary` |

Everything else on the page (your message, extra words) is your choice.

## Steps

1. **Open your terminal.**
   - **Mac**: press Cmd+Space, type `Terminal`, press Enter.
   - **Windows**: press the Windows key, type `PowerShell` (or `Terminal` on Windows 11), press Enter.
   - **Or in VS Code**: press "Open folder" in Bloom, then in VS Code choose *Terminal → New Terminal*. That terminal already starts inside your studio, so you can skip step 2.

   You see a blinking cursor waiting for a command. That is all a terminal is.

2. **Go to your studio folder.** `cd` means "change directory" (directory is another word for folder). Type this and press Enter:

   ```sh
   cd ~/bloom-studio
   ```

   On Windows PowerShell, `cd ~\bloom-studio` works too. (`~` means your home folder. If you picked a different studio folder in Bloom's Settings, use that path.) Now type `ls` and press Enter: you should see `manage.py` in the list. If you do, you are in the right place.

3. **Start your site.**

   ```sh
   uv run python manage.py runserver
   ```

   After a few seconds you see:

   ```text
   Starting development server at http://127.0.0.1:8000/
   Quit the server with CONTROL-C.
   ```

   It also prints a WARNING saying this is a development server. That is normal: it is meant for building on your own computer, which is exactly what you are doing. Open http://127.0.0.1:8000 in your browser. You should see **Your studio is alive**. That page is served by your computer. ✿

4. **Stop it and start it again.** Click the terminal and press **Ctrl+C** (Ctrl, also on a Mac). The server stops and the cursor comes back. Press the Up arrow to get the last command back, and Enter to run it again. Keep it running while you build: when you save a file, it restarts by itself.

   Bloom's **Open my site** button does the same job for you. Use one or the other: only one server can use port 8000 at a time.

5. **Meet your diary app.** Look in your studio folder: Bloom already created a `diary` folder for you, with `views.py`, `models.py` and friends. Engineers make an app with this command (do not run it now, your app already exists):

   ```sh
   uv run python manage.py startapp diary
   ```

6. **Switch the app on.** Open `studio/settings.py`, find `INSTALLED_APPS`, and add `"diary",` on its own line below the comment that says "Your apps go below this line". Press **Run my checks** in Bloom now: your first check turns green. ♡

7. **Write your first view.** In `diary/views.py`, add a function called `home` that takes `request` and returns an `HttpResponse` with some HTML. Make it say `Petal Diary` and anything else you like:

   ```python
   from django.http import HttpRequest, HttpResponse


   def home(request: HttpRequest) -> HttpResponse:
       return HttpResponse("<h1>Petal Diary</h1><p>Your own words here.</p>")
   ```

8. **Give the app its own URL list.** Create a new file `diary/urls.py`. In it, set `app_name = "diary"` and a `urlpatterns` list with one `path()`: the empty path `""`, your `views.home`, and `name="home"`. The lesson's `recipes/urls.py` has the same shape.

9. **Connect it to the front door.** In `studio/urls.py`, below "Your apps go below this line", add:

   ```python
   path("diary/", include("diary.urls")),
   ```

10. **See it.** Open http://127.0.0.1:8000/diary/. Your page is live. Press **Run my checks**.

## Done when

- `"diary"` is in `INSTALLED_APPS`.
- The URL named `diary:home` is `/diary/`.
- Opening `/diary/` gives a page (status 200).
- The page shows the words "Petal Diary".

## Try it

- Open http://127.0.0.1:8000/diary/ and read your page.
- Watch the terminal while you refresh: each refresh prints a line like `"GET /diary/ HTTP/1.1" 200`. That is a request and its status code.
- Open http://127.0.0.1:8000/diary/nope/. Django shows a yellow "Page not found (404)" page listing the paths it knows. Those debug pages are your friends while you build.

## If you get stuck

- **`uv` is not recognised / command not found**: close the terminal and open a new one (new terminals pick up newly installed tools). Still stuck? Use Bloom's **Open my site** button for now.
- **`can't open file ... manage.py`**: you are in the wrong folder. Run `cd ~/bloom-studio` again and check `ls` shows `manage.py`.
- **`Error: That port is already in use.`**: your site is already running, maybe from Bloom's button or another terminal. Stop that one (Ctrl+C, or Stop in Bloom), then try again.
- **`ModuleNotFoundError: No module named 'diary.urls'`**: the file must be named exactly `urls.py` and sit inside the `diary` folder.
