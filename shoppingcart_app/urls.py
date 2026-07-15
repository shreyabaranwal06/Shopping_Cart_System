from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('product/<int:id>/', views.product_detail, name='product_detail'),
    path('add-to-cart/<int:id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.cart, name='cart'),
    path('cart/increase/<int:id>/', views.increase_qty, name='increase_qty'),
    path('cart/decrease/<int:id>/', views.decrease_qty, name='decrease_qty'),
    path('cart/remove/<int:id>/', views.remove_item, name='remove_item'),
    path('checkout/', views.checkout, name='checkout'),
    path('place-order/', views.place_order, name='place_order'),
    path('orders/', views.my_orders, name='orders'),
    path('invoice/<int:order_id>/', views.generate_invoice, name='invoice'),
    path('register/', views.register, name='register'),
    path('cancel-order/<int:order_id>/', views.cancel_order, name='cancel_order'),
    path('profile/', views.my_profile, name='my_profile'),
    path('wishlist/add/<int:id>/', views.add_to_wishlist, name='add_to_wishlist'),
    path('wishlist/', views.my_wishlist, name='my_wishlist'),
    path('wishlist/remove/<int:id>/', views.remove_from_wishlist, name='remove_from_wishlist'),
    path('buy-now/<int:id>/', views.buy_now, name='buy_now'),
    path('search-suggestions/', views.search_suggestions, name='search_suggestions'),
    path('delete-order/<int:id>/', views.delete_order, name='delete_order'),
]

