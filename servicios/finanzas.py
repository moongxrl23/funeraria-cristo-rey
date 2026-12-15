"""
Resumen financiero y estadísticas para el administrador (la persona dueña del negocio).

Criterio (se explica también en pantalla):
- «Ventas» = boletas y facturas vigentes (no anuladas). Al emitirlas se asume cobrado el total según su forma de pago.
- «Anticipos por documentar» = abonos confirmados de solicitudes que aún no tienen boleta o factura vigente.
- «Por cobrar» = saldo de las solicitudes activas: total de referencia menos lo abonado o facturado.
- Los precios incluyen IVA; el neto y el IVA se calculan al emitir cada documento.
"""
from collections import defaultdict
from datetime import timedelta

from django.db.models import Count, Sum
from django.utils import timezone

from . import graficos, services
from .models import Abono, Aporte, Ausencia, Solicitud, Venta, VentaItem
from .graficos import MESES, _filas, _grafico, clp, clp_corto


def _inicio_mes(f, desplazamiento=0):
    m = f.month - 1 + desplazamiento
    return f.replace(year=f.year + m // 12, month=m % 12 + 1, day=1, hour=0, minute=0, second=0, microsecond=0)


def _variacion(actual, anterior):
    if not anterior:
        return None
    return round(100 * (actual - anterior) / anterior)


def resumen():
    ahora = timezone.localtime()
    mes = _inicio_mes(ahora)
    mes_ant = _inicio_mes(ahora, -1)
    vigentes = Venta.objects.filter(anulada=False)
    del_mes = vigentes.filter(creada__gte=mes)
    del_mes_ant = vigentes.filter(creada__gte=mes_ant, creada__lt=mes)

    def suma(qs, campo="total"):
        return qs.aggregate(t=Sum(campo))["t"] or 0

    ventas_mes, ventas_ant = suma(del_mes), suma(del_mes_ant)
    n_mes = del_mes.count()
    con_venta = set(vigentes.values_list("solicitud_id", flat=True))
    anticipos = Abono.objects.filter(estado=Abono.Estado.CONFIRMADO).exclude(solicitud_id__in=con_venta)

    activas = services.anotar_precios(list(Solicitud.objects.exclude(etapa=Solicitud.Etapa.FINALIZADO)
                                           .select_related("feretro").prefetch_related("ventas", "abonos")))
    por_cobrar = sum(s.saldo for s in activas)
    webpay = Abono.objects.filter(estado=Abono.Estado.CONFIRMADO, medio=Abono.Medio.WEBPAY, creado__gte=mes)
    anuladas = Venta.objects.filter(anulada=True, creada__gte=mes)
    aportes = Aporte.objects.all()
    aportes_mes = aportes.filter(fecha__gte=mes.date())
    n_aportes = aportes_mes.count()
    return {
        "mes_nombre": f"{MESES[mes.month - 1]} {mes.year}",
        "tarjetas": [
            {"titulo": "Ventas del mes", "valor": clp(ventas_mes), "nota": f"{n_mes} documento{'s' if n_mes != 1 else ''} emitido{'s' if n_mes != 1 else ''}",
             "variacion": _variacion(ventas_mes, ventas_ant), "numero": ventas_mes, "dinero": True},
            {"titulo": "Anticipos por documentar", "valor": clp(suma(anticipos, "monto")), "nota": "Abonos de solicitudes sin boleta ni factura",
             "numero": suma(anticipos, "monto"), "dinero": True},
            {"titulo": "Por cobrar", "valor": clp(por_cobrar), "nota": f"Saldo de {sum(1 for s in activas if s.saldo)} solicitudes activas",
             "numero": por_cobrar, "dinero": True},
            {"titulo": "Ticket promedio", "valor": clp(ventas_mes // n_mes) if n_mes else "—", "nota": "Venta promedio del mes",
             "numero": ventas_mes // n_mes if n_mes else None, "dinero": True},
            {"titulo": "Cobrado con Webpay", "valor": clp(suma(webpay, "monto")), "nota": f"{webpay.count()} pago(s) este mes",
             "numero": suma(webpay, "monto"), "dinero": True},
            {"titulo": "Aportes voluntarios del mes", "valor": clp(suma(aportes_mes, "monto")),
             "nota": f"{n_aportes} aporte{'s' if n_aportes != 1 else ''} de la funeraria · {clp(suma(aportes, 'monto'))} en total",
             "numero": suma(aportes_mes, "monto"), "dinero": True},
            {"titulo": "Anuladas en el mes", "valor": str(anuladas.count()), "nota": clp(suma(anuladas)) + " anulados", "numero": anuladas.count(), "dinero": False},
        ],
        "iva_mes": suma(del_mes, "iva"), "neto_mes": suma(del_mes, "neto"),
        "boletas_mes": del_mes.filter(tipo_documento="boleta").count(), "facturas_mes": del_mes.filter(tipo_documento="factura").count(),
        "ultimas_ventas": list(vigentes.select_related("solicitud", "creada_por")[:6]),
        "ultimos_aportes": list(aportes.select_related("solicitud")[:6]),
        "ultimos_abonos": list(Abono.objects.filter(estado=Abono.Estado.CONFIRMADO).select_related("solicitud")[:6]),
        "pendientes_cobro": sorted((s for s in activas if s.saldo), key=lambda s: -s.saldo)[:6],
    }


# --------------------------------------------------------------------------
# Gráficos de dinero
# --------------------------------------------------------------------------
def ventas_por_medio():
    pagos = dict(Venta.Pago.choices)
    tot = defaultdict(int)
    for k, v in vigentes_por("forma_pago"):
        tot[pagos.get(k, k)] += v
    items = sorted(((k, v, None) for k, v in tot.items()), key=lambda x: -x[1])
    return _grafico("medios", "Ventas por forma de pago", "h", _filas(items, clp), "Boletas y facturas vigentes, todo el historial.")


def vigentes_por(campo):
    return Venta.objects.filter(anulada=False).values_list(campo).annotate(t=Sum("total")).order_by()


def ventas_por_servicio():
    nombres = dict(Solicitud.Servicio.choices)
    tot = defaultdict(int)
    for tipo, v in Venta.objects.filter(anulada=False).values_list("solicitud__tipo_servicio").annotate(t=Sum("total")).order_by():
        tot[nombres.get(tipo, tipo)] += v
    items = sorted(((k, v, None) for k, v in tot.items()), key=lambda x: -x[1])
    return _grafico("ventas_servicio", "Ventas por tipo de servicio", "h", _filas(items, clp))


def ventas_por_persona():
    tot = defaultdict(int)
    for v in Venta.objects.filter(anulada=False).select_related("creada_por"):
        u = v.creada_por
        tot[(u.get_full_name() or u.username) if u else "Sin registro"] += v.total
    items = sorted(((k, v, None) for k, v in tot.items()), key=lambda x: -x[1])
    return _grafico("ventas_persona", "Ventas por persona que las emitió", "h", _filas(items, clp))


def productos_mas_vendidos(limite=6):
    filas = (VentaItem.objects.filter(venta__anulada=False).values("descripcion").annotate(n=Sum("cantidad")).order_by("-n")[:limite])
    return _grafico("productos", "Productos y servicios más vendidos", "h", _filas([(f["descripcion"], f["n"], None) for f in filas]), "Unidades vendidas.")


def solicitudes_por_mes(meses=6):
    hoy = _inicio_mes(timezone.localtime())
    claves = [_inicio_mes(hoy, -i) for i in range(meses - 1, -1, -1)]
    cuenta = dict.fromkeys(((c.year, c.month) for c in claves), 0)
    for f in Solicitud.objects.filter(creada__gte=claves[0]).values_list("creada", flat=True):
        f = timezone.localtime(f)
        if (f.year, f.month) in cuenta:
            cuenta[(f.year, f.month)] += 1
    items = [(MESES[m - 1], n, None) for (a, m), n in cuenta.items()]
    return _grafico("sol_mes", "Solicitudes por mes", "v", _filas(items), "Servicios solicitados cada mes.")


def dias_de_ausencia():
    hoy = timezone.localdate()
    desde = hoy.replace(month=1, day=1)
    tot = defaultdict(int)
    for a in Ausencia.objects.filter(estado=Ausencia.Estado.APROBADA, hasta__gte=desde).select_related("usuario"):
        ini, fin = max(a.desde, desde), a.hasta
        tot[a.usuario.get_full_name() or a.usuario.username] += (fin - ini).days + 1
    items = sorted(((k, v, None) for k, v in tot.items()), key=lambda x: -x[1])
    return _grafico("aus_dias", "Días de ausencia aprobados este año", "h", _filas(items, lambda n: f"{n} d"))


def estadisticas():
    return [solicitudes_por_mes(), graficos.servicios_por_tipo(list(Solicitud.objects.all())), graficos.ingresos_mensuales(12),
            ventas_por_servicio(), ventas_por_medio(), ventas_por_persona(), productos_mas_vendidos(), dias_de_ausencia()]


def ingresos_mensuales_datos(meses):
    """[(«nov 2026», total)] de los últimos meses, para la hoja «Ventas por mes» del Excel de finanzas."""
    ahora = timezone.localtime()
    inicio = _inicio_mes(ahora)
    claves = [_inicio_mes(inicio, -i) for i in range(meses - 1, -1, -1)]
    totales = {(c.year, c.month): 0 for c in claves}
    for v in Venta.objects.filter(anulada=False, creada__gte=claves[0]).only("creada", "total"):
        f = timezone.localtime(v.creada)
        if (f.year, f.month) in totales:
            totales[(f.year, f.month)] += v.total
    return [(f"{MESES[m - 1]} {a}", t) for (a, m), t in totales.items()]
