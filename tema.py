"""Tema 'tecnológico' azul con degradados y widgets propios (solo tkinter)."""
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

# ---- Paleta ----
BG = "#0a1224"          # fondo general
PANEL = "#101c36"       # paneles
PANEL2 = "#14244a"
BORDE = "#1f3a73"
TXT = "#e8f1ff"
TXT2 = "#8fb0e6"
CIAN = "#22d3ee"
AZUL = "#2563eb"
AZUL_OSC = "#1e3a8a"
VERDE = "#22c55e"
ROJO = "#f06e6e"
NARANJA = "#f59e0b"
FILA_A = "#0f1b36"
FILA_B = "#132447"
SEL = "#1d4ed8"

# degradados (color inicial, color final)
G_AZUL = ("#38bdf8", "#1d4ed8")
G_CIAN = ("#22d3ee", "#0e7490")
G_VERDE = ("#34d399", "#047857")
G_ROJO = ("#fb7185", "#be123c")
G_NARANJA = ("#fbbf24", "#c2410c")
G_VIOLETA = ("#818cf8", "#4338ca")
G_HEADER = ("#0b1d4d", "#1d4ed8", "#0891b2")
G_GRIS = ("#475569", "#1e293b")

FUENTE = "Segoe UI"


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mezclar(c1, c2, t):
    a, b = _hex(c1), _hex(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def degradado(canvas, w, h, colores, horizontal=True, tag="grad", pasos=None):
    """Dibuja un degradado (2 o 3 colores) cubriendo w x h en el canvas."""
    canvas.delete(tag)
    if w < 2 or h < 2:
        return
    largo = w if horizontal else h
    pasos = pasos or min(largo, 120)
    tramos = len(colores) - 1
    for i in range(pasos):
        t = i / max(pasos - 1, 1)
        k = min(int(t * tramos), tramos - 1)
        tt = (t * tramos) - k
        col = mezclar(colores[k], colores[k + 1], tt)
        if horizontal:
            x0, x1 = i * w / pasos, (i + 1) * w / pasos + 1
            canvas.create_rectangle(x0, 0, x1, h, outline="", fill=col, tags=tag)
        else:
            y0, y1 = i * h / pasos, (i + 1) * h / pasos + 1
            canvas.create_rectangle(0, y0, w, y1, outline="", fill=col, tags=tag)
    canvas.tag_lower(tag)


def rect_redondo(canvas, x0, y0, x1, y1, r, **kw):
    pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
           x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
    return canvas.create_polygon(pts, smooth=True, **kw)


# ----------------------------------------------------------------------
class BotonDegradado(tk.Canvas):
    """Botón con degradado azul/tecnológico y efecto al pasar el mouse."""

    def __init__(self, master, texto, comando, colores=G_AZUL, alto=36,
                 fuente=(FUENTE, 10, "bold"), fondo=PANEL, **kw):
        super().__init__(master, height=alto, bg=fondo, highlightthickness=0,
                         cursor="hand2", **kw)
        self.texto, self.comando, self.colores = texto, comando, colores
        self.fuente, self.alto = fuente, alto
        self.hover = False
        self.activo = True
        self.bind("<Configure>", lambda e: self.dibujar())
        self.bind("<Enter>", lambda e: self._h(True))
        self.bind("<Leave>", lambda e: self._h(False))
        self.bind("<ButtonRelease-1>", self._click)

    def _h(self, v):
        self.hover = v
        self.dibujar()

    def _click(self, e):
        if self.activo and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self.comando()

    def dibujar(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4:
            return
        self.delete("all")
        c1, c2 = self.colores
        if self.hover:
            c1, c2 = mezclar(c1, "#ffffff", 0.18), mezclar(c2, "#ffffff", 0.12)
        # degradado vertical recortado con esquinas "redondeadas" simples
        for i in range(h):
            t = i / max(h - 1, 1)
            col = mezclar(c1, c2, t)
            inset = 0
            if i < 3:
                inset = (3 - i)
            elif i > h - 4:
                inset = i - (h - 4)
            self.create_line(inset, i, w - inset, i, fill=col)
        self.create_text(w / 2, h / 2, text=self.texto, fill="white", font=self.fuente)

    def configurar_texto(self, t):
        self.texto = t
        self.dibujar()


# ----------------------------------------------------------------------
class Azulejo(tk.Canvas):
    """Tarjeta tipo 'azulejo' con degradado: título pequeño + valor grande."""

    def __init__(self, master, titulo, colores=G_AZUL, alto=78, fondo=BG, **kw):
        super().__init__(master, height=alto, bg=fondo, highlightthickness=0, **kw)
        self.titulo, self.valor, self.colores = titulo, "S/ 0.00", colores
        self.sub = ""
        self.flecha = None  # "sube" / "baja" / None
        self.bind("<Configure>", lambda e: self.dibujar())

    def set(self, valor, sub="", flecha=None):
        self.valor, self.sub, self.flecha = valor, sub, flecha
        self.dibujar()

    def dibujar(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 8:
            return
        self.delete("all")
        # base con degradado (franjas) y borde brillante
        self.create_rectangle(3, 4, w - 1, h - 1, fill="#050a16", outline="")
        n = 40
        for i in range(n):
            t = i / (n - 1)
            col = mezclar(self.colores[0], self.colores[1], t)
            x0 = 1 + (w - 4) * i / n
            x1 = 1 + (w - 4) * (i + 1) / n + 1
            self.create_rectangle(x0, 1, x1, h - 3, outline="", fill=col)
        self.create_rectangle(1, 1, w - 3, h - 3, outline=mezclar(self.colores[0], "#ffffff", .35))
        # brillo superior
        self.create_rectangle(2, 2, w - 4, h * 0.38, outline="",
                              fill=mezclar(self.colores[0], "#ffffff", 0.22), stipple="gray25")
        self.create_text(14, 14, text=self.titulo, anchor="w", fill="#e0f2fe",
                         font=(FUENTE, 8, "bold"))
        fs = 17 if w > 150 else 14
        self.create_text(14, h * 0.58, text=self.valor, anchor="w", fill="white",
                         font=(FUENTE, fs, "bold"))
        if self.sub:
            col = "#ffffff"
            if self.flecha == "sube":
                col = "#bbf7d0"
            elif self.flecha == "baja":
                col = "#fecaca"
            self.create_text(14, h - 11, text=self.sub, anchor="w", fill=col,
                             font=(FUENTE, 8, "bold"))
        if self.flecha:
            x, y = w - 22, 22
            col = "#4ade80" if self.flecha == "sube" else "#f87171"
            if self.flecha == "sube":
                pts = [x, y - 9, x + 9, y + 6, x - 9, y + 6]
            else:
                pts = [x, y + 9, x + 9, y - 6, x - 9, y - 6]
            self.create_polygon(pts, fill=col, outline="white", width=1)


# ----------------------------------------------------------------------
class BarraTitulo(tk.Canvas):
    """Franja con degradado para títulos de secciones."""

    def __init__(self, master, texto, colores=G_AZUL, alto=28, **kw):
        super().__init__(master, height=alto, highlightthickness=0, bg=PANEL, **kw)
        self.texto, self.colores = texto, colores
        self.bind("<Configure>", lambda e: self.dibujar())

    def set(self, texto):
        self.texto = texto
        self.dibujar()

    def dibujar(self):
        w, h = self.winfo_width(), self.winfo_height()
        degradado(self, w, h, list(self.colores), horizontal=True)
        self.delete("txt")
        self.create_text(10, h / 2, text=self.texto, anchor="w", fill="white",
                         font=(FUENTE, 10, "bold"), tags="txt")


# ----------------------------------------------------------------------
class TablaCuadricula(tk.Frame):
    """Tabla en cuadrícula (líneas en filas y columnas) con barras
    deslizables vertical y horizontal. Las columnas se ensanchan al
    redimensionar la ventana."""

    def __init__(self, master, columnas, anchos_min, alineacion=None, alto_fila=26,
                 colores_encabezado=G_AZUL, formato=None, al_doble_click=None, **kw):
        super().__init__(master, bg=BORDE, **kw)
        self.columnas = columnas
        self.anchos_min = anchos_min
        self.alin = alineacion or ["w"] * len(columnas)
        self.alto_fila = alto_fila
        self.colores_enc = colores_encabezado
        self.formato = formato or {}
        self.al_doble_click = al_doble_click
        self.filas = []          # lista de (id, valores, color_texto_o_None)
        self.sel = None          # índice seleccionado
        self.anchos = list(anchos_min)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.cv = tk.Canvas(self, bg=FILA_A, highlightthickness=0, height=60)
        self.sy = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview,
                                style="Tec.Vertical.TScrollbar")
        self.sx = ttk.Scrollbar(self, orient="horizontal", command=self._xview,
                                style="Tec.Horizontal.TScrollbar")
        self.cv.configure(yscrollcommand=self.sy.set, xscrollcommand=self.sx.set)
        self.cv.grid(row=0, column=0, sticky="nsew", padx=(1, 0), pady=(1, 0))
        self.sy.grid(row=0, column=1, sticky="ns", pady=(1, 0))
        self.sx.grid(row=1, column=0, sticky="ew", padx=(1, 0))
        self.cv.bind("<Configure>", lambda e: self.dibujar())
        self.cv.bind("<Button-1>", self._click)
        self.cv.bind("<Double-Button-1>", self._doble)
        self.cv.bind("<Enter>", self._bind_rueda)
        self.cv.bind("<Leave>", self._unbind_rueda)
        self._enc = None
        self._fuente = tkfont.Font(family=FUENTE, size=10)

    # ---- datos ----
    def cargar(self, filas):
        """filas: lista de (id, valores, color_texto)  (color_texto opcional)"""
        self.filas = [(f[0], f[1], f[2] if len(f) > 2 else None) for f in filas]
        self.sel = None
        self.cv.yview_moveto(0)
        self.dibujar()

    def seleccionado(self):
        if self.sel is None or self.sel >= len(self.filas):
            return None
        return self.filas[self.sel][0]

    # ---- dibujo ----
    def _anchos_reales(self, ancho_visible):
        total_min = sum(self.anchos_min)
        if ancho_visible > total_min:
            extra = ancho_visible - total_min
            return [m + extra * m / total_min for m in self.anchos_min]
        return list(self.anchos_min)

    def dibujar(self):
        cv = self.cv
        cv.delete("all")
        ancho_vis = cv.winfo_width()
        alto_vis = cv.winfo_height()
        if ancho_vis < 10:
            return
        self.anchos = self._anchos_reales(ancho_vis)
        ancho_total = sum(self.anchos)
        alto_enc = self.alto_fila + 4
        alto_total = alto_enc + len(self.filas) * self.alto_fila
        cv.configure(scrollregion=(0, 0, ancho_total, max(alto_total, alto_vis)))

        # filas
        for i, (id_, vals, col) in enumerate(self.filas):
            y0 = alto_enc + i * self.alto_fila
            y1 = y0 + self.alto_fila
            fondo = SEL if i == self.sel else (FILA_A if i % 2 == 0 else FILA_B)
            cv.create_rectangle(0, y0, ancho_total, y1, fill=fondo, outline="")
            x = 0
            for j, v in enumerate(vals):
                w = self.anchos[j]
                txt = self.formato.get(j, str)(v) if v is not None else ""
                a = self.alin[j]
                txt = self._recortar(txt, w - 14)
                if a == "w":
                    cv.create_text(x + 8, (y0 + y1) / 2, text=txt, anchor="w",
                                   fill=col or TXT, font=(FUENTE, 10))
                elif a == "e":
                    cv.create_text(x + w - 8, (y0 + y1) / 2, text=txt, anchor="e",
                                   fill=col or TXT, font=(FUENTE, 10))
                else:
                    cv.create_text(x + w / 2, (y0 + y1) / 2, text=txt, anchor="center",
                                   fill=self._color_celda(j, v, col), font=(FUENTE, 10,
                                   "bold" if self._es_estado(v) else "normal"))
                x += w
        # líneas de la cuadrícula
        total_filas_alto = max(alto_total, alto_vis)
        n_lineas_h = int((total_filas_alto - alto_enc) / self.alto_fila) + 1
        for i in range(n_lineas_h + 1):
            y = alto_enc + i * self.alto_fila
            cv.create_line(0, y, ancho_total, y, fill=BORDE)
        x = 0
        for w in self.anchos:
            x += w
            cv.create_line(x, alto_enc, x, total_filas_alto, fill=BORDE)
        cv.create_line(0, alto_enc, 0, total_filas_alto, fill=BORDE)

        # encabezado (queda fijo arriba cuando se desliza hacia abajo)
        self._dibujar_encabezado(ancho_total, alto_enc)

        if not self.filas:
            cv.create_text(ancho_vis / 2, alto_enc + 40, text="Sin registros",
                           fill=TXT2, font=(FUENTE, 10, "italic"), tags="vacio")

    def _recortar(self, txt, ancho):
        f = self._fuente
        if f.measure(txt) <= ancho:
            return txt
        while txt and f.measure(txt + "...") > ancho:
            txt = txt[:-1]
        return txt + "..."

    def _es_estado(self, v):
        return v in ("CONFIRMADO", "PENDIENTE", "INGRESO", "GASTO")

    def _color_celda(self, j, v, col):
        if v == "CONFIRMADO" or v == "INGRESO":
            return "#4ade80"
        if v == "PENDIENTE":
            return "#fbbf24"
        if v == "GASTO":
            return "#f87171"
        return col or TXT

    def _dibujar_encabezado(self, ancho_total, alto_enc):
        cv = self.cv
        cv.delete("enc")
        y_top = cv.canvasy(0)
        n = 24
        for i in range(n):
            t = i / (n - 1)
            col = mezclar(self.colores_enc[0], self.colores_enc[1], t)
            y0 = y_top + alto_enc * i / n
            y1 = y_top + alto_enc * (i + 1) / n + 1
            cv.create_rectangle(0, y0, ancho_total, y1, fill=col, outline="", tags="enc")
        x = 0
        for j, nombre in enumerate(self.columnas):
            w = self.anchos[j]
            cv.create_text(x + w / 2, y_top + alto_enc / 2, text=nombre, fill="white",
                           font=(FUENTE, 9, "bold"), tags="enc")
            x += w
            cv.create_line(x, y_top, x, y_top + alto_enc, fill=mezclar(self.colores_enc[1], "#ffffff", .3),
                           tags="enc")
        cv.tag_raise("enc")

    # ---- interacción ----
    def _fila_en(self, y_canvas):
        alto_enc = self.alto_fila + 4
        if y_canvas < alto_enc:
            return None
        i = int((y_canvas - alto_enc) // self.alto_fila)
        return i if 0 <= i < len(self.filas) else None

    def _click(self, e):
        i = self._fila_en(self.cv.canvasy(e.y))
        self.sel = i
        self.dibujar()

    def _doble(self, e):
        i = self._fila_en(self.cv.canvasy(e.y))
        if i is not None and self.al_doble_click:
            self.sel = i
            self.dibujar()
            self.al_doble_click(self.filas[i][0])

    def _xview(self, *a):
        self.cv.xview(*a)

    def _bind_rueda(self, e):
        self.cv.bind_all("<MouseWheel>", self._rueda)
        self.cv.bind_all("<Shift-MouseWheel>", self._rueda_h)
        self.cv.bind_all("<Button-4>", lambda ev: self._scroll(-1))
        self.cv.bind_all("<Button-5>", lambda ev: self._scroll(1))

    def _unbind_rueda(self, e):
        for s in ("<MouseWheel>", "<Shift-MouseWheel>", "<Button-4>", "<Button-5>"):
            self.cv.unbind_all(s)

    def _rueda(self, e):
        self._scroll(-1 if e.delta > 0 else 1)

    def _rueda_h(self, e):
        self.cv.xview_scroll(-1 if e.delta > 0 else 1, "units")

    def _scroll(self, d):
        self.cv.yview_scroll(d * 2, "units")
        self._dibujar_encabezado(sum(self.anchos), self.alto_fila + 4)


def configurar_estilos(root):
    s = ttk.Style(root)
    try:
        s.theme_use("clam")
    except tk.TclError:
        pass
    for o, nombre in (("vertical", "Tec.Vertical.TScrollbar"),
                      ("horizontal", "Tec.Horizontal.TScrollbar")):
        s.configure(nombre, background="#2563eb", troughcolor=PANEL, bordercolor=PANEL,
                    arrowcolor="white", lightcolor="#38bdf8", darkcolor="#1e3a8a",
                    relief="flat", arrowsize=14)
        s.map(nombre, background=[("active", "#38bdf8")])
    s.configure("Tec.TCombobox", fieldbackground="#0b1530", background="#1d4ed8",
                foreground=TXT, arrowcolor="white", bordercolor=BORDE,
                lightcolor=BORDE, darkcolor=BORDE, selectbackground="#0b1530",
                selectforeground=TXT)
    s.map("Tec.TCombobox", fieldbackground=[("readonly", "#0b1530")],
          foreground=[("readonly", TXT)])
    root.option_add("*TCombobox*Listbox.background", "#0b1530")
    root.option_add("*TCombobox*Listbox.foreground", TXT)
    root.option_add("*TCombobox*Listbox.selectBackground", SEL)
    root.option_add("*TCombobox*Listbox.font", (FUENTE, 10))


def entrada(master, ancho=10, **kw):
    """Entry estilo tecnológico."""
    return tk.Entry(master, width=ancho, bg="#0b1530", fg=TXT, insertbackground=CIAN,
                    relief="flat", font=(FUENTE, 11), highlightthickness=1,
                    highlightbackground=BORDE, highlightcolor=CIAN, **kw)


def etiqueta(master, texto, fondo=PANEL, color=TXT2, **kw):
    return tk.Label(master, text=texto, bg=fondo, fg=color, font=(FUENTE, 9, "bold"), **kw)
