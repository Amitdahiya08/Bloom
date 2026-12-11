## The story

Every Pinterest board starts the same way: you see something lovely (a lilac bedroom, mint kitchen tiles, a peach mug) and you want to keep it somewhere that is *yours*. Not the whole internet's. Yours.

That one word, *yours*, is what this project is about. Until now everything you built was open to anyone who opened the page. Real products are not like that. They have accounts, logins, private things and shared things, and an API that a phone app can call safely. They also have tests, written by the engineers themselves, so nobody is afraid to change the code.

In Moodboard you build all of that. You start a new level now: the 8 LPA level, where product companies expect you to handle users, security, Django REST Framework and testing on your own ✿

## What you will build

A Pinterest-style moodboard in a new app called `pins`:

- **Accounts**: sign up, log in and log out, with passwords stored the safe way.
- **Boards and pins** at `/pins/`: each user has her own boards, private by default, and can pin pictures to them. Public boards can be viewed by everyone, but only their owner can change them.
- **A real REST API** at `/api/pins/`, built with Django REST Framework, the tool most Django teams use. You will see how much of your hand-written Boba Bar code it does for you.
- **API security**: permissions and tokens, so a phone app can log in and strangers get the right "no".
- **Your own tests** in `pins/tests.py`, which Bloom runs to make sure they really check something.
- **Pluggable notifications**: "Riya shared a board with you", sent in the app or by email, designed with two SOLID principles so a new way to notify never means rewriting old code.

## What you will be able to do

- Add sign-up, login and logout to any Django site, and explain how passwords are stored
- Make sure users see and change only what is theirs, and choose between 404 and 403 on purpose
- Build a REST API with serializers, viewsets and routers
- Protect an API with permissions and tokens, and explain sessions vs tokens in an interview
- Write automated tests with arrange, act, assert, and run them with one command
- Explain the Open/Closed and Dependency Inversion principles with an example you built yourself
