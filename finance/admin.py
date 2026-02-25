from django.contrib import admin
from .models import Category, Transaction

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "kind", "name")
    list_filter = ("kind",)
    search_fields = ("name", "user__username")

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "date", "category", "amount", "note")
    list_filter = ("date", "category__kind")
    search_fields = ("note", "user__username", "category__name")
