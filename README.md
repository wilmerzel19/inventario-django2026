# Super Inventario PRO V10 — React + Django

Esta versión elimina Firebase de la aplicación. React sigue siendo el frontend y Django REST API pasa a manejar autenticación, usuarios, tiendas, productos, clientes, POS, ventas, compras, gastos, documentos, movimientos de inventario e imágenes.

## Datos e imágenes

- Desarrollo: SQLite (`backend/db.sqlite3`).
- Producción: preparado para PostgreSQL mediante `DATABASE_URL`.
- Foto subida desde PC/celular: Django la guarda bajo `backend/media/stores/<usuario>/products/`.
- Logo subido: `backend/media/stores/<usuario>/branding/`.
- Imagen por enlace: se guarda como URL externa en la base de datos.
- Si existe archivo subido y URL externa, el archivo subido tiene prioridad.
- Cada registro está asociado al usuario autenticado. Un usuario nuevo comienza con inventario, ventas, compras, gastos y clientes vacíos.

> En producción, si quieres conservar archivos locales, despliega Django en un servidor con disco persistente o volumen persistente. No uses almacenamiento efímero para `media/`.

## 1. Backend Django

Requiere Python 3.10+ (tu Python 3.13 sirve).

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py makemigrations inventory
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

API local: `http://127.0.0.1:8000/api/`
Admin Django: `http://127.0.0.1:8000/admin/`

## 2. Frontend React

En otra terminal:

```powershell
cd super-inventario-pro-v10-django
Copy-Item .env.example .env
npm install
npm run dev
```

Frontend: `http://localhost:5173`

El `.env` del frontend debe incluir:

```env
VITE_API_URL=http://127.0.0.1:8000/api
VITE_GOOGLE_CLIENT_ID=
```

## 3. Login con Google (opcional)

El login normal de correo/contraseña ya funciona solo con Django. Para conservar “Continuar con Google”:

1. Crea un OAuth Client ID de tipo Web en Google Cloud.
2. Autoriza `http://localhost:5173` como JavaScript origin.
3. Copia el mismo client ID en:

Frontend `.env`:
```env
VITE_GOOGLE_CLIENT_ID=xxxxxxxx.apps.googleusercontent.com
```

Backend `backend/.env`:
```env
GOOGLE_CLIENT_ID=xxxxxxxx.apps.googleusercontent.com
```

Django valida el ID token de Google y crea el usuario/tienda la primera vez. No se usa Firebase Authentication.

## 4. PostgreSQL en producción

Ejemplo `backend/.env`:

```env
DATABASE_URL=postgresql://usuario:password@host:5432/superinventario
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=api.midominio.com
CORS_ALLOWED_ORIGINS=https://midominio.com
DJANGO_SECRET_KEY=una-clave-larga-y-privada
```

Luego:

```powershell
python manage.py migrate
python manage.py collectstatic --noinput
```

## API principal

- `POST /api/auth/register/`
- `POST /api/auth/login/`
- `POST /api/auth/google/`
- `GET /api/auth/me/`
- `/api/products/`
- `/api/customers/`
- `/api/sales/`
- `POST /api/sales/checkout/`
- `/api/purchases/`
- `/api/expenses/`
- `/api/documents/`
- `/api/movements/`
- `/api/store/`
- `GET /api/catalog/<slug>/`

## Seguridad multiusuario

Los viewsets de Django filtran todos los registros con `owner=request.user`. El frontend ya no envía un UID para decidir qué tienda leer; es el JWT autenticado quien determina los datos permitidos.
