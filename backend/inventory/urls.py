from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from .views import register_view, login_view, google_login_view, me_view, public_catalog, StoreViewSet, ProductViewSet, CustomerViewSet, SaleViewSet, PurchaseViewSet, ExpenseViewSet, DocumentViewSet, InventoryMovementViewSet

router=DefaultRouter()
router.register('store',StoreViewSet,basename='store')
router.register('products',ProductViewSet,basename='products')
router.register('customers',CustomerViewSet,basename='customers')
router.register('sales',SaleViewSet,basename='sales')
router.register('purchases',PurchaseViewSet,basename='purchases')
router.register('expenses',ExpenseViewSet,basename='expenses')
router.register('documents',DocumentViewSet,basename='documents')
router.register('movements',InventoryMovementViewSet,basename='movements')

urlpatterns=[
    path('auth/register/',register_view), path('auth/login/',login_view), path('auth/google/',google_login_view), path('auth/refresh/',TokenRefreshView.as_view()), path('auth/me/',me_view),
    path('catalog/<slug:slug>/',public_catalog), path('',include(router.urls)),
]
