from django.contrib import admin

from .models import Category, Product, ProductSource


class SourceInline(admin.TabularInline):
    model = ProductSource
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "review_status", "stock_qty", "is_active")
    list_filter = ("category", "review_status", "is_active")
    search_fields = ("name", "scientific_name")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [SourceInline]


admin.site.register(Category)
