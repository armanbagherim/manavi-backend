from django.urls import path

from .views import AddToBasketView, CategoryListView, ProductDetailView, ProductListView, RelatedProductsView

app_name = "shop"

urlpatterns = [
    path("products/", ProductListView.as_view(), name="product-list"),
    path("products/<int:id>/", ProductDetailView.as_view(), name="product-detail"),
    path("products/related/<int:product_id>/", RelatedProductsView.as_view(), name="related-products"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("basket/add/", AddToBasketView.as_view(), name="add-to-basket"),
]
