"""
Spotlight's durable data: creators, posts (and later follows and notifications).

Fast-changing numbers (views, likes, trending scores) live in Redis, not here.
"""
from django.db import models  # noqa: F401
