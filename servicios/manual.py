"""
Manual de vistas: una sola fuente para la página «Ayuda y manual» y para el archivo MANUAL_DE_VISTAS.md
(se genera con `python manage.py generar_manual`). Cada vista indica quién la ve y cómo se usa.
"""
from django.urls import reverse

from .permissions import ADMIN, BODEGA, CHOFER, RECEPCION

TODOS = {ADMIN, RECEPCION, BODEGA, CHOFER}
ADM_REC = {ADMIN, RECEPCION}
ADM_BOD = {ADMIN, BODEGA}

VISTAS = [
    # (título, nombre de url, roles, para qué sirve, pasos)
    ("Ingreso", "login", TODOS, "Entrada al sistema del personal. Cada persona tiene su usuario y su rol.",
     ["Escribe tu usuario y clave.", "Si olvidaste la clave, pídele al administrador que la restablezca.", "Para salir usa el botón «Salir» del encabezado."]),
    ("Panel", "home", TODOS, "Resumen de lo que importa según tu rol: números, gráficos y lo que requiere atención.",
     ["Administrador: operación del día, resumen financiero del mes, ausencias y alertas.", "Recepción: sus solicitudes y próximas ceremonias.",
      "Bodega: stock bajo el mínimo y pedidos pendientes.", "Chofer: sus traslados del día, con botones para iniciar, avisar retraso o completar."]),
    ("Solicitudes", "solicitud_list", ADM_REC, "Lista y buscador de todos los servicios funerarios.",
     ["Busca por nombre, código, familiar o últimos 4 dígitos del teléfono.", "Filtra por estado, servicio, responsable y fechas.",
      "«Ver datos» despliega el detalle de cada fila sin salir de la lista.", "«Descargar Excel» entrega lo que muestra el buscador."]),
    ("Nueva solicitud / detalle de solicitud", "solicitud_create", ADM_REC, "Registro de un servicio y seguimiento de todo su avance.",
     ["Completa los datos del fallecido, el contacto de la familia y el tipo de servicio.", "En el detalle marca los documentos entregados y avanza las etapas.",
      "Desde el detalle también se registran abonos, se paga con Webpay, se programa el velatorio y se emiten ventas."]),
    ("Abonos y pagos", "solicitud_list", ADM_REC, "Reserva de un servicio con pagos parciales (abonos).",
     ["En el detalle de la solicitud, usa «Registrar abono»: monto (mínimo $1.000), medio y referencia.", "«Pagar con Webpay» lleva al pago con tarjeta y vuelve confirmando el abono.",
      "El saldo pendiente se actualiza solo. Solo el administrador anula un abono."]),
    ("Salas", "sala_agenda", ADM_REC, "Agenda de las salas de velatorio para evitar choques de horario.",
     ["Elige la sala en la solicitud; el sistema no deja reservar dos velatorios a la misma hora."]),
    ("Administrar salas", "sala_admin", {ADMIN}, "Alta, edición, capacidad y disponibilidad de las salas de velatorio.",
     ["«Nueva sala» crea una sala con su capacidad.", "«Desactivar» la saca de las reservas; no se puede si tiene velatorios vigentes o por venir.",
      "Solo se elimina una sala que nunca se usó; si tiene historial se desactiva para conservarlo."]),
    ("Calendario", "calendario", {ADMIN, RECEPCION, CHOFER}, "Vista mensual de ceremonias, velatorios, traslados y ausencias aprobadas.",
     ["Cambia de mes con las flechas y filtra por tipo con los botones.", "El chofer ve solo sus traslados."]),
    ("Traslados", "traslado_list", {ADMIN, RECEPCION, CHOFER}, "Programación y seguimiento de los traslados.",
     ["Recepción programa vehículo y chofer; el sistema evita solapamientos y choferes ausentes.", "El chofer marca: iniciar, retraso y completado."]),
    ("Ventas (boletas y facturas)", "venta_list", ADM_REC, "Documentos de venta emitidos a las familias o empresas.",
     ["Se emiten desde la solicitud con «Registrar venta»: el detalle viene cargado con el servicio y el féretro elegidos.", "La factura exige RUT válido, giro y dirección.",
      "Se puede imprimir o descargar en PDF. Solo el administrador anula."]),
    ("Precios", "precios", ADM_REC | {BODEGA}, "Precios de féretros (básico, clásico, premium), urnas, otros artículos y tarifas de servicios.",
     ["Bodega edita los precios de los artículos en Inventario.", "El administrador edita las tarifas y la duración de los servicios en «Editar tarifas».", "Los valores de las urnas (gama, medidas, material y precio) se ven en su propia tabla."]),
    ("Inventario (urnas, féretros y materiales)", "articulo_list", ADM_BOD, "Catálogo y stock de bodega, incluidas las medidas y fotos de féretros y urnas.",
     ["«Nuevo artículo» crea un producto: nombre, categoría, gama, precio, medidas (alto, ancho, largo en cm), material y descripción.",
      "En «Editar» sube la foto principal; en «Fotos» agrega una galería.", "Lo marcado como «mostrar en el sitio público» aparece en el catálogo de la familia."]),
    ("Pedidos de bodega", "pedido_list", ADM_BOD, "Materiales que cada solicitud necesita y su entrega.",
     ["Crea el pedido por solicitud; al entregarlo el stock se descuenta todo o nada."]),
    ("Aportes voluntarios", "aporte_list", {ADMIN}, "Registro de las donaciones y aportes que la funeraria entrega por voluntad propia (clubes y equipos deportivos, instituciones, ayuda a familias).",
     ["«Registrar aporte» pide fecha, tipo, beneficiario y monto; marca «donación en especie» si se donó un bien (el monto es su valor estimado). El detalle y la solicitud asociada son opcionales.",
      "Aparecen en el resumen de finanzas (aportes del mes) y en la hoja «Aportes» del Excel. Son informativos: no restan ventas ni cambian saldos."]),
    ("Finanzas", "finanzas", {ADMIN}, "Resumen administrativo para el dueño: ventas del mes, anticipos, saldos por cobrar, Webpay, IVA y movimientos recientes.",
     ["Compara el mes con el anterior.", "Revisa las solicitudes con mayor saldo pendiente y los últimos abonos.",
      "«Descargar Excel de finanzas» entrega un libro con resumen, ventas, abonos, aportes voluntarios, por cobrar y ventas por mes; las fechas «desde» y «hasta» filtran ventas, abonos y aportes."]),
    ("Estadísticas", "estadisticas", {ADMIN}, "Gráficos de servicios, ventas por mes, forma de pago, persona y producto, y días de ausencia.",
     ["Cada gráfico muestra sus valores como texto, no solo con color."]),
    ("Ausencias", "ausencia_list", {ADMIN}, "Gestor de permisos, vacaciones y licencias de todo el personal.",
     ["Aprueba o rechaza las solicitudes (con comentario) y registra ausencias de cualquier persona.", "Un chofer ausente no recibe traslados y no se aprueba si ya los tiene programados."]),
    ("Mis ausencias", "ausencia_mias", {RECEPCION, BODEGA, CHOFER}, "Pide un permiso, vacaciones o licencia y mira su estado.",
     ["Elige tipo y fechas; queda pendiente hasta que el administrador responda."]),
    ("Flota", "vehiculo_list", {ADMIN}, "Vehículos disponibles, en ruta o fuera de servicio.", ["Edita el estado de cada vehículo."]),
    ("Usuarios y roles", "usuario_list", {ADMIN}, "Alta de personal, asignación de rol y datos del perfil.",
     ["Crea usuarios, cambia roles (no puedes cambiar el tuyo ni dejar el sistema sin administrador) y edita perfiles.",
      "«Desactivar» quita el ingreso sin borrar el historial. No puedes desactivarte a ti mismo, ni al último administrador, ni a un chofer con traslados sin completar."]),
    ("Actividad", "actividad_list", {ADMIN}, "Registro de quién hizo qué y cuándo.", ["Útil para auditar cambios de precios, anulaciones y pagos."]),
    ("Mi perfil", "perfil", TODOS, "Tus datos de contacto (RUT, teléfono, cargo, contacto de emergencia) y cambio de clave.",
     ["Actualiza tus datos y usa «Cambiar clave» periódicamente."]),
    ("Sitio público y catálogo", "catalogo", TODOS, "Página para las familias con los servicios, féretros y urnas (con fotos, medidas y precios) y la consulta del avance.",
     ["Solo se muestran productos marcados como públicos y con precio.", "La familia consulta el avance con el código (CR-0001) y los últimos 4 dígitos del teléfono."]),
]


def vistas_para(rol):
    """Vistas visibles para un rol, con su URL; sin rol se muestran las comunes."""
    resultado = []
    for titulo, nombre, roles, para_que, pasos in VISTAS:
        if rol is not None and rol not in roles:
            continue
        if rol is None and roles != TODOS:
            continue
        resultado.append({"titulo": titulo, "url": reverse(nombre), "para_que": para_que, "pasos": pasos,
                          "roles": sorted(r for r in roles)})
    return resultado


def markdown():
    """Manual completo en Markdown, agrupado por rol."""
    nombres = {ADMIN: "Administrador (dueño)", RECEPCION: "Recepción", BODEGA: "Bodega", CHOFER: "Chofer"}
    lineas = ["# Manual de vistas — Cristo Rey", "",
              "Qué hace cada pantalla del sistema y quién la ve. Se genera con `python manage.py generar_manual`.", ""]
    for rol, nombre in nombres.items():
        lineas += [f"## {nombre}", ""]
        for titulo, url, roles, para_que, pasos in VISTAS:
            if rol not in roles:
                continue
            lineas += [f"### {titulo}", "", para_que, ""] + [f"- {p}" for p in pasos] + [""]
    lineas += ["## Usuarios de demostración", "",
               "| Usuario | Clave | Rol |", "|---|---|---|", "| admin | Admin12345! | Administrador |",
               "| msoto, paravena | Recepcion123! | Recepción |", "| hcastillo | Bodega12345! | Bodega |",
               "| lmaldonado, jsepulveda | Chofer12345! | Chofer |", "",
               "Cambia estas claves antes de usar el sistema con datos reales.", ""]
    return "\n".join(lineas)
