from django.contrib import admin
from .models import Store, Product, Customer, Sale, Purchase, Expense, BusinessDocument, InventoryMovement, UserProfile
for model in [Store, Product, Customer, Sale, Purchase, Expense, BusinessDocument, InventoryMovement, UserProfile]:
    admin.site.register(model)
