from django.contrib import admin
from .models import Category,Product, Order
from .models import Profile
from .models import Review
from .models import ProductImage

admin.site.register(Category)
admin.site.register(Product)
admin.site.register(Profile)
admin.site.register(Review)
admin.site.register(ProductImage)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'product_name',
        'quantity',
        'total_price',
        'status',
        'created_at'
    )

    list_editable = ('status',)

    list_filter = (
        'status',
        'created_at',
        'user'
    )

    search_fields = (
        'product_name',
        'user__username'
    )
    