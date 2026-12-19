"""Generación de PDF ordenados (ReportLab): registro semanal y reportes."""
from datetime import datetime, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.graphics.shapes import Drawing, Rect, String, Polygon, Line
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, KeepTogether)

import database as db

AZUL_OSC = colors.HexColor("#0b1d4d")
AZUL = colors.HexColor("#1d4ed8")
CIAN = colors.HexColor("#0891b2")
CLARO = colors.HexColor("#eaf2ff")
FILA2 = colors.HexColor("#f4f8ff")
LINEA = colors.HexColor("#9db8e8")
VERDE = colors.HexColor("#16a34a")
ROJO = colors.HexColor("#dc2626")
NARANJA = colors.HexColor("#d97706")
GRIS = colors.HexColor("#475569")

ANCHO, ALTO = A4
MARGEN = 14 * mm
ANCHO_UTIL = ANCHO - 2 * MARGEN

MESES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def soles(v):
    return "S/ {:,.2f}".format(v)


def _estilo(nombre, **kw):
    base = dict(fontName="Helvetica", fontSize=9, leading=11, textColor=colors.black)
    base.update(kw)
    return ParagraphStyle(nombre, **base)


E_TITULO = _estilo("t", fontName="Helvetica-Bold", fontSize=12, textColor=AZUL_OSC,
                   spaceBefore=8, spaceAfter=4)
E_CELDA = _estilo("c", fontSize=8.5, leading=10)


def _fecha_larga(d):
    return "%02d de %s de %d" % (d.day, MESES[d.month], d.year)


# ----------------------------------------------------------------------
class _Doc(BaseDocTemplate):
    def __init__(self, ruta, titulo, subtitulo):
        super().__init__(ruta, pagesize=A4, leftMargin=MARGEN, rightMargin=MARGEN,
                         topMargin=34 * mm, bottomMargin=16 * mm,
                         title=titulo, author="Control de Ingresos")
        self.titulo, self.subtitulo = titulo, subtitulo
        frame = Frame(MARGEN, 16 * mm, ANCHO_UTIL, ALTO - 50 * mm, id="f",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=self._pagina)])

    def _pagina(self, c, doc):
        h = 26 * mm
        # banda superior con degradado azul
        c.saveState()
        p = c.beginPath()
        p.rect(0, ALTO - h, ANCHO, h)
        c.clipPath(p, stroke=0, fill=0)
        c.linearGradient(0, ALTO - h, ANCHO, ALTO - h, (AZUL_OSC, AZUL, CIAN),
                         (0, 0.6, 1), extend=True)
        c.restoreState()
        c.saveState()
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 17)
        c.drawString(MARGEN, ALTO - 12 * mm, self.titulo)
        c.setFont("Helvetica", 10)
        c.drawString(MARGEN, ALTO - 19 * mm, self.subtitulo)
        c.setFont("Helvetica", 8)
        c.drawRightString(ANCHO - MARGEN, ALTO - 12 * mm,
                          "Generado: " + datetime.now().strftime("%d-%m-%Y %H:%M"))
        # pie
        c.setStrokeColor(LINEA)
        c.line(MARGEN, 12 * mm, ANCHO - MARGEN, 12 * mm)
        c.setFillColor(GRIS)
        c.setFont("Helvetica", 8)
        c.drawString(MARGEN, 8 * mm, "Control de Ingresos - Entradas y Salidas")
        c.drawRightString(ANCHO - MARGEN, 8 * mm, "Página %d" % doc.page)
        c.restoreState()


def _azulejos(items):
    """items: lista de (titulo, valor, color). Devuelve tabla de 'azulejos'."""
    n = len(items)
    w = ANCHO_UTIL / n
    fila1 = [Paragraph(t, _estilo("a", fontName="Helvetica-Bold", fontSize=7.5,
                                  textColor=colors.HexColor("#dbeafe"), alignment=1))
             for t, _, _ in items]
    fila2 = [Paragraph(v, _estilo("b", fontName="Helvetica-Bold", fontSize=12.5, leading=15,
                                  textColor=colors.white, alignment=1))
             for _, v, _ in items]
    t = Table([fila1, fila2], colWidths=[w] * n, rowHeights=[7 * mm, 9 * mm])
    est = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("LINEAFTER", (0, 0), (-2, -1), 3, colors.white),
           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    for i, (_, _, col) in enumerate(items):
        est.append(("BACKGROUND", (i, 0), (i, -1), col))
    t.setStyle(TableStyle(est))
    return t


def _tabla(encabezado, filas, anchos, alin_der=(), estados_col=None, bold_ultima=False):
    data = [[Paragraph("<b>%s</b>" % h, _estilo("h", fontSize=8, textColor=colors.white,
                                                  alignment=1)) for h in encabezado]]
    for f in filas:
        data.append(list(f))
    t = Table(data, colWidths=anchos, repeatRows=1)
    est = [("BACKGROUND", (0, 0), (-1, 0), AZUL),
           ("GRID", (0, 0), (-1, -1), 0.5, LINEA),
           ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
           ("FONTSIZE", (0, 1), (-1, -1), 8.5),
           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FILA2])]
    for c in alin_der:
        est.append(("ALIGN", (c, 1), (c, -1), "RIGHT"))
    if len(data) == 1:
        data.append([Paragraph("<i>Sin registros</i>", E_CELDA)] + [""] * (len(encabezado) - 1))
        t = Table(data, colWidths=anchos)
        est = est[:-1] + [("SPAN", (0, 1), (-1, 1))]
    if estados_col is not None:
        for i, f in enumerate(filas, start=1):
            v = f[estados_col]
            if v in ("CONFIRMADO", "INGRESO"):
                est.append(("TEXTCOLOR", (estados_col, i), (estados_col, i), VERDE))
            elif v == "PENDIENTE":
                est.append(("TEXTCOLOR", (estados_col, i), (estados_col, i), NARANJA))
            elif v == "GASTO":
                est.append(("TEXTCOLOR", (estados_col, i), (estados_col, i), ROJO))
            if v in ("CONFIRMADO", "PENDIENTE", "INGRESO", "GASTO"):
                est.append(("FONTNAME", (estados_col, i), (estados_col, i), "Helvetica-Bold"))
    if bold_ultima:
        est += [("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), CLARO)]
    t.setStyle(TableStyle(est))
    return t


def _p(txt):
    return Paragraph(txt, E_CELDA)


# ----------------------------------------------------------------------
# PDF 1: registro de la semana (igual a lo que se ve en pantalla)
# ----------------------------------------------------------------------
def pdf_semana(ruta, lunes):
    dom = lunes + timedelta(days=6)
    t = db.totales(lunes, dom)
    ing = db.obtener_ingresos(lunes, dom)
    gas = db.obtener_gastos(lunes, dom)
    doc = _Doc(ruta, "CONTROL DE INGRESOS",
               "Semana del %s al %s" % (db.a_texto(lunes), db.a_texto(dom)))
    h = []
    h.append(_azulejos([
        ("INGRESO TOTAL", soles(t["ingreso"]), colors.HexColor("#1d4ed8")),
        ("TOTAL EFECTIVO", soles(t["efectivo"]), colors.HexColor("#0e7490")),
        ("TOTAL YAPE", soles(t["yape"]), colors.HexColor("#4338ca")),
        ("TOTAL GASTOS", soles(t["gastos"]), colors.HexColor("#be123c")),
        ("NETO (ING. - GASTOS)", soles(t["neto"]),
         colors.HexColor("#047857") if t["neto"] >= 0 else colors.HexColor("#9f1239")),
    ]))
    if t["pendiente"]:
        h.append(Spacer(1, 3))
        h.append(Paragraph("Pendiente por confirmar (no incluido en los totales): <b>%s</b>"
                           % soles(t["pendiente"]), _estilo("pp", textColor=NARANJA)))
    h.append(Paragraph("INGRESOS", E_TITULO))
    filas = [(f, _p(d or ""), soles(e), soles(y), soles(tt), s)
             for _, f, d, e, y, tt, s in ing]
    if filas:
        filas.append(("", "TOTAL", soles(sum(i[3] for i in ing)), soles(sum(i[4] for i in ing)),
                      soles(sum(i[5] for i in ing)), ""))
    w = ANCHO_UTIL
    h.append(_tabla(["FECHA", "DETALLE", "EFECTIVO", "YAPE", "TOTAL", "ESTADO"], filas,
                    [w * .13, w * .31, w * .14, w * .13, w * .14, w * .15],
                    alin_der=(2, 3, 4), estados_col=5, bold_ultima=bool(filas)))
    h.append(Paragraph("GASTOS", E_TITULO))
    filas = [(f, _p(d or ""), soles(e)) for _, f, d, e in gas]
    if filas:
        filas.append(("", "TOTAL", soles(sum(g[3] for g in gas))))
    h.append(_tabla(["FECHA", "DETALLE", "EFECTIVO"], filas,
                    [w * .13, w * .62, w * .25], alin_der=(2,), bold_ultima=bool(filas)))
    doc.build(h)


# ----------------------------------------------------------------------
# Gráfico de barras semanales con flechas sube / baja
# ----------------------------------------------------------------------
def grafico_semanal(semanas, ancho=ANCHO_UTIL, alto=190):
    """semanas: lista de (lunes, ingreso, gastos)."""
    d = Drawing(ancho, alto)
    d.add(Rect(0, 0, ancho, alto, fillColor=colors.HexColor("#f7faff"),
               strokeColor=LINEA, strokeWidth=.6))
    izq, der, base, tope = 42, 10, 30, alto - 40
    maxv = max([s[1] for s in semanas] + [1])
    n = len(semanas)
    paso = (ancho - izq - der) / n
    bw = paso * .55
    for k in range(5):  # líneas guía
        y = base + (tope - base) * k / 4
        d.add(Line(izq, y, ancho - der, y, strokeColor=colors.HexColor("#dbe6fb"), strokeWidth=.5))
        d.add(String(izq - 4, y - 3, "%d" % (maxv * k / 4), fontSize=6.5, textAnchor="end",
                     fillColor=GRIS))
    prev = None
    for i, (lun, ing, gas) in enumerate(semanas):
        x = izq + i * paso + (paso - bw) / 2
        hh = (tope - base) * ing / maxv
        d.add(Rect(x, base, bw, hh, fillColor=AZUL, strokeColor=AZUL_OSC, strokeWidth=.5))
        d.add(Rect(x, base + hh * .55, bw, hh * .45, fillColor=colors.HexColor("#3b82f6"),
                   strokeColor=None))
        d.add(String(x + bw / 2, base + hh + 3, "S/ %.0f" % ing, fontSize=7, textAnchor="middle",
                     fillColor=AZUL_OSC, fontName="Helvetica-Bold"))
        d.add(String(x + bw / 2, base - 10, lun.strftime("%d/%m"), fontSize=7,
                     textAnchor="middle", fillColor=GRIS))
        if prev is not None and not (prev == 0 and ing == 0):
            cx, cy = x + bw / 2, alto - 24
            if prev > 0:
                var = (ing - prev) / prev * 100
            else:
                var = 100.0 if ing > 0 else 0.0
            if ing > prev:
                col, pts, txt = VERDE, [cx, cy + 6, cx + 6, cy - 4, cx - 6, cy - 4], "+%.0f%%" % var
            elif ing < prev:
                col, pts, txt = ROJO, [cx, cy - 4, cx + 6, cy + 6, cx - 6, cy + 6], "%.0f%%" % var
            else:
                col, pts, txt = GRIS, None, "0%"
            if pts:
                d.add(Polygon(pts, fillColor=col, strokeColor=col))
            else:
                d.add(Rect(cx - 6, cy, 12, 3, fillColor=col, strokeColor=col))
            d.add(String(cx + 9, cy - 1, txt, fontSize=6.5, fillColor=col,
                         fontName="Helvetica-Bold"))
        prev = ing
    d.add(String(izq, alto - 7, "Ingresos confirmados por semana (la flecha compara con la semana anterior)",
                 fontSize=7, fillColor=GRIS))
    return d


def variacion(actual, anterior):
    """(texto, 'sube'/'baja'/None)"""
    if anterior > 0:
        v = (actual - anterior) / anterior * 100
    elif actual > 0:
        v = 100.0
    else:
        return "Sin cambios", None
    if abs(v) < 0.05:
        return "Sin cambios", None
    return ("%+.1f%% vs periodo anterior" % v), ("sube" if v > 0 else "baja")


# ----------------------------------------------------------------------
# PDF 2: reporte de un periodo
# ----------------------------------------------------------------------
def pdf_reporte(ruta, desde, hasta):
    dias = (hasta - desde).days + 1
    ant_hasta = desde - timedelta(days=1)
    ant_desde = ant_hasta - timedelta(days=dias - 1)
    t = db.totales(desde, hasta)
    ta = db.totales(ant_desde, ant_hasta)
    texto_var, _ = variacion(t["ingreso"], ta["ingreso"])
    doc = _Doc(ruta, "REPORTE DE VENTAS",
               "Periodo: %s al %s" % (db.a_texto(desde), db.a_texto(hasta)))
    h = [_azulejos([
        ("INGRESO TOTAL", soles(t["ingreso"]), colors.HexColor("#1d4ed8")),
        ("EFECTIVO", soles(t["efectivo"]), colors.HexColor("#0e7490")),
        ("YAPE", soles(t["yape"]), colors.HexColor("#4338ca")),
        ("GASTOS", soles(t["gastos"]), colors.HexColor("#be123c")),
        ("NETO", soles(t["neto"]),
         colors.HexColor("#047857") if t["neto"] >= 0 else colors.HexColor("#9f1239")),
    ])]
    h.append(Spacer(1, 4))
    col = VERDE if t["ingreso"] >= ta["ingreso"] else ROJO
    flecha = "SUBIERON" if t["ingreso"] > ta["ingreso"] else (
        "BAJARON" if t["ingreso"] < ta["ingreso"] else "SE MANTUVIERON")
    h.append(Paragraph(
        "Las ventas <b>%s</b> respecto al periodo anterior (%s al %s: %s): %s" % (
            flecha, db.a_texto(ant_desde), db.a_texto(ant_hasta), soles(ta["ingreso"]), texto_var),
        _estilo("v", textColor=col, fontSize=9.5, leading=12)))
    if t["pendiente"]:
        h.append(Paragraph("Pendiente por confirmar (no incluido): <b>%s</b>" % soles(t["pendiente"]),
                           _estilo("pp", textColor=NARANJA)))
    h.append(Paragraph("COMPARATIVO SEMANAL", E_TITULO))
    h.append(grafico_semanal(db.ventas_por_semana(hasta, 8)))

    h.append(Paragraph("RESUMEN POR DÍA", E_TITULO))
    nombres = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    por_dia = db.resumen_por_dia(desde, hasta)
    filas = [("%s %s" % (nombres[d.weekday()], db.a_texto(d)), soles(i), soles(e), soles(y),
              soles(g), soles(n)) for d, i, e, y, g, n in por_dia]
    filas.append(("TOTAL", soles(t["ingreso"]), soles(t["efectivo"]), soles(t["yape"]),
                  soles(t["gastos"]), soles(t["neto"])))
    w = ANCHO_UTIL
    h.append(_tabla(["DÍA", "INGRESO", "EFECTIVO", "YAPE", "GASTOS", "NETO"], filas,
                    [w * .22, w * .16, w * .16, w * .15, w * .15, w * .16],
                    alin_der=(1, 2, 3, 4, 5), bold_ultima=True))

    h.append(Paragraph("DETALLE DE MOVIMIENTOS", E_TITULO))
    det = db.detalle_movimientos(desde, hasta)
    filas = [(f, tipo, _p(d or ""), soles(e), soles(y), soles(tt), s) for f, tipo, d, e, y, tt, s in det]
    h.append(_tabla(["FECHA", "TIPO", "DETALLE", "EFECTIVO", "YAPE", "TOTAL", "ESTADO"], filas,
                    [w * .12, w * .10, w * .28, w * .13, w * .11, w * .13, w * .13],
                    alin_der=(3, 4, 5), estados_col=6))
    doc.build(h)
