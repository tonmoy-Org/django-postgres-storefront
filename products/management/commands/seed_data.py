from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from products.models import Category, Product
import random

class Command(BaseCommand):
    help = 'Seed database with sample data'
    
    def handle(self, *args, **options):
        self.stdout.write('Seeding database...')
        
        # Create categories
        categories_data = [
            {'name': 'Electronics', 'description': 'Electronic devices and gadgets'},
            {'name': 'Clothing', 'description': 'Fashion and apparel'},
            {'name': 'Books', 'description': 'Books and publications'},
            {'name': 'Home & Garden', 'description': 'Home improvement and garden supplies'},
            {'name': 'Sports', 'description': 'Sports equipment and accessories'},
            {'name': 'Toys', 'description': 'Toys and games for all ages'},
        ]
        
        categories = []
        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={'description': cat_data['description']}
            )
            categories.append(category)
            self.stdout.write(f'{"Created" if created else "Found"} category: {category.name}')
        
        # Create sample products
        products_data = [
            {'name': 'Smartphone X', 'price': 699.99, 'stock': 50, 'category': 'Electronics'},
            {'name': 'Laptop Pro', 'price': 1299.99, 'stock': 30, 'category': 'Electronics'},
            {'name': 'Wireless Headphones', 'price': 89.99, 'stock': 100, 'category': 'Electronics'},
            {'name': 'Cotton T-Shirt', 'price': 19.99, 'stock': 200, 'category': 'Clothing'},
            {'name': 'Jeans', 'price': 49.99, 'stock': 150, 'category': 'Clothing'},
            {'name': 'Python Programming Book', 'price': 39.99, 'stock': 75, 'category': 'Books'},
            {'name': 'Garden Tool Set', 'price': 59.99, 'stock': 40, 'category': 'Home & Garden'},
            {'name': 'Soccer Ball', 'price': 24.99, 'stock': 60, 'category': 'Sports'},
            {'name': 'LEGO Set', 'price': 79.99, 'stock': 45, 'category': 'Toys'},
        ]
        
        for prod_data in products_data:
            category = Category.objects.get(name=prod_data['category'])
            product, created = Product.objects.get_or_create(
                name=prod_data['name'],
                defaults={
                    'price': prod_data['price'],
                    'stock': prod_data['stock'],
                    'category': category,
                    'description': f"High quality {prod_data['name'].lower()} for sale!",
                    'is_active': True,
                }
            )
            self.stdout.write(f'{"Created" if created else "Found"} product: {product.name}')
        
        # Create superuser if not exists
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@example.com',
                password='admin123'
            )
            self.stdout.write('Created superuser: admin / admin123')
        
        self.stdout.write(self.style.SUCCESS('Database seeded successfully!'))