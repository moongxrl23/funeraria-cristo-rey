# Base de datos — Cristo Rey

Motor: **PostgreSQL** (SQLite solo para pruebas locales con `USE_SQLITE=True`). Las tablas las crean las migraciones de `servicios/migrations/`
(`python manage.py migrate`). Diagrama entidad-relación: `diagrama_bd.png` (fuente editable: `diagrama_bd.mmd`, formato Mermaid).

![Diagrama entidad-relación](diagrama_bd.png)

| Tabla | Para qué sirve |
|---|---|
| `auth_user`, `auth_group` | Personal y roles (Administrador = superusuario; grupos Recepcionista, Bodega, Chofer). |
| `servicios_perfil` | Datos de contacto del personal (RUT, teléfono, cargo, contacto de emergencia). |
| `servicios_solicitud` | Cada servicio funerario: fallecido, familia, tipo de servicio, ceremonia, etapa, sala, féretro elegido, responsable. |
| `servicios_documento` | Los 3 documentos que exige cada solicitud y si fueron entregados. |
| `servicios_sala`, `servicios_vehiculo` | Salas de velatorio y flota. |
| `servicios_traslado` | Traslados programados (vehículo, chofer, estado). |
| `servicios_articulo`, `servicios_articulofoto` | Inventario y catálogo: féretros, urnas y materiales, con precio, medidas, foto principal y galería. |
| `servicios_pedido`, `servicios_pedidoitem`, `servicios_movimiento` | Pedidos de materiales por solicitud y entradas/salidas de stock. |
| `servicios_tarifa` | Precio y duración estimada de cada tipo de servicio. |
| `servicios_venta`, `servicios_ventaitem` | Boletas y facturas con su detalle, neto, IVA y total. |
| `servicios_abono` | Abonos de reserva (efectivo, transferencia, tarjeta o Webpay) con su estado. |
| `servicios_ausencia` | Permisos, vacaciones y licencias del personal y su aprobación. |
| `servicios_aporte` | Aportes voluntarios de la funeraria (fecha, tipo, beneficiario, monto, motivo, solicitud opcional). |
| `servicios_actividad` | Registro de auditoría de lo que hace cada persona. |

Reglas importantes que protege la base de datos y el código: código de solicitud único, número de boleta/factura único y correlativo,
nombre de artículo único, una sola tarifa por tipo de servicio, stock nunca negativo y eliminación protegida de solicitudes con ventas o abonos.

## Respaldo y restauración

`deploy/respaldo.sh` guarda cada noche la base de datos y las fotos en `~/respaldos` (14 días). Para restaurar:

```bash
gunzip -c ~/respaldos/db_FECHA.sql.gz | PGPASSWORD=TU_CLAVE psql -h localhost -U cristorey cristorey
tar -xzf ~/respaldos/media_FECHA.tar.gz -C ~/cristorey
```
