"""Descarga en Excel (.xlsx) de las solicitudes con sus datos, responsables y precios."""
from io import BytesIO

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .models import Articulo, Solicitud, Tarifa

VERDE = "A8DCC1"
MONEDA = '"$"#,##0'
FECHA = "dd-mm-yyyy hh:mm"
BORDE = Border(bottom=Side(style="thin", color="D9D2CE"))


def _local(dt):
    """Excel no admite fechas con zona horaria: se entrega la hora local sin zona."""
    return timezone.localtime(dt).replace(tzinfo=None) if dt else None


def _hoja(ws, titulo, columnas, filas, formatos=None, anchos=None, congelar="C2"):
    ws.title = titulo
    ws.append(columnas)
    for c in ws[1]:
        c.font = Font(bold=True, color="0D3B29")
        c.fill = PatternFill("solid", fgColor=VERDE)
        c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 32
    for fila in filas:
        ws.append(fila)
    for fila in ws.iter_rows(min_row=2):
        for c in fila:
            if isinstance(c.value, str) and c.value.startswith("="):
                c.data_type = "s"   # un dato que empieza con «=» se muestra como texto, nunca como fórmula
            c.border = BORDE
            c.alignment = Alignment(vertical="top", wrap_text=True)
            fmt = (formatos or {}).get(c.column_letter)
            if fmt and c.value is not None:
                c.number_format = fmt
    for i, col in enumerate(columnas, 1):
        ws.column_dimensions[get_column_letter(i)].width = (anchos or {}).get(get_column_letter(i), max(14, min(34, len(col) + 4)))
    ws.freeze_panes = congelar      # una sola vez: asignarlo dos veces deja el panel duplicado y Excel pide «reparar» el archivo
    ws.auto_filter.ref = ws.dimensions


def libro_solicitudes(solicitudes):
    """`solicitudes` ya viene con precios anotados (services.anotar_precios). Devuelve los bytes del .xlsx."""
    wb = Workbook()
    cols = ["Código", "Fallecido/a", "Tipo de servicio", "Ceremonia", "Lugar de la ceremonia", "Sala de velatorio",
            "Inicio velatorio", "Término velatorio", "Etapa", "Estado", "Familiar de contacto", "Teléfono", "Correo",
            "Responsable (recepción)", "Féretro elegido", "Gama", "Precio del servicio", "Precio del féretro",
            "Total referencial", "Facturado", "Abonado", "Saldo", "Documentos pendientes", "Ingresada"]
    filas = []
    from .estados import etiqueta
    for s in solicitudes:
        filas.append([
            s.codigo, s.fallecido, s.get_tipo_servicio_display(), _local(s.ceremonia_inicio), s.lugar_ceremonia,
            str(s.sala) if s.sala else "", _local(s.velatorio_inicio), _local(s.velatorio_fin), s.etapa_texto, etiqueta(s.estado),
            s.contacto_nombre, s.contacto_telefono, s.contacto_email,
            (s.responsable.get_full_name() or s.responsable.username) if s.responsable else "",
            s.feretro.nombre if s.feretro else "", s.feretro.get_gama_display() if s.feretro else "",
            s.precio_servicio, s.precio_feretro, s.total_referencial, s.facturado, s.abonado, s.saldo,
            ", ".join(d.get_tipo_display() for d in s.documentos_pendientes), _local(s.creada)])
    # Columnas: D, G, H y X son fechas; Q a V son dinero (precios, total, facturado, abonado y saldo)
    fm = {"D": FECHA, "G": FECHA, "H": FECHA, "X": FECHA, **{c: MONEDA for c in "QRSTUV"}}
    _hoja(wb.active, "Fallecidos y servicios", cols, filas, fm, {"B": 30, "D": 18, "E": 30, "G": 18, "H": 18, "I": 20, "K": 26, "M": 28, "W": 34, "X": 18})
    if solicitudes:
        n = len(solicitudes) + 1
        ws = wb.active
        ws.append([])
        ws.append(["Totales", f"{len(solicitudes)} solicitudes"] + [None] * 14 + [f"=SUM({c}2:{c}{n})" for c in "QRSTUV"])
        for c in ws[n + 2]:
            c.font = Font(bold=True)
            if c.column_letter in "QRSTUV":
                c.number_format = MONEDA

    # Hoja de precios: féretros, urnas (con medidas), otros artículos y servicios
    ws2 = wb.create_sheet()
    filas2 = [["Féretro", a.nombre, a.get_gama_display(), a.precio, a.stock, a.medidas, a.material] for a in
              Articulo.objects.filter(categoria="feretros").order_by("precio")]
    filas2 += [["Urna", a.nombre, a.get_gama_display(), a.precio, a.stock, a.medidas, a.material] for a in
               Articulo.objects.filter(categoria="urnas").order_by("precio")]
    filas2 += [["Otro artículo", a.nombre, a.get_categoria_display(), a.precio, a.stock, "", ""] for a in
               Articulo.objects.exclude(categoria__in=("feretros", "urnas")).filter(precio__gt=0).order_by("categoria", "nombre")]
    filas2 += [["Servicio", t.get_tipo_servicio_display(), "", t.precio, None, "", ""] for t in Tarifa.objects.order_by("precio")]
    _hoja(ws2, "Precios", ["Tipo", "Detalle", "Gama / categoría", "Precio (IVA incluido)", "Stock", "Medidas", "Material"], filas2,
          {"D": MONEDA}, {"A": 16, "B": 36, "C": 20, "D": 22, "F": 36, "G": 18}, congelar="A2")

    wb.calculation.fullCalcOnLoad = True
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


# --------------------------------------------------------------------------
# Libro de finanzas (solo administrador)
# --------------------------------------------------------------------------
def _hoja_f(*a, **k):
    """Hojas del libro de finanzas: solo se congela la fila de encabezados."""
    return _hoja(*a, congelar="A2", **k)


def libro_finanzas(resumen, ventas, abonos, por_cobrar, mensual, desde=None, hasta=None, aportes=()):
    """
    `resumen`: finanzas.resumen(); `ventas` y `abonos`: querysets ya filtrados por fecha; `por_cobrar`: solicitudes activas con saldo
    (precios anotados); `mensual`: [(mes, total)]; `aportes`: aportes voluntarios de la funeraria (ya filtrados por fecha). Devuelve los bytes del .xlsx.
    """
    wb = Workbook()
    ws = wb.active
    periodo = f"{desde:%d-%m-%Y}" if desde else "inicio"
    periodo += f" a {hasta:%d-%m-%Y}" if hasta else " a hoy"
    _hoja_f(ws, "Resumen", ["Indicador", "Valor", "Detalle"],
          [[t["titulo"], t["numero"] if t.get("numero") is not None else t["valor"], t["nota"]] for t in resumen["tarjetas"]] +
          [["Neto del mes", resumen["neto_mes"], ""], ["IVA del mes", resumen["iva_mes"], ""],
           ["Boletas del mes", resumen["boletas_mes"], ""], ["Facturas del mes", resumen["facturas_mes"], ""],
           ["Periodo de las hojas Ventas, Abonos y Aportes", periodo, ""], ["Generado", _local(timezone.now()), ""]],
          {"B": "General"}, {"A": 38, "B": 24, "C": 52})
    for fila, t in zip(ws.iter_rows(min_row=2), resumen["tarjetas"]):
        if t.get("dinero") and fila[1].value is not None:
            fila[1].number_format = MONEDA
    for fila in ws.iter_rows(min_row=len(resumen["tarjetas"]) + 2, max_row=len(resumen["tarjetas"]) + 3):
        fila[1].number_format = MONEDA          # neto e IVA del mes
    ws.cell(row=ws.max_row, column=2).number_format = FECHA      # «Generado»: fecha y hora, no un número

    _hoja_f(wb.create_sheet(), "Ventas", ["Documento", "Número", "Fecha", "Cliente", "RUT", "Solicitud", "Forma de pago", "Neto", "IVA", "Total", "Estado", "Emitida por"],
          [[v.get_tipo_documento_display(), v.numero, _local(v.creada), v.cliente_nombre, v.cliente_rut, v.solicitud.codigo, v.get_forma_pago_display(),
            v.neto, v.iva, v.total, "Anulada" if v.anulada else "Vigente", (v.creada_por.get_full_name() or v.creada_por.username) if v.creada_por else ""] for v in ventas],
          {"C": FECHA, "H": MONEDA, "I": MONEDA, "J": MONEDA}, {"A": 12, "B": 14, "C": 18, "D": 28, "F": 12, "G": 20, "K": 12, "L": 24})
    wv = wb["Ventas"]
    if ventas:
        n = len(ventas) + 1
        wv.append([])
        wv.append(["Total vigente", None, None, None, None, None, None, f'=SUMIFS(H2:H{n},K2:K{n},"Vigente")', f'=SUMIFS(I2:I{n},K2:K{n},"Vigente")', f'=SUMIFS(J2:J{n},K2:K{n},"Vigente")'])
        for c in wv[n + 2]:
            c.font = Font(bold=True)
            if c.column_letter in "HIJ":
                c.number_format = MONEDA

    _hoja_f(wb.create_sheet(), "Abonos", ["Fecha", "Solicitud", "Fallecido/a", "Medio", "Monto", "Estado", "Referencia", "Autorización Webpay", "Tarjeta (últimos 4)", "Registrado por"],
          [[_local(a.creado), a.solicitud.codigo, a.solicitud.fallecido, a.get_medio_display(), a.monto, a.get_estado_display(), a.referencia,
            a.codigo_autorizacion, a.tarjeta_ultimos4, (a.registrado_por.get_full_name() or a.registrado_por.username) if a.registrado_por else ""] for a in abonos],
          {"A": FECHA, "E": MONEDA}, {"A": 18, "C": 28, "D": 20, "G": 28, "H": 18, "I": 14, "J": 24})

    _hoja_f(wb.create_sheet(), "Aportes", ["Fecha", "Tipo", "Beneficiario", "Monto", "Forma", "Detalle", "Solicitud asociada", "Registrado por"],
          [[a.fecha, a.get_tipo_display(), a.beneficiario, a.monto, "En especie" if a.en_especie else "Dinero", a.motivo, a.solicitud.codigo if a.solicitud else "",
            (a.registrado_por.get_full_name() or a.registrado_por.username) if a.registrado_por else ""] for a in aportes],
          {"A": "dd-mm-yyyy", "D": MONEDA}, {"B": 36, "C": 30, "E": 12, "F": 36, "G": 18, "H": 24})
    wa = wb["Aportes"]
    if aportes:
        n = len(aportes) + 1
        wa.append([])
        wa.append(["Total aportes", None, None, f"=SUM(D2:D{n})"])
        for c in wa[n + 2]:
            c.font = Font(bold=True)
            if c.column_letter == "D":
                c.number_format = MONEDA

    _hoja_f(wb.create_sheet(), "Por cobrar", ["Solicitud", "Fallecido/a", "Servicio", "Ceremonia", "Familiar de contacto", "Teléfono", "Total referencial", "Abonado", "Facturado", "Saldo"],
          [[s.codigo, s.fallecido, s.get_tipo_servicio_display(), _local(s.ceremonia_inicio), s.contacto_nombre, s.contacto_telefono,
            s.total_referencial, s.abonado, s.facturado, s.saldo] for s in por_cobrar],
          {"D": FECHA, "G": MONEDA, "H": MONEDA, "I": MONEDA, "J": MONEDA}, {"B": 28, "C": 24, "D": 18, "E": 26, "F": 18})

    _hoja_f(wb.create_sheet(), "Ventas por mes", ["Mes", "Ventas vigentes (IVA incluido)"], [[m, t] for m, t in mensual], {"B": MONEDA}, {"A": 14, "B": 30})

    wb.calculation.fullCalcOnLoad = True
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
