from django.db import transaction
from django.utils import timezone
from django.conf import settings
from decimal import Decimal
import uuid
from .models import Cart, Order, Product
from apps.wallet.services import WalletService
from core.exceptions import InsufficientCreditsError, InsufficientStockError

class CartService:
    @staticmethod
    def get_cart(user):
        cart, _ = Cart.objects.get_or_create(user=user)
        return cart

    @staticmethod
    def add_item(user, product_id, quantity=1):
        cart = CartService.get_cart(user)
        product = Product.objects.get(id=product_id, is_active=True)
        if product.stock_quantity < quantity:
            raise InsufficientStockError(f"Only {product.stock_quantity} in stock")
        # Update cart items
        items = cart.items
        found = False
        for item in items:
            if item['product_id'] == str(product_id):
                item['quantity'] += quantity
                found = True
                break
        if not found:
            items.append({
                'product_id': str(product_id),
                'quantity': quantity,
                'price': str(product.price)
            })
        cart.items = items
        cart.save(update_fields=['items'])
        return cart

    @staticmethod
    def remove_item(user, product_id):
        cart = CartService.get_cart(user)
        items = [item for item in cart.items if item['product_id'] != str(product_id)]
        cart.items = items
        cart.save(update_fields=['items'])
        return cart

    @staticmethod
    def clear_cart(user):
        cart = CartService.get_cart(user)
        cart.items = []
        cart.save(update_fields=['items'])
        return cart


class OrderService:
    @staticmethod
    def create_order(user, cart_items=None, shipping_address=None, use_credits=False):
        """
        Create an order from cart or provided items.
        Returns order object.
        """
        if cart_items is None:
            cart = CartService.get_cart(user)
            if not cart.items:
                raise ValueError("Cart is empty")
            items = cart.items
        else:
            items = cart_items

        # Validate stock and calculate total
        total_amount = Decimal('0.00')
        credits_used = 0
        order_items = []

        with transaction.atomic():
            for item in items:
                product = Product.objects.select_for_update().get(id=item['product_id'], is_active=True)
                if product.stock_quantity < item['quantity']:
                    raise InsufficientStockError(f"Insufficient stock for {product.name}")
                # Decrease stock
                product.stock_quantity -= item['quantity']
                product.save(update_fields=['stock_quantity'])
                total_amount += product.price * Decimal(item['quantity'])
                order_items.append({
                    'product_id': str(product.id),
                    'name': product.name,
                    'quantity': item['quantity'],
                    'price': str(product.price),
                })

            # If using credits, check balance and deduct
            if use_credits:
                # Determine if any product has credits_price, use that
                # For simplicity, we'll convert total amount to credits at a fixed rate?
                # In a real scenario, each product might have credits_price
                # Here we'll implement: if all products have credits_price, use them
                # For MVP, we'll skip credit payment; implement later.
                pass

            # Generate order number
            order_number = f"ORD-{uuid.uuid4().hex[:8].upper()}"

            order = Order.objects.create(
                user=user,
                order_number=order_number,
                total_amount=total_amount,
                credits_used=credits_used,
                shipping_address=shipping_address,
                status='PENDING'
            )
            # Clear cart
            CartService.clear_cart(user)
            # Track event
            from apps.analytics.services import track_event
            track_event('PRODUCT_PURCHASED', user, order_id=order.id, total=total_amount)
            return order

    @staticmethod
    def cancel_order(order_id, user):
        order = Order.objects.get(id=order_id, user=user)
        if order.status not in ['PENDING', 'PAID']:
            raise ValueError("Order cannot be cancelled")
        order.status = 'CANCELLED'
        order.save(update_fields=['status'])
        # Restore stock (if not processed)
        # We'll implement this if needed
        return order