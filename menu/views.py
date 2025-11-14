from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView

from .models import Product


class ProductListView(LoginRequiredMixin, ListView):
    model = Product
    template_name = 'menu/product_list.html'
    context_object_name = 'products'

    def get_queryset(self):
        """
        Por ahora: mostrar productos de la primera empresa
        donde el usuario sea owner.
        Más adelante hacemos multi-empresa / selección.
        """
        company = self.request.user.owned_companies.first()
        if company:
            return Product.objects.filter(company=company, is_active=True)
        # si no tiene compañía, devolvemos queryset vacío
        return Product.objects.none()
