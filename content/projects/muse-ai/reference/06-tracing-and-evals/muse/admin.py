"""Register Muse's models here so you can read conversations and traces at /admin/."""
from django.contrib import admin

from muse.models import Conversation, Message, Note, StudyTask, Trace


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ["title", "created_at"]
    inlines = [MessageInline]


@admin.register(StudyTask)
class StudyTaskAdmin(admin.ModelAdmin):
    list_display = ["title", "done", "created_at"]


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ["title", "created_at"]


@admin.register(Trace)
class TraceAdmin(admin.ModelAdmin):
    list_display = ["kind", "status", "model_name", "input_tokens", "output_tokens", "latency_ms", "created_at"]
    list_filter = ["kind", "status"]
