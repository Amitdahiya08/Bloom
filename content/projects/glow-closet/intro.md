## The story

Your diary is live, it saves to a real database, and you can create, edit and delete entries. That is a complete web app, and you built it. ✿

Now open your wardrobe. Tops, dresses, shoes, that jacket you forgot you owned. Glow Closet is your closet as a website: every piece of clothing sorted into categories, a search box that finds "anything pink" in a second, and an outfit planner where one crop top can star in five different looks.

Petal Diary had one table. Real apps have many tables that point at each other: orders and customers, songs and playlists, bookings and users. In this project your data gets **relationships**, and you learn the habits that make code easy to read and change. This is the work backend engineers do every day.

## What you will build

A closet planner at `/closet/`, inside your studio:

- **Categories and items**: every item belongs to one category, and every category lists its items.
- **Search and filters**: `/closet/items/?color=pink&q=dress` finds exactly what you asked for.
- **Outfits**: pick items with tick boxes; one item can be in many outfits.
- **Rules**: no duplicate categories, no negative prices, no outfit of one sock, nothing from the laundry.
- **Pages**: ten items at a time, sorted by name or newest first.
- **A tidy-up**: you move the closet's rules into their own file, so every piece of code has one job.

## What you will be able to do

- Link tables with a ForeignKey (one-to-many) and a ManyToManyField (many-to-many), and say what happens when something is deleted
- Read a URL's query string and turn it into database filters, including "this OR that" searches
- Protect your data with form validation, unique fields and database constraints, and explain why you need all three
- Split long lists into pages with a safe, stable sort order
- Explain the Single Responsibility Principle and show it in your own code, a favourite interview topic
