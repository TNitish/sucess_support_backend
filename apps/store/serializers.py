from rest_framework import serializers
from .models import Product, ProductCategory, Cart, Order

class ProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = ('id', 'name', 'slug', 'description')


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = (
            'id', 'name', 'slug', 'description', 'detailed_description',
            'category', 'category_name', 'product_type', 'price', 'credits_price',
            'stock_quantity', 'is_in_stock', 'image_url', 'images',
            'author', 'publisher', 'pages', 'is_active', 'is_featured',
            'created_at'
        )


class CartItemSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()
    quantity = serializers.IntegerField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)


class CartSerializer(serializers.ModelSerializer):
    items = serializers.JSONField()

    class Meta:
        model = Cart
        fields = ('id', 'items', 'updated_at')


class AddToCartSerializer(serializers.Serializer):
    product_id = serializers.UUIDField()
    quantity = serializers.IntegerField(default=1, min_value=1)


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ('id', 'order_number', 'created_at', 'updated_at')


class CreateOrderSerializer(serializers.Serializer):
    shipping_address = serializers.JSONField(required=False)