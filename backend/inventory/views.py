from decimal import Decimal
from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Store, Product, Customer, Sale, Purchase, Expense, BusinessDocument, InventoryMovement, UserProfile
from .serializers import StoreSerializer, ProductSerializer, CustomerSerializer, SaleSerializer, PurchaseSerializer, ExpenseSerializer, DocumentSerializer, InventoryMovementSerializer, UserSerializer


def dec(value, default='0'):
    try: return Decimal(str(value if value not in (None,'') else default))
    except Exception: return Decimal(default)


def token_payload(user):
    refresh=RefreshToken.for_user(user)
    return {'access':str(refresh.access_token),'refresh':str(refresh)}


def unique_slug(name, user_id):
    base=slugify(name) or 'mi-tienda'
    candidate=f'{base}-{user_id}'
    i=2
    while Store.objects.filter(slug=candidate).exists():
        candidate=f'{base}-{user_id}-{i}'; i+=1
    return candidate


def ensure_store(user, name='Mi Tienda'):
    clean=(name or 'Mi Tienda').strip() or 'Mi Tienda'
    store,_=Store.objects.get_or_create(owner=user, defaults={'name':clean,'email':user.email or '','slug':unique_slug(clean,user.pk)})
    return store


def movement(owner, product, movement_type, source, reason, reference, quantity, before, after, notes='', movement_date=None):
    return InventoryMovement.objects.create(
        owner=owner, product=product, product_name=product.name, sku=product.sku or '', movement_type=movement_type,
        source=source, reason=reason, reference=reference or '', quantity=abs(dec(quantity)), stock_before=dec(before), stock_after=dec(after), cost=product.cost, notes=notes or '', date=movement_date or timezone.localdate()
    )


def product_map(lines):
    result={}
    for line in lines or []:
        pid=str(line.get('productId') or '')
        if not pid: continue
        qty=dec(line.get('qty') or 0)
        if pid not in result: result[pid]=Decimal('0')
        result[pid]+=qty
    return result


def serialized(request, serializer_cls, instance, many=False):
    return serializer_cls(instance, many=many, context={'request':request}).data


@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    email=(request.data.get('email') or '').strip().lower()
    password=request.data.get('password') or ''
    store_name=(request.data.get('storeName') or 'Mi Tienda').strip() or 'Mi Tienda'
    if not email or len(password)<6:
        return Response({'detail':'Correo válido y contraseña de al menos 6 caracteres.'},status=400)
    if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
        return Response({'detail':'Ese correo ya tiene una cuenta.'},status=400)
    user=User.objects.create_user(username=email,email=email,password=password,first_name=store_name)
    store=ensure_store(user,store_name)
    return Response({**token_payload(user),'user':serialized(request,UserSerializer,user),'store':serialized(request,StoreSerializer,store)},status=201)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    from django.contrib.auth import authenticate
    email=(request.data.get('email') or '').strip().lower()
    user=authenticate(username=email,password=request.data.get('password') or '')
    if not user: return Response({'detail':'Correo o contraseña incorrectos.'},status=401)
    store=ensure_store(user,user.first_name or 'Mi Tienda')
    return Response({**token_payload(user),'user':serialized(request,UserSerializer,user),'store':serialized(request,StoreSerializer,store)})


@api_view(['POST'])
@permission_classes([AllowAny])
def google_login_view(request):
    credential=request.data.get('credential') or ''
    if not credential: return Response({'detail':'Google no devolvió credenciales.'},status=400)
    if not settings.GOOGLE_CLIENT_ID: return Response({'detail':'GOOGLE_CLIENT_ID no está configurado en Django.'},status=500)
    try:
        info=id_token.verify_oauth2_token(credential,google_requests.Request(),settings.GOOGLE_CLIENT_ID)
        if info.get('aud') != settings.GOOGLE_CLIENT_ID: raise ValueError('audience')
        email=(info.get('email') or '').lower()
        if not email or not info.get('email_verified'): raise ValueError('email')
    except Exception:
        return Response({'detail':'No se pudo validar el acceso con Google.'},status=401)
    user,created=User.objects.get_or_create(username=email,defaults={'email':email,'first_name':info.get('name','')[:150]})
    if created: user.set_unusable_password(); user.save(update_fields=['password'])
    elif not user.email: user.email=email; user.save(update_fields=['email'])
    UserProfile.objects.update_or_create(user=user,defaults={'photo_url':info.get('picture',''),'provider':'google'})
    store=ensure_store(user, info.get('name') or 'Mi Tienda')
    return Response({**token_payload(user),'user':serialized(request,UserSerializer,user),'store':serialized(request,StoreSerializer,store)})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me_view(request):
    store=ensure_store(request.user, request.user.first_name or 'Mi Tienda')
    return Response({'user':serialized(request,UserSerializer,request.user),'store':serialized(request,StoreSerializer,store)})


class OwnedViewSet(viewsets.ModelViewSet):
    def get_queryset(self): return self.queryset.filter(owner=self.request.user)
    def perform_create(self, serializer): serializer.save(owner=self.request.user)


class StoreViewSet(viewsets.ViewSet):
    permission_classes=[IsAuthenticated]
    def list(self,request):
        store=ensure_store(request.user,request.user.first_name or 'Mi Tienda')
        return Response(serialized(request,StoreSerializer,store))
    def partial_update(self,request,pk=None):
        store=ensure_store(request.user)
        serializer=StoreSerializer(store,data=request.data,partial=True,context={'request':request})
        serializer.is_valid(raise_exception=True); serializer.save()
        return Response(serializer.data)
    def update(self,request,pk=None): return self.partial_update(request,pk)


class ProductViewSet(OwnedViewSet):
    queryset=Product.objects.all(); serializer_class=ProductSerializer
    def create(self,request,*args,**kwargs):
        with transaction.atomic():
            ser=self.get_serializer(data=request.data); ser.is_valid(raise_exception=True); product=ser.save(owner=request.user)
            if product.stock>0: movement(request.user,product,'entry','opening','Inventario inicial','',product.stock,0,product.stock)
        return Response(serialized(request,ProductSerializer,product),status=201)
    def update(self,request,*args,**kwargs):
        partial=kwargs.pop('partial',False)
        with transaction.atomic():
            product=Product.objects.select_for_update().get(pk=kwargs['pk'],owner=request.user)
            before=product.stock
            ser=self.get_serializer(product,data=request.data,partial=partial); ser.is_valid(raise_exception=True); product=ser.save()
            after=product.stock
            if after!=before:
                mtype='entry' if after>before else 'exit'
                movement(request.user,product,mtype,'product_adjustment','Ajuste desde producto','',abs(after-before),before,after)
        return Response(serialized(request,ProductSerializer,product))
    def partial_update(self,request,*args,**kwargs): kwargs['partial']=True; return self.update(request,*args,**kwargs)


class CustomerViewSet(OwnedViewSet):
    queryset=Customer.objects.all(); serializer_class=CustomerSerializer


class ExpenseViewSet(OwnedViewSet):
    queryset=Expense.objects.all(); serializer_class=ExpenseSerializer


class PurchaseViewSet(OwnedViewSet):
    queryset=Purchase.objects.all(); serializer_class=PurchaseSerializer
    def create(self,request,*args,**kwargs):
        data=request.data.copy(); lines=data.get('lines') or []
        if not lines: return Response({'detail':'Agrega al menos un producto.'},status=400)
        with transaction.atomic():
            number=data.get('number') or f'COM-{str(timezone.now().timestamp()).replace(".","")[-8:]}'
            total=sum(dec(x.get('qty'))*dec(x.get('unitCost')) for x in lines)
            purchase=Purchase.objects.create(owner=request.user,number=number,supplier=data.get('supplier',''),reference=data.get('reference',''),payment_method=data.get('paymentMethod','Efectivo'),date=data.get('date') or timezone.localdate(),items=lines,total=total,notes=data.get('notes',''))
            grouped={}
            for line in lines:
                pid=str(line.get('productId') or '')
                if not pid: continue
                g=grouped.setdefault(pid,{'qty':Decimal('0'),'unitCost':dec(line.get('unitCost'))})
                g['qty']+=dec(line.get('qty')); g['unitCost']=dec(line.get('unitCost'))
            products={str(p.pk):p for p in Product.objects.select_for_update().filter(owner=request.user,pk__in=grouped.keys())}
            if len(products)!=len(grouped): return Response({'detail':'Uno de los productos ya no existe.'},status=400)
            for pid,g in grouped.items():
                p=products[pid]; before=p.stock; p.stock=before+g['qty']; p.cost=g['unitCost']; p.save(update_fields=['stock','cost','updated_at'])
                movement(request.user,p,'entry','purchase','Compra de mercancía',data.get('reference') or number,g['qty'],before,p.stock,f"Proveedor: {data.get('supplier','')}" if data.get('supplier') else '', data.get('date') or timezone.localdate())
        return Response(serialized(request,PurchaseSerializer,purchase),status=201)


class InventoryMovementViewSet(OwnedViewSet):
    queryset=InventoryMovement.objects.select_related('product').all(); serializer_class=InventoryMovementSerializer
    http_method_names=['get','post','head','options']
    def create(self,request,*args,**kwargs):
        pid=request.data.get('productId'); qty=abs(dec(request.data.get('quantity'))); mtype=request.data.get('type') or 'entry'
        if not pid or qty<=0: return Response({'detail':'Selecciona producto y cantidad válida.'},status=400)
        with transaction.atomic():
            p=get_object_or_404(Product.objects.select_for_update(),pk=pid,owner=request.user)
            before=p.stock; after=before+qty if mtype=='entry' else before-qty
            if after<0: return Response({'detail':f'Stock insuficiente. Disponible: {before}'},status=400)
            p.stock=after; p.save(update_fields=['stock','updated_at'])
            m=movement(request.user,p,mtype,'manual',request.data.get('reason') or 'Ajuste manual',request.data.get('reference') or '',qty,before,after,request.data.get('notes') or '',request.data.get('date') or timezone.localdate())
        return Response(serialized(request,InventoryMovementSerializer,m),status=201)


class SaleViewSet(OwnedViewSet):
    queryset=Sale.objects.all(); serializer_class=SaleSerializer

    @action(detail=False,methods=['post'],url_path='checkout')
    def checkout(self,request):
        lines=request.data.get('lines') or []
        if not lines: return Response({'detail':'Agrega productos al carrito.'},status=400)
        with transaction.atomic():
            grouped=product_map(lines)
            products={str(p.pk):p for p in Product.objects.select_for_update().filter(owner=request.user,pk__in=grouped.keys())}
            if len(products)!=len(grouped): return Response({'detail':'Uno de los productos ya no existe.'},status=400)
            for pid,qty in grouped.items():
                if products[pid].stock<qty: return Response({'detail':f'Stock insuficiente para {products[pid].name}. Disponible: {products[pid].stock}'},status=400)
            number=request.data.get('number') or f'POS-{str(timezone.now().timestamp()).replace(".","")[-8:]}'
            subtotal=sum(dec(x.get('qty'))*dec(x.get('price')) for x in lines)
            discount=dec(request.data.get('discount')); tax=dec(request.data.get('tax')); total=dec(request.data.get('total'),subtotal-discount+tax)
            clean=[]
            for line in lines:
                p=products.get(str(line.get('productId')))
                if p: clean.append({**line,'cost':float(p.cost)})
            cost_total=sum(dec(x.get('qty'))*dec(x.get('cost')) for x in clean)
            sale=Sale.objects.create(owner=request.user,number=number,customer_name=request.data.get('customerName') or 'Consumidor final',payment_method=request.data.get('paymentMethod') or 'Efectivo',date=timezone.now(),items=clean,subtotal=subtotal,discount=discount,tax=tax,total=total,cost_total=cost_total,source='pos')
            for pid,qty in grouped.items():
                p=products[pid]; before=p.stock; p.stock=before-qty; p.save(update_fields=['stock','updated_at'])
                movement(request.user,p,'exit','pos','Venta POS',number,qty,before,p.stock,'Salida automática por venta')
        return Response(serialized(request,SaleSerializer,sale),status=201)

    def update(self,request,*args,**kwargs):
        partial=kwargs.pop('partial',False)
        with transaction.atomic():
            sale=Sale.objects.select_for_update().get(pk=kwargs['pk'],owner=request.user)
            old=product_map(sale.items); incoming=request.data.copy(); new_lines=incoming.get('lines',sale.items); new=product_map(new_lines)
            ids=set(old)|set(new)
            products={str(p.pk):p for p in Product.objects.select_for_update().filter(owner=request.user,pk__in=ids)}
            for pid in ids:
                p=products.get(pid)
                if not p: continue
                delta=old.get(pid,0)-new.get(pid,0)  # positive restores stock; negative consumes more
                if p.stock+delta<0: return Response({'detail':f'Stock insuficiente para {p.name}. Disponible: {p.stock}'},status=400)
            for pid in ids:
                p=products.get(pid)
                if not p: continue
                delta=old.get(pid,0)-new.get(pid,0)
                if delta:
                    before=p.stock; p.stock=before+delta; p.save(update_fields=['stock','updated_at'])
                    movement(request.user,p,'entry' if delta>0 else 'exit','sale_edit','Corrección de venta',sale.number,abs(delta),before,p.stock)
            ser=self.get_serializer(sale,data=incoming,partial=partial); ser.is_valid(raise_exception=True); sale=ser.save()
            if hasattr(sale,'business_document'):
                doc=sale.business_document
                doc.items=sale.items; doc.subtotal=sale.subtotal; doc.discount=sale.discount; doc.tax=sale.tax; doc.total=sale.total; doc.customer_name=sale.customer_name; doc.payment_method=sale.payment_method; doc.date=sale.date; doc.save()
        return Response(serialized(request,SaleSerializer,sale))
    def partial_update(self,request,*args,**kwargs): kwargs['partial']=True; return self.update(request,*args,**kwargs)

    def destroy(self,request,*args,**kwargs):
        with transaction.atomic():
            sale=Sale.objects.select_for_update().get(pk=kwargs['pk'],owner=request.user)
            qtys=product_map(sale.items); products={str(p.pk):p for p in Product.objects.select_for_update().filter(owner=request.user,pk__in=qtys.keys())}
            for pid,qty in qtys.items():
                p=products.get(pid)
                if p:
                    before=p.stock; p.stock=before+qty; p.save(update_fields=['stock','updated_at'])
                    movement(request.user,p,'entry','sale_delete','Venta eliminada',sale.number,qty,before,p.stock)
            if hasattr(sale,'business_document'): sale.business_document.delete()
            sale.delete()
        return Response(status=204)


class DocumentViewSet(OwnedViewSet):
    queryset=BusinessDocument.objects.select_related('customer','sale').all(); serializer_class=DocumentSerializer
    def create(self,request,*args,**kwargs):
        data=request.data.copy(); lines=data.get('lines') or []
        if not lines: return Response({'detail':'Agrega al menos un producto.'},status=400)
        dtype=data.get('type') or 'quote'; number=data.get('number') or f'{"FAC" if dtype=="invoice" else "COT"}-{str(timezone.now().timestamp()).replace(".","")[-8:]}'
        with transaction.atomic():
            customer=None
            cid=data.get('customerId')
            if cid: customer=Customer.objects.filter(pk=cid,owner=request.user).first()
            subtotal=sum(dec(x.get('qty'))*dec(x.get('price')) for x in lines); tax=dec(data.get('tax')); total=dec(data.get('total'),subtotal+tax)
            sale=None
            if dtype=='invoice':
                grouped=product_map(lines); products={str(p.pk):p for p in Product.objects.select_for_update().filter(owner=request.user,pk__in=grouped.keys())}
                if len(products)!=len(grouped): return Response({'detail':'Uno de los productos ya no existe.'},status=400)
                for pid,qty in grouped.items():
                    if products[pid].stock<qty: return Response({'detail':f'Stock insuficiente para {products[pid].name}. Disponible: {products[pid].stock}'},status=400)
                cost_total=sum(dec(x.get('qty'))*dec(x.get('cost')) for x in lines)
                sale=Sale.objects.create(owner=request.user,number=number,customer_name=data.get('customerName') or 'Consumidor final',customer_id_ref=str(cid or ''),payment_method=data.get('paymentMethod') or 'Efectivo',date=timezone.now(),items=lines,subtotal=subtotal,discount=0,tax=tax,total=total,cost_total=cost_total,source='invoice')
            doc=BusinessDocument.objects.create(owner=request.user,type=dtype,number=number,customer_name=data.get('customerName') or '',customer_phone=data.get('customerPhone') or '',customer_email=data.get('customerEmail') or '',customer_address=data.get('customerAddress') or '',customer=customer,date=timezone.now(),items=lines,subtotal=subtotal,discount=0,tax=tax,tax_label=data.get('taxLabel') or 'IVA',tax_rate=dec(data.get('taxRate')),total=total,payment_method=data.get('paymentMethod') or '',notes=data.get('notes') or '',sale=sale)
            if sale:
                sale.document_id_ref=str(doc.pk); sale.save(update_fields=['document_id_ref'])
                grouped=product_map(lines); products={str(p.pk):p for p in Product.objects.select_for_update().filter(owner=request.user,pk__in=grouped.keys())}
                for pid,qty in grouped.items():
                    p=products[pid]; before=p.stock; p.stock=before-qty; p.save(update_fields=['stock','updated_at'])
                    movement(request.user,p,'exit','invoice','Factura emitida',number,qty,before,p.stock,f"Cliente: {data.get('customerName','')}" if data.get('customerName') else '')
        return Response(serialized(request,DocumentSerializer,doc),status=201)


@api_view(['GET'])
@permission_classes([AllowAny])
def public_catalog(request,slug):
    store=get_object_or_404(Store,slug=slug,catalog_public=True)
    products=Product.objects.filter(owner=store.owner,active=True).order_by('name')
    return Response({'store':serialized(request,StoreSerializer,store),'products':serialized(request,ProductSerializer,products,many=True)})
