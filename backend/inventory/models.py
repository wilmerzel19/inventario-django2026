from django.conf import settings
from django.db import models
from django.utils.text import slugify
from django.utils import timezone
import uuid


def product_upload_path(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'jpg'
    return f'stores/{instance.owner_id}/products/{uuid.uuid4().hex}.{ext}'


def logo_upload_path(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'png'
    return f'stores/{instance.owner_id}/branding/{uuid.uuid4().hex}.{ext}'


class OwnedModel(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='%(class)ss')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    photo_url = models.URLField(blank=True, max_length=1500)
    provider = models.CharField(max_length=40, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class Store(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='store')
    name = models.CharField(max_length=180, default='Mi Tienda')
    legal_name = models.CharField(max_length=200, blank=True)
    slogan = models.CharField(max_length=240, blank=True)
    email = models.EmailField(blank=True)
    tax_id = models.CharField(max_length=80, blank=True)
    slug = models.SlugField(max_length=220, unique=True)
    logo_url_external = models.URLField(blank=True, max_length=1000)
    logo_file = models.ImageField(upload_to=logo_upload_path, blank=True, null=True)
    phone = models.CharField(max_length=60, blank=True)
    whatsapp = models.CharField(max_length=60, blank=True)
    address = models.TextField(blank=True)
    currency = models.CharField(max_length=12, default='USD')
    tax_label = models.CharField(max_length=30, default='IVA')
    tax_rate = models.DecimalField(max_digits=7, decimal_places=3, default=0)
    accent_color = models.CharField(max_length=20, default='#6366f1')
    catalog_public = models.BooleanField(default=True)
    schema_version = models.PositiveIntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def ensure_slug(self):
        if self.slug:
            return
        base = slugify(self.name) or 'mi-tienda'
        suffix = str(self.owner_id)
        self.slug = f'{base}-{suffix}'

    def save(self, *args, **kwargs):
        self.ensure_slug()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(OwnedModel):
    sku = models.CharField(max_length=120, blank=True)
    name = models.CharField(max_length=220)
    category = models.CharField(max_length=150, blank=True)
    price = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    cost = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    stock = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    stock_min = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    image_url_external = models.URLField(blank=True, max_length=1500)
    image_file = models.ImageField(upload_to=product_upload_path, blank=True, null=True)
    description = models.TextField(blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['owner','sku'], condition=~models.Q(sku=''), name='uniq_owner_sku')]

    def __str__(self):
        return self.name


class Customer(OwnedModel):
    name = models.CharField(max_length=220)
    phone = models.CharField(max_length=80, blank=True)
    whatsapp = models.CharField(max_length=80, blank=True)
    email = models.EmailField(blank=True)
    tax_id = models.CharField(max_length=80, blank=True)
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    class Meta:
        ordering = ['name']


class Sale(OwnedModel):
    number = models.CharField(max_length=100, blank=True)
    customer_name = models.CharField(max_length=220, blank=True)
    customer_id_ref = models.CharField(max_length=80, blank=True)
    payment_method = models.CharField(max_length=80, default='Efectivo')
    date = models.DateTimeField()
    items = models.JSONField(default=list)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    cost_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    source = models.CharField(max_length=40, default='pos')
    document_id_ref = models.CharField(max_length=80, blank=True)
    notes = models.TextField(blank=True)
    class Meta:
        ordering = ['-date','-created_at']


class Purchase(OwnedModel):
    number = models.CharField(max_length=100, blank=True)
    supplier = models.CharField(max_length=220, blank=True)
    reference = models.CharField(max_length=160, blank=True)
    payment_method = models.CharField(max_length=80, default='Efectivo')
    date = models.DateTimeField()
    items = models.JSONField(default=list)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    class Meta:
        ordering = ['-date','-created_at']


class Expense(OwnedModel):
    title = models.CharField(max_length=220)
    category = models.CharField(max_length=120, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=80, default='Efectivo')
    date = models.DateField()
    notes = models.TextField(blank=True)
    class Meta:
        ordering = ['-date','-created_at']


class BusinessDocument(OwnedModel):
    TYPE_CHOICES=(('invoice','Factura'),('quote','Cotización'))
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    number = models.CharField(max_length=100)
    customer_name = models.CharField(max_length=220, blank=True)
    customer_phone = models.CharField(max_length=80, blank=True)
    customer_email = models.EmailField(blank=True)
    customer_address = models.TextField(blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, blank=True, null=True)
    date = models.DateTimeField()
    items = models.JSONField(default=list)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    tax_label = models.CharField(max_length=30, default='IVA')
    tax_rate = models.DecimalField(max_digits=7, decimal_places=3, default=0)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=80, blank=True)
    notes = models.TextField(blank=True)
    sale = models.OneToOneField(Sale, on_delete=models.SET_NULL, blank=True, null=True, related_name='business_document')
    class Meta:
        ordering = ['-date','-created_at']
        constraints=[models.UniqueConstraint(fields=['owner','number'], name='uniq_owner_document_number')]


class InventoryMovement(OwnedModel):
    MOVEMENT_CHOICES=(('entry','Entrada'),('exit','Salida'))
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, blank=True, null=True, related_name='movements')
    product_name = models.CharField(max_length=220)
    sku = models.CharField(max_length=120, blank=True)
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_CHOICES)
    source = models.CharField(max_length=80, blank=True)
    reason = models.CharField(max_length=180, blank=True)
    reference = models.CharField(max_length=180, blank=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    stock_before = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    stock_after = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    cost = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    date = models.DateField(default=timezone.localdate)
    class Meta:
        ordering = ['-created_at']
