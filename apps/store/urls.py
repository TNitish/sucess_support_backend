from django.urls import path
from . import views

urlpatterns = [
    path('categories/', views.ProductCategoryListView.as_view(), name='store-categories'),
    path('products/', views.ProductListView.as_view(), name='product-list'),
    path('products/<uuid:id>/', views.ProductDetailView.as_view(), name='product-detail'),
    path('products/recommended/', views.RecommendedProductsView.as_view(), name='recommended-products'),
    path('cart/', views.CartView.as_view(), name='cart'),
    path('orders/', views.OrderCreateView.as_view(), name='create-order'),
    path('orders/list/', views.OrderListView.as_view(), name='order-list'),
    path('orders/<uuid:id>/', views.OrderDetailView.as_view(), name='order-detail'),
    path('orders/<uuid:id>/cancel/', views.CancelOrderView.as_view(), name='cancel-order'),
]