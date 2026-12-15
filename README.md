# Cristo Rey — Sistema de gestión de servicios funerarios

Django 6.1 + Django REST Framework + PostgreSQL. Seguimiento de cada servicio funerario desde que la familia
lo solicita hasta que termina, con salas de velatorio, traslados, bodega de materiales y una vista pública
para que la familia consulte el avance.

Todos los datos de demostración son ficticios.

## Roles

| Rol | Qué hace |
|---|---|
| **Administrador** (superusuario) | Todo: usuarios y roles, flota, actividad, eliminar solicitudes, Django Admin. |
| **Recepción** (2) | Crea y gestiona solicitudes, marca documentos, avanza etapas, agenda salas y programa traslados. |
| **Bodega** (1) | Inventario, entradas y salidas de stock, pedidos de materiales por solicitud. |
| **Chofer** (2) | Ve **solo sus** traslados y los marca: iniciar, retraso, completado. |

Los roles son grupos de Django (`Recepcionista`, `Bodega`, `Chofer`); el administrador es superusuario.
La misma regla (`servicios/permissions.py`) protege las pantallas y la API. Solo el administrador crea usuarios
(menú *Usuarios y roles*).

## Calendario, buscador, precios y ventas

- **Calendario** (`/calendario/`): vista mensual con ceremonias, velatorios y traslados (filtrable por tipo). Recepción y
  administrador ven todo; cada chofer ve solo sus traslados. En el celular se muestra como agenda.
- **Buscador de solicitudes**: por persona, código, familiar o últimos 4 dígitos del teléfono, y por estado, tipo de servicio,
  responsable y rango de fechas. Cada fila se **despliega** para ver contacto, velatorio, responsable, féretro y precios.
  **Descargar Excel** entrega lo que muestra el buscador (hoja «Fallecidos y servicios» y hoja «Precios»).
- **Precios** (`/precios/`): féretros básico, clásico y premium, tarifas por tipo de servicio y otros artículos
  (valores con IVA incluido). Bodega edita los precios de artículos (Inventario); el administrador, las tarifas de servicios.
  Cada solicitud puede tener un **féretro elegido**.
- **Ventas**: desde una solicitud, *Registrar venta* (recepción y administrador). Se elige boleta o factura (la factura exige
  RUT válido, giro y dirección), los productos salen del catálogo con su precio vigente, y se calcula neto, IVA 19 % y total.
  Se puede ver, imprimir o **descargar en PDF**. Solo el administrador anula. Registrar una venta no descuenta stock:
  los materiales salen de bodega con los pedidos.
- Los datos del emisor (razón social, RUT, dirección) están en `EMPRESA` de `config/settings.py` (o variables
  `EMPRESA_RAZON_SOCIAL`, `EMPRESA_RUT`, `EMPRESA_DIRECCION`). Los documentos son **comprobantes internos**: no reemplazan
  la boleta o factura electrónica que se emite ante el SII.

## Imágenes, ausencias, tema verde y navegación sin recargar

- **Fotos de féretros y urnas**: Bodega sube la foto al editar un artículo (Inventario → Editar → *Foto*; JPG, PNG o WebP de
  hasta 3 MB; se valida que sea una imagen real). La foto aparece en el sitio público y como miniatura en el inventario; sin
  foto se muestra una ilustración. Los archivos quedan en la carpeta `media/` (en EC2 los sirve Nginx).
- **Ausencias del personal**: cada persona pide un permiso, vacaciones o licencia en *Mis ausencias*. El administrador las
  aprueba o rechaza (con comentario) desde el **panel** o desde *Ausencias*, registra ausencias de cualquier persona y ve
  quién falta hoy y en los próximos 14 días. Las aprobadas aparecen en el **calendario** (tipo *Ausencias*).
  Reglas: no se solapan las de una misma persona, no más de 60 días, el personal no pide fechas pasadas, un chofer ausente no
  recibe traslados y no se aprueba una ausencia si el chofer tiene traslados programados esos días.
- **Tema verde claro**: verde menta suave con texto oscuro; los colores están en las variables de `static/css/cristorey.css` (contrastes verificados) y los del PDF y Excel en `documentos_pdf.py` y `exportacion.py`. Las imágenes de fondo (`static/img/fondo-patron.svg` y `fondo-hero.svg`) se pueden reemplazar por otras.
- **Navegación sin recargar (AJAX)**: `static/js/cristorey.js` actualiza solo el contenido al navegar, enviar formularios,
  marcar documentos, aprobar ausencias o buscar (la búsqueda es en vivo). Conserva el scroll y el foco, funciona con los
  botones atrás y adelante, anuncia los mensajes a lectores de pantalla y, si JavaScript falla o está desactivado, todo
  sigue funcionando como páginas normales. Las descargas (Excel, PDF), el ingreso y la salida no se interceptan.

## Urnas con medidas, servicios, perfiles, abonos y Webpay

- **Urnas y féretros**: Bodega administra el catálogo completo en *Inventario* (crear, editar, eliminar) con medidas (alto, ancho, largo en cm),
  material, precio, descripción, foto principal y galería de fotos adicionales. Todo se muestra en el sitio público.
- **Servicios**: el administrador edita las tarifas en *Precios → Editar tarifas*: precio, qué incluye, **duración estimada** y si se ofrece.
- **Perfiles**: cada persona edita sus datos en *Mi perfil* (RUT validado, teléfono, cargo, contacto de emergencia) y cambia su clave;
  el administrador edita los perfiles y el rol de cualquiera (*Usuarios y roles*), sin poder quitarse su propio rol ni dejar al sistema sin administrador.
- **Abonos de reserva**: desde una solicitud se registra un abono (efectivo, transferencia, tarjeta) de al menos $1.000 y nunca mayor al saldo;
  el saldo pendiente se ve en la solicitud. Solo el administrador anula.
- **Transbank Webpay Plus**: *Pagar con Webpay* lleva al cliente al pago y vuelve confirmando el abono (monto verificado, resultado idempotente,
  si Transbank no responde queda pendiente). Por defecto usa el **ambiente de pruebas** con tarjetas de prueba: no se cobra dinero real.
  Para producción define `TRANSBANK_ENV=production`, `TRANSBANK_COMMERCE_CODE` y `TRANSBANK_API_KEY` en `.env` (los entrega Transbank
  al contratar) y usa una URL pública con HTTPS, porque Webpay debe poder volver a tu sitio.

## Finanzas, estadísticas, ayuda y correos opcionales

- **Resumen financiero del dueño** (solo administrador): en el panel y en *Finanzas* — ventas del mes y variación frente al mes anterior,
  anticipos por documentar, saldo por cobrar, ticket promedio, cobros con Webpay, anulaciones, IVA del mes, mayores saldos y últimos abonos y ventas.
  Criterio: al emitir una boleta o factura se asume cobrado su total; el saldo de una solicitud es su total menos lo abonado o facturado.
- **Estadísticas** (solo administrador): solicitudes por mes, servicios más pedidos, ventas por mes, tipo de servicio, forma de pago y persona,
  productos más vendidos y días de ausencia aprobados.
- **Ficha de la solicitud**: ahora muestra tiempos del servicio, saldo, abonos, el formulario de abono y *Pagar con Webpay*.
- **Catálogo público**: muestra medidas (largo, ancho, alto), material, foto principal y fotos adicionales de cada féretro y urna.
- **Correos opcionales**: al emitir una boleta o factura, y al registrar un abono, hay una casilla «enviar por correo» (apagada por defecto).
  `ENVIAR_CORREOS=False` en el `.env` apaga todo envío. Sin `EMAIL_HOST` los correos se imprimen en la consola.
- **Ayuda y manual**: la página *Ayuda y manual* explica las pantallas de cada rol; el mismo contenido está en `MANUAL_DE_VISTAS.md`
  (se regenera con `python manage.py generar_manual`).
- **Base de datos**: diagrama y descripción en `docs/BASE_DE_DATOS.md`.

## Excel, exportación de finanzas, usuarios, salas y urnas

- **Excel de solicitudes**: corregido. El saldo y lo abonado salen como dinero (antes el saldo salía con formato de fecha), las fechas tienen su formato,
  los totales suman también lo abonado y el saldo, un dato que empiece con «=» se muestra como texto y la hoja *Precios* incluye urnas con medidas y material.
- **Exportación de finanzas** (solo administrador): en *Finanzas*, «Descargar Excel de finanzas» con hojas Resumen, Ventas, Abonos, Por cobrar y Ventas por mes;
  las fechas desde y hasta filtran Ventas y Abonos.
- **Desactivar usuarios**: quita el ingreso sin borrar el historial. No se puede desactivar a uno mismo, al último administrador activo ni a un chofer con traslados sin completar.
- **Administrar salas** (solo administrador): crear, editar capacidad, activar o desactivar y eliminar. No se desactiva una sala con velatorios vigentes y solo se elimina una nunca usada.
- **Valores de urnas**: las urnas tienen gama (opcional), precio, medidas y material; se ven en *Precios*, en el sitio público y en el Excel.

## Cambios recientes: etiquetas y aportes voluntarios

- **Etiquetas eliminadas**: se quitó el módulo completo (modelo, pantalla, filtro del listado, columna del Excel y menú). La migración `0006` borra la tabla y la relación con las solicitudes.
- **Aportes voluntarios** (solo administrador, dentro de *Finanzas*): registro de lo que la funeraria entrega por voluntad propia (donaciones a clubes o equipos deportivos, a instituciones o comunidades, ayuda a una familia u otro aporte; en dinero o en especie) con fecha, beneficiario, monto, detalle y solicitud asociada opcional.
  Se ve en el resumen financiero (aportes del mes y total histórico), en el listado `/finanzas/aportes/` y en la hoja «Aportes» del Excel de finanzas. Es informativo: no resta ventas ni cambia saldos.

## Reglas de negocio (en `servicios/services.py`)

- Una **sala** no puede tener dos velatorios en el mismo horario.
- Un **vehículo** o un **chofer** no pueden tener dos traslados activos que se solapen; el vehículo debe estar utilizable.
- Los traslados siguen un flujo: programado → en camino → (retrasado) → completado.
- Cada solicitud tiene 3 **documentos**; no se puede avanzar a *Ceremonia* con documentos pendientes.
- El **estado** de la solicitud se calcula: *finalizada*, *en curso*, *documentos pendientes* y *urgente*
  (faltan documentos y la ceremonia es en menos de 24 h).
- El **stock** nunca queda negativo; entregar un pedido descuenta todo o nada, de forma atómica.
- **Vista de la familia** (`/familia/`): código (CR-0001) + últimos 4 dígitos del teléfono, con límite de intentos por IP.
- **Avisos por correo** a familias con documentos pendientes (máximo uno cada 24 h).
- **Registro de actividad** de lo que hace cada persona.

## Probar en tu computador

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1          # Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
$env:USE_SQLITE="True"               # Linux/Mac: export USE_SQLITE=True   (sin PostgreSQL)
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Abre http://127.0.0.1:8000/ e ingresa con:

| Usuario | Clave | Rol |
|---|---|---|
| admin | Admin12345! | Administrador |
| msoto, paravena | Recepcion123! | Recepción |
| hcastillo | Bodega12345! | Bodega |
| lmaldonado, jsepulveda | Chofer12345! | Chofer |

Para la vista de la familia prueba el código `CR-0001` con los dígitos `0142`.
**Cambia estas claves o crea tus usuarios antes de usar el sistema de verdad.**

Con PostgreSQL: copia `.env.example` a `.env`, ajusta los valores y no definas `USE_SQLITE`.

## Pruebas

```
USE_SQLITE=True python manage.py test
```
144 pruebas: modelos, solapamientos, etapas, stock, pedidos, traslados, permisos por rol (pantallas y API),
vista de la familia, avisos, buscador, Excel, calendario, precios, ventas (IVA, RUT, PDF) y datos de demostración.

## API

Bajo `/api/` (sesión o `SessionAuthentication`): `solicitudes`, `documentos`, `salas`, `vehiculos`, `traslados`,
`articulos`, `movimientos`, `pedidos`, `actividad`, `tarifas` y `ventas` (estas dos de solo lectura). Acciones: `POST /api/solicitudes/<id>/avanzar/`,
`POST /api/traslados/<id>/estado/` (`{"accion": "iniciar|retraso|completar"}`), `POST /api/pedidos/<id>/entregar/`.
Las reglas de negocio responden **400** con el motivo; sin permiso, **403**.

## Despliegue en AWS EC2 (una sola instancia)

Requisitos: instancia **Ubuntu 24.04** (Django 6 necesita Python 3.12 o superior) y Security Group con los puertos **22**, **80** y, si usas dominio con HTTPS, **443**.

1. Sube el proyecto a la instancia como `~/cristorey` (git clone o copiando el zip).
2. Ejecuta (con dominio propio: `DOMINIO=www.tudominio.cl bash deploy/setup_ec2.sh`):
   ```bash
   cd ~/cristorey
   bash deploy/setup_ec2.sh
   venv/bin/python manage.py createsuperuser      # tu administrador; o seed_demo para datos de ejemplo
   ```
   El script instala PostgreSQL, Nginx y gunicorn (servicio `cristorey`), crea el `.env` con claves aleatorias y sirve `/media/` (fotos).
   Es idempotente: se puede repetir tras actualizar el código (o usa `bash deploy/actualizar.sh`).
3. **Dominio y HTTPS**: apunta el dominio a la IP de la instancia (registro A) y ejecuta `bash deploy/https_dominio.sh www.tudominio.cl tu@correo.cl`.
4. **Webpay real**: en `~/cristorey/.env` pon `TRANSBANK_ENV=production`, `TRANSBANK_COMMERCE_CODE` y `TRANSBANK_API_KEY` (los entrega Transbank)
   y `sudo systemctl restart cristorey`. Webpay exige HTTPS. Sin esas claves funciona en modo de pruebas (sin dinero real).
5. **Correos reales**: completa `EMAIL_HOST`, `EMAIL_USER`, `EMAIL_PASSWORD` y `DEFAULT_FROM_EMAIL` en `.env`.
6. **Tareas diarias**: `crontab -e` y pega `deploy/cron_avisos.txt` (avisos a familias y respaldo de base de datos y fotos en `~/respaldos`).
7. Datos de la empresa para boletas y facturas: `EMPRESA_RAZON_SOCIAL`, `EMPRESA_RUT`, `EMPRESA_DIRECCION` en `.env`.
8. Si la IP pública cambia (AWS Academy al reiniciar), actualiza `DJANGO_ALLOWED_HOSTS` y `DJANGO_CSRF_TRUSTED_ORIGINS` y reinicia con `sudo systemctl restart cristorey`.
9. Antes de usar datos reales: cambia las claves de demostración o no cargues `seed_demo`.

## Estructura

```
config/                 ajustes, urls, wsgi
servicios/
  models.py             Sala, Vehiculo, Solicitud, Documento, Traslado, Articulo, Pedido, Movimiento, Actividad, Tarifa, Venta, Abono, Aporte, Ausencia, Perfil
  finanzas.py / manual.py   resumen financiero, estadísticas y manual de vistas
  services.py           reglas de negocio (solapamientos, etapas, stock, avisos)
  permissions.py        roles y permisos (pantallas y API)
  views.py / forms.py   pantallas
  api.py / serializers.py   API REST
  admin.py              Django Admin personalizado
  estados.py            tabla única de estados (color + ícono + texto)
  management/commands/  seed_demo, avisar_documentos
  tests.py
templates/  static/     interfaz (guía de diseño Cristo Rey: verde menta claro, 15 px, foco visible)
deploy/                 setup_ec2.sh, actualizar.sh, https_dominio.sh, respaldo.sh, servicio systemd, Nginx, cron
docs/                   diagrama y descripción de la base de datos
```
