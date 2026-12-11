"""Look at the ledger at /admin/. Look, never edit: a ledger is append-only."""
from django.contrib import admin

from pay.models import Entry, Journal, OutboxEvent, Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "created_at"]
    list_filter = ["kind"]


class EntryInline(admin.TabularInline):
    model = Entry
    extra = 0
    can_delete = False
    readonly_fields = ["wallet", "amount"]


@admin.register(Journal)
class JournalAdmin(admin.ModelAdmin):
    list_display = ["id", "kind", "memo", "reference", "created_at"]
    list_filter = ["kind"]
    inlines = [EntryInline]


@admin.register(OutboxEvent)
class OutboxEventAdmin(admin.ModelAdmin):
    list_display = ["id", "event_type", "key", "created_at", "published_at"]
    list_filter = ["event_type"]
