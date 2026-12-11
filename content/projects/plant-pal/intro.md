## The story

Your windowsill has turned into a jungle. Monty the monstera lives in the kitchen, Fernanda the fern sulks in the bathroom, and Spike the cactus has survived two months of being forgotten. Plant Pal is the app that remembers for you: which plant lives where, when each one last had a drink, and who is thirsty today.

It starts small, like every real product. Then it grows the way real products grow: more plants, more pages, more people opening them. Pages get slow, the same numbers get computed again and again, and someone has to send the reminders every morning. This project is about the work that happens *after* a feature works: making it fast, making it run on its own, and making the code easy to change. That is the work product companies hire for.

## What you will build

- A plant list at `/plants/` that stays fast whether you have 2 plants or 2,000.
- A room stats page at `/plants/stats/` where the database does the counting and averaging for you.
- A `water_reminders` command that a scheduler can run every morning, and that never sends a reminder twice.
- A cache in front of the stats page, cleared the moment you press "Water now".
- Settings that read secrets from the environment, and log lines instead of `print()`.
- Watering schedules per plant type (ferns every 3 days, succulents slower in winter) that you can swap like batteries.

## What you will be able to do

- Spot the N+1 query problem in any Django page, prove it with a test, and fix it with `select_related` and `prefetch_related`.
- Write aggregation queries with `annotate`, `Count`, `Avg` and `Max`, and explain what a database index is and when it helps.
- Write a background job as a management command and explain why it must be idempotent.
- Add caching and explain the hardest part of caching: knowing when to forget.
- Configure an app with environment variables and logging, the way it runs on a real server.
- Explain Liskov Substitution, Interface Segregation and the Strategy pattern with examples from your own code.

Finish Plant Pal and you reach the **8 LPA, product-ready** milestone. ♡
