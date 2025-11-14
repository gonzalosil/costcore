from django.contrib import admin
from .models import Company, Branch, Ingredient, Recipe, RecipeItem, Product


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "owner", "created_at")
    search_fields = ("name", "slug", "owner__username")


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "address")
    list_filter = ("company",)
    search_fields = ("name", "company__name")


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "unit", "cost_per_unit", "is_active")
    list_filter = ("company", "unit", "is_active")
    search_fields = ("name", "company__name")


class RecipeItemInline(admin.TabularInline):
    model = RecipeItem
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "recipe_type", "yield_quantity", "yield_unit_name")
    list_filter = ("company", "recipe_type")
    search_fields = ("name", "company__name")
    inlines = [RecipeItemInline]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "branch", "current_price", "cost_per_unit", "suggested_price")
    list_filter = ("company", "branch")
    search_fields = ("name", "company__name", "branch__name")
