from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .models import Order, OrderItem, OrderStatus, PaymentStatus
from .serializers import OrderSerializer, OrderCreateSerializer
from products.models import Product

class OrderViewSet(viewsets.ModelViewSet):
    """
    ViewSet for orders
    """
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'payment_status']
    search_fields = ['order_number', 'shipping_address', 'user__email']
    ordering_fields = ['created_at', 'total_amount']
    ordering = ['-created_at']
    
    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
    
        user = self.request.user
    
        if not user.is_authenticated:
            return Order.objects.none()
    
        return Order.objects.filter(user=user)
    
    @swagger_auto_schema(
        operation_description="Create a new order",
        request_body=OrderCreateSerializer,
        responses={201: OrderSerializer()}
    )
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        items_data = data.pop('items')
        
        # Calculate totals and check stock
        subtotal = 0
        order_items = []
        
        for item in items_data:
            try:
                product = Product.objects.get(id=item['product_id'])
            except Product.DoesNotExist:
                return Response(
                    {'error': f"Product with id {item['product_id']} not found"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if product.stock < item['quantity']:
                return Response(
                    {'error': f"Insufficient stock for {product.name}. Available: {product.stock}"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            item_total = product.price * item['quantity']
            subtotal += item_total
            
            order_items.append({
                'product': product,
                'quantity': item['quantity'],
                'price': product.price
            })
        
        # Calculate taxes and shipping (example: 10% tax, $5 shipping)
        tax = subtotal * 0.10
        shipping_cost = 5.00
        discount = 0
        total = subtotal + tax + shipping_cost - discount
        
        # Create order
        order = Order.objects.create(
            user=request.user,
            subtotal=subtotal,
            tax=tax,
            shipping_cost=shipping_cost,
            discount=discount,
            total_amount=total,
            **data
        )
        
        # Create order items and update stock
        for item in order_items:
            OrderItem.objects.create(
                order=order,
                product=item['product'],
                quantity=item['quantity'],
                price=item['price']
            )
            # Update product stock
            item['product'].stock -= item['quantity']
            item['product'].save()
        
        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel an order"""
        order = self.get_object()
        
        if order.status not in [OrderStatus.PENDING, OrderStatus.PROCESSING]:
            return Response(
                {'error': f"Cannot cancel order with status {order.status}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Restore stock
        for item in order.items.all():
            item.product.stock += item.quantity
            item.product.save()
        
        order.status = OrderStatus.CANCELLED
        order.save()
        
        return Response({'status': 'Order cancelled successfully'})
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def update_status(self, request, pk=None):
        """Update order status (admin only)"""
        order = self.get_object()
        new_status = request.data.get('status')
        
        if new_status not in OrderStatus.values:
            return Response(
                {'error': f"Invalid status. Must be one of: {', '.join(OrderStatus.values)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        order.status = new_status
        order.save()
        
        return Response({'status': f"Order status updated to {new_status}"})
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def update_payment_status(self, request, pk=None):
        """Update payment status (admin only)"""
        order = self.get_object()
        new_status = request.data.get('payment_status')
        
        if new_status not in PaymentStatus.values:
            return Response(
                {'error': f"Invalid payment status. Must be one of: {', '.join(PaymentStatus.values)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        order.payment_status = new_status
        order.save()
        
        return Response({'status': f"Payment status updated to {new_status}"})
    
    @action(detail=False, methods=['get'])
    def my_orders(self, request):
        """Get current user's orders"""
        orders = Order.objects.filter(user=request.user)
        page = self.paginate_queryset(orders)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(orders, many=True)
        return Response(serializer.data)