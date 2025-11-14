from decimal import Decimal
from django.conf import settings
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Company(TimeStampedModel):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_companies",
    )

    def __str__(self):
        return self.name


class Branch(TimeStampedModel):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="branches"
    )
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=300, blank=True)

    def __str__(self):
        return f"{self.name} ({self.company.name})"


class Ingredient(TimeStampedModel):
    UNIT_CHOICES = [
        ("g", "Gramos"),
        ("kg", "Kilogramos"),
        ("ml", "Mililitros"),
        ("l", "Litros"),
        ("u", "Unidad"),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="ingredients"
    )
    name = models.CharField(max_length=200)
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES)

    cost_per_unit = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        help_text="Costo por unidad base (ej: por gramo, ml o unidad).",
    )

    last_purchase_quantity = models.DecimalField(
        max_digits=12, decimal_places=3, blank=True, null=True,
    )
    last_purchase_price = models.DecimalField(
        max_digits=12, decimal_places=2, blank=True, null=True,
    )
    supplier_name = models.CharField(max_length=200, blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.company.name})"

    @property
    def display_cost(self):
        return f"${self.cost_per_unit} / {self.unit}"

    def update_cost_from_purchase(self, quantity, price_total):
        if quantity and quantity > 0:
            self.cost_per_unit = Decimal(price_total) / Decimal(quantity)
            self.last_purchase_quantity = quantity
            self.last_purchase_price = price_total
            self.save()


class Recipe(TimeStampedModel):
    TYPE_CHOICES = [
        ("food", "Comida / Pastelería"),
        ("drink", "Bebida"),
        ("other", "Otro"),
    ]

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="recipes"
    )
    name = models.CharField(max_length=200)
    recipe_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="food")
    description = models.TextField(blank=True)

    yield_quantity = models.DecimalField(
        max_digits=12, decimal_places=3,
        help_text="Cuánto rinde esta receta (ej: 12 si salen 12 porciones)."
    )
    yield_unit_name = models.CharField(
        max_length=50,
        help_text="Nombre del rendimiento: porciones, unidades, vasos, etc."
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.company.name})"

    @property
    def total_cost(self):
        total = Decimal("0")
        for item in self.items.all():
            total += item.total_cost
        return total

    @property
    def cost_per_yield_unit(self):
        if self.yield_quantity and self.yield_quantity > 0:
            return self.total_cost / self.yield_quantity
        return Decimal("0")


class RecipeItem(TimeStampedModel):
    recipe = models.ForeignKey(
        Recipe, on_delete=models.CASCADE, related_name="items"
    )
    ingredient = models.ForeignKey(
        Ingredient, on_delete=models.PROTECT, related_name="recipe_items"
    )
    quantity = models.DecimalField(
        max_digits=12, decimal_places=4,
        help_text="Cantidad en la unidad base del ingrediente (g, ml, u)."
    )
    waste_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="Merma estimada en % (ej: 5.0)."
    )

    class Meta:
        unique_together = ("recipe", "ingredient")

    def __str__(self):
        return f"{self.ingredient.name} en {self.recipe.name}"

    @property
    def effective_quantity(self):
        if self.waste_percent and self.waste_percent > 0:
            factor = Decimal("1") + (self.waste_percent / Decimal("100"))
            return self.quantity * factor
        return self.quantity

    @property
    def total_cost(self):
        return self.ingredient.cost_per_unit * self.effective_quantity


class Product(TimeStampedModel):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="products"
    )
    branch = models.ForeignKey(
        Branch, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="products",
    )
    name = models.CharField(max_length=200)
    recipe = models.ForeignKey(
        Recipe, on_delete=models.PROTECT, related_name="products"
    )

    units_per_recipe = models.DecimalField(
        max_digits=12, decimal_places=3,
        help_text="Cuántas unidades vendibles salen de una receta."
    )

    current_price = models.DecimalField(
        max_digits=12, decimal_places=2, default=0
    )

    target_margin = models.DecimalField(
        max_digits=4, decimal_places=2, default=Decimal("0.65"),
        help_text="0.65 = 65% de margen."
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.company.name})"

    @property
    def cost_per_unit(self):
        if self.units_per_recipe and self.units_per_recipe > 0:
            return self.recipe.total_cost / self.units_per_recipe
        return Decimal("0")

    @property
    def suggested_price(self):
        margin = self.target_margin or Decimal("0")
        if margin >= Decimal("1"):
            return None
        if margin < Decimal("0"):
            margin = Decimal("0")

        denominator = Decimal("1") - margin
        if denominator <= 0:
            return None

        return (self.cost_per_unit / denominator).quantize(Decimal("0.01"))
