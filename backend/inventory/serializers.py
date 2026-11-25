from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Store, Product, Customer, Sale, Purchase, Expense, BusinessDocument, InventoryMovement


def absolute_media(request, field):
    if not field:
        return ''
    try:
        url = field.url
    except Exception:
        return ''
    return request.build_absolute_uri(url) if request else url


class UserSerializer(serializers.ModelSerializer):
    uid = serializers.SerializerMethodField()
    displayName = serializers.SerializerMethodField()
    photoURL = serializers.SerializerMethodField()
    class Meta:
        model = User
        fields = ['uid','email','displayName','photoURL']
    def get_uid(self,obj): return str(obj.pk)
    def get_displayName(self,obj): return obj.get_full_name() or obj.first_name or obj.email or obj.username
    def get_photoURL(self,obj): return getattr(getattr(obj,'profile',None),'photo_url','') if hasattr(obj,'profile') else ''


class StoreSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    ownerUid = serializers.SerializerMethodField()
    legalName = serializers.CharField(source='legal_name', required=False, allow_blank=True)
    taxId = serializers.CharField(source='tax_id', required=False, allow_blank=True)
    logoUrl = serializers.SerializerMethodField()
    logoUrlExternal = serializers.URLField(source='logo_url_external', required=False, allow_blank=True)
    logoFile = serializers.ImageField(source='logo_file', required=False, allow_null=True, write_only=True)
    taxLabel = serializers.CharField(source='tax_label', required=False)
    taxRate = serializers.DecimalField(source='tax_rate', max_digits=7, decimal_places=3, required=False)
    accentColor = serializers.CharField(source='accent_color', required=False)
    catalogPublic = serializers.BooleanField(source='catalog_public', required=False)
    schemaVersion = serializers.IntegerField(source='schema_version', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)

    class Meta:
        model=Store
        fields=['id','ownerUid','name','legalName','slogan','email','taxId','slug','logoUrl','logoUrlExternal','logoFile','phone','whatsapp','address','currency','taxLabel','taxRate','accentColor','catalogPublic','schemaVersion','createdAt','updatedAt']
    def get_id(self,obj): return str(obj.pk)
    def get_ownerUid(self,obj): return str(obj.owner_id)
    def get_logoUrl(self,obj):
        if obj.logo_file:
            return absolute_media(self.context.get('request'), obj.logo_file)
        return obj.logo_url_external or ''


class ProductSerializer(serializers.ModelSerializer):
    id=serializers.SerializerMethodField()
    minStock=serializers.DecimalField(source='stock_min',max_digits=14,decimal_places=3,required=False)
    imageUrl=serializers.SerializerMethodField()
    imageUrlExternal=serializers.URLField(source='image_url_external',required=False,allow_blank=True)
    imageFile=serializers.ImageField(source='image_file',required=False,allow_null=True,write_only=True)
    createdAt=serializers.DateTimeField(source='created_at',read_only=True)
    updatedAt=serializers.DateTimeField(source='updated_at',read_only=True)
    createdAtText=serializers.SerializerMethodField()
    class Meta:
        model=Product
        fields=['id','sku','name','category','price','cost','stock','minStock','imageUrl','imageUrlExternal','imageFile','description','active','createdAt','updatedAt','createdAtText']
    def get_id(self,obj): return str(obj.pk)
    def get_imageUrl(self,obj):
        if obj.image_file: return absolute_media(self.context.get('request'),obj.image_file)
        return obj.image_url_external or ''
    def get_createdAtText(self,obj): return obj.created_at.isoformat() if obj.created_at else ''


class CustomerSerializer(serializers.ModelSerializer):
    id=serializers.SerializerMethodField()
    taxId=serializers.CharField(source='tax_id',required=False,allow_blank=True)
    createdAt=serializers.DateTimeField(source='created_at',read_only=True)
    createdAtText=serializers.SerializerMethodField()
    class Meta:
        model=Customer
        fields=['id','name','phone','whatsapp','email','taxId','address','notes','createdAt','createdAtText']
    def get_id(self,obj): return str(obj.pk)
    def get_createdAtText(self,obj): return obj.created_at.isoformat() if obj.created_at else ''


class SaleSerializer(serializers.ModelSerializer):
    id=serializers.SerializerMethodField()
    lines=serializers.JSONField(source='items')
    customerName=serializers.CharField(source='customer_name',required=False,allow_blank=True)
    customerId=serializers.CharField(source='customer_id_ref',required=False,allow_blank=True)
    paymentMethod=serializers.CharField(source='payment_method',required=False)
    costTotal=serializers.DecimalField(source='cost_total',max_digits=14,decimal_places=2,required=False)
    documentId=serializers.CharField(source='document_id_ref',required=False,allow_blank=True)
    createdAt=serializers.DateTimeField(source='created_at',read_only=True)
    createdAtText=serializers.SerializerMethodField()
    class Meta:
        model=Sale
        fields=['id','number','customerName','customerId','paymentMethod','date','lines','subtotal','discount','tax','total','costTotal','source','documentId','notes','createdAt','createdAtText']
    def get_id(self,obj): return str(obj.pk)
    def get_createdAtText(self,obj): return obj.created_at.isoformat() if obj.created_at else ''


class PurchaseSerializer(serializers.ModelSerializer):
    id=serializers.SerializerMethodField()
    lines=serializers.JSONField(source='items')
    paymentMethod=serializers.CharField(source='payment_method',required=False)
    createdAt=serializers.DateTimeField(source='created_at',read_only=True)
    createdAtText=serializers.SerializerMethodField()
    class Meta:
        model=Purchase
        fields=['id','number','supplier','reference','paymentMethod','date','lines','total','notes','createdAt','createdAtText']
    def get_id(self,obj): return str(obj.pk)
    def get_createdAtText(self,obj): return obj.created_at.isoformat() if obj.created_at else ''


class ExpenseSerializer(serializers.ModelSerializer):
    id=serializers.SerializerMethodField()
    paymentMethod=serializers.CharField(source='payment_method',required=False)
    createdAt=serializers.DateTimeField(source='created_at',read_only=True)
    createdAtText=serializers.SerializerMethodField()
    class Meta:
        model=Expense
        fields=['id','title','category','amount','paymentMethod','date','notes','createdAt','createdAtText']
    def get_id(self,obj): return str(obj.pk)
    def get_createdAtText(self,obj): return obj.created_at.isoformat() if obj.created_at else ''


class DocumentSerializer(serializers.ModelSerializer):
    id=serializers.SerializerMethodField()
    lines=serializers.JSONField(source='items')
    customerName=serializers.CharField(source='customer_name',required=False,allow_blank=True)
    customerPhone=serializers.CharField(source='customer_phone',required=False,allow_blank=True)
    customerEmail=serializers.EmailField(source='customer_email',required=False,allow_blank=True)
    customerAddress=serializers.CharField(source='customer_address',required=False,allow_blank=True)
    customerId=serializers.SerializerMethodField()
    taxLabel=serializers.CharField(source='tax_label',required=False)
    taxRate=serializers.DecimalField(source='tax_rate',max_digits=7,decimal_places=3,required=False)
    paymentMethod=serializers.CharField(source='payment_method',required=False,allow_blank=True)
    saleId=serializers.SerializerMethodField()
    createdAt=serializers.DateTimeField(source='created_at',read_only=True)
    createdAtText=serializers.SerializerMethodField()
    class Meta:
        model=BusinessDocument
        fields=['id','type','number','customerName','customerPhone','customerEmail','customerAddress','customerId','date','lines','subtotal','discount','tax','taxLabel','taxRate','total','paymentMethod','notes','saleId','createdAt','createdAtText']
    def get_id(self,obj): return str(obj.pk)
    def get_customerId(self,obj): return str(obj.customer_id) if obj.customer_id else ''
    def get_saleId(self,obj): return str(obj.sale_id) if obj.sale_id else ''
    def get_createdAtText(self,obj): return obj.created_at.isoformat() if obj.created_at else ''


class InventoryMovementSerializer(serializers.ModelSerializer):
    id=serializers.SerializerMethodField()
    productId=serializers.SerializerMethodField()
    productName=serializers.CharField(source='product_name',required=False)
    type=serializers.CharField(source='movement_type')
    balanceBefore=serializers.DecimalField(source='stock_before',max_digits=14,decimal_places=3,required=False)
    balanceAfter=serializers.DecimalField(source='stock_after',max_digits=14,decimal_places=3,required=False)
    unitCost=serializers.DecimalField(source='cost',max_digits=14,decimal_places=2,required=False)
    date=serializers.DateField()
    createdAt=serializers.DateTimeField(source='created_at',read_only=True)
    createdAtText=serializers.SerializerMethodField()
    class Meta:
        model=InventoryMovement
        fields=['id','productId','productName','sku','type','source','reason','reference','quantity','balanceBefore','balanceAfter','unitCost','notes','date','createdAt','createdAtText']
    def get_id(self,obj): return str(obj.pk)
    def get_productId(self,obj): return str(obj.product_id) if obj.product_id else ''
    def get_createdAtText(self,obj): return obj.created_at.isoformat() if obj.created_at else ''
