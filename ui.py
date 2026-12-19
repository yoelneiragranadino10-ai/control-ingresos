import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, datetime, timedelta

import database as db
import pdf_export as pdf
from tema import *


def soles(v):
    return "S/ {:,.2f}".format(v or 0)


def numero(txt, nombre):
    """Convierte texto a número (acepta coma decimal). Lanza ValueError con mensaje claro."""
    t = (txt or "").strip().replace(",", ".")
    if not t:
        return 0.0
    try:
        v = float(t)
    except ValueError:
        raise ValueError("El valor de '%s' no es un número válido." % nombre)
    if v < 0:
        raise ValueError("El valor de '%s' no puede ser negativo." % nombre)
    return v


def abrir_archivo(ruta):
    try:
        if sys.platform.startswith("win"):
            os.startfile(ruta)
        elif sys.platform == "darwin":
            os.system('open "%s"' % ruta)
        else:
            os.system('xdg-open "%s" >/dev/null 2>&1 &' % ruta)
    except Exception:
        pass


class App:
    def __init__(self, root):
        self.root = root
        root.title("CONTROL DE INGRESOS - ENTRADAS Y SALIDAS")
        root.configure(bg=BG)
        w = min(1280, max(980, root.winfo_screenwidth() - 80))
        h = min(760, max(600, root.winfo_screenheight() - 100))
        root.geometry("%dx%d+%d+%d" % (w, h, (root.winfo_screenwidth() - w) // 2,
                                      max((root.winfo_screenheight() - h) // 2 - 20, 0)))
        root.minsize(960, 580)
        try:
            ico = os.path.join(db.carpeta_recursos(), "icon.ico")
            if os.path.exists(ico):
                root.iconbitmap(ico)
        except Exception:
            pass
        configurar_estilos(root)

        self.hoy = date.today()
        self.lunes_actual = db.lunes_de(self.hoy)   # semana "de trabajo"
        self.lunes_vista = self.lunes_actual          # semana que se muestra
        self.rep_desde = self.rep_hasta = None

        self._crear_cabecera()
        self.cuerpo = tk.Frame(root, bg=BG)
        self.cuerpo.pack(fill="both", expand=True)
        self.cuerpo.rowconfigure(0, weight=1)
        self.cuerpo.columnconfigure(0, weight=1)
        self.pag_registro = tk.Frame(self.cuerpo, bg=BG)
        self.pag_reportes = tk.Frame(self.cuerpo, bg=BG)
        for p in (self.pag_registro, self.pag_reportes):
            p.grid(row=0, column=0, sticky="nsew")
        self._crear_registro()
        self._crear_reportes()
        self._crear_pie()
        self.mostrar("registro")
        self.refrescar()
        self._vigilar_cambio_de_dia()

    # ==================================================================
    # CABECERA (degradado) + pestañas
    # ==================================================================
    def _crear_cabecera(self):
        self.cab = tk.Canvas(self.root, height=64, bg=BG, highlightthickness=0)
        self.cab.pack(fill="x")
        self.cab.bind("<Configure>", self._dibujar_cabecera)
        self.btn_tab = {}
        self.btn_tab["registro"] = BotonDegradado(self.cab, "  REGISTRO  ", lambda: self.mostrar("registro"),
                                                  G_CIAN, alto=34, fondo="#1d4ed8", width=130)
        self.btn_tab["reportes"] = BotonDegradado(self.cab, "  REPORTES  ", lambda: self.mostrar("reportes"),
                                                  G_GRIS, alto=34, fondo="#1d4ed8", width=130)
        self.btn_resp = BotonDegradado(self.cab, "RESPALDO BD", self.respaldo, G_VIOLETA, alto=34,
                                       fondo="#1d4ed8", width=120)
        self.cab.create_window(0, 0, window=self.btn_tab["registro"], tags="w_reg", anchor="e")
        self.cab.create_window(0, 0, window=self.btn_tab["reportes"], tags="w_rep", anchor="e")
        self.cab.create_window(0, 0, window=self.btn_resp, tags="w_resp", anchor="e")

    def _dibujar_cabecera(self, e=None):
        w, h = self.cab.winfo_width(), self.cab.winfo_height()
        degradado(self.cab, w, h, list(G_HEADER))
        self.cab.delete("txt")
        self.cab.create_text(20, 22, text="CONTROL DE INGRESOS", anchor="w", fill="white",
                             font=(FUENTE, 17, "bold"), tags="txt")
        self.cab.create_text(21, 46, text="Entradas y salidas  •  Yoel Neira", anchor="w",
                             fill="#bae6fd", font=(FUENTE, 9), tags="txt")
        self.cab.coords("w_resp", w - 14, h / 2)
        self.cab.coords("w_rep", w - 14 - 128, h / 2)
        self.cab.coords("w_reg", w - 14 - 128 - 138, h / 2)

    def mostrar(self, cual):
        (self.pag_registro if cual == "registro" else self.pag_reportes).tkraise()
        self.btn_tab["registro"].colores = G_CIAN if cual == "registro" else G_GRIS
        self.btn_tab["reportes"].colores = G_CIAN if cual == "reportes" else G_GRIS
        for b in self.btn_tab.values():
            b.dibujar()
        if cual == "reportes":
            self.generar_reporte()

    def _crear_pie(self):
        self.pie = tk.Label(self.root, bg="#07101f", fg=TXT2, anchor="w", font=(FUENTE, 8),
                            text="  Base de datos: %s" % db.DB_PATH)
        self.pie.pack(fill="x", side="bottom")

    # ==================================================================
    # PÁGINA REGISTRO
    # ==================================================================
    def _crear_registro(self):
        p = self.pag_registro
        p.columnconfigure(1, weight=1)
        p.rowconfigure(0, weight=1)

        # ---------- columna izquierda: formularios y botones ----------
        izq = tk.Frame(p, bg=BG, width=330)
        izq.grid(row=0, column=0, sticky="ns", padx=(10, 6), pady=10)
        izq.grid_propagate(False)
        izq.pack_propagate(False)

        # Ingresos
        caja = tk.Frame(izq, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        caja.pack(fill="x")
        BarraTitulo(caja, "REGISTRAR INGRESO", G_VERDE).pack(fill="x")
        f = tk.Frame(caja, bg=PANEL)
        f.pack(fill="x", padx=10, pady=8)
        f.columnconfigure((1, 2), weight=1)
        etiqueta(f, "Fecha").grid(row=0, column=0, sticky="w")
        etiqueta(f, "Efectivo").grid(row=0, column=1, sticky="w", padx=(8, 0))
        etiqueta(f, "Yape").grid(row=0, column=2, sticky="w", padx=(8, 0))
        self.fecha_i = entrada(f, 11)
        self.fecha_i.grid(row=1, column=0, sticky="ew", ipady=3)
        self.efectivo = entrada(f, 8)
        self.efectivo.grid(row=1, column=1, sticky="ew", padx=(8, 0), ipady=3)
        self.yape = entrada(f, 8)
        self.yape.grid(row=1, column=2, sticky="ew", padx=(8, 0), ipady=3)
        etiqueta(f, "Descripción").grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.desc = entrada(f, 30)
        self.desc.grid(row=3, column=0, columnspan=3, sticky="ew", ipady=3)
        fb = tk.Frame(caja, bg=PANEL)
        fb.pack(fill="x", padx=10, pady=(0, 10))
        fb.columnconfigure((0, 1), weight=1)
        BotonDegradado(fb, "GUARDAR INGRESO", self.guardar_ingreso, G_VERDE, 34).grid(
            row=0, column=0, columnspan=2, sticky="ew")
        BotonDegradado(fb, "CONFIRMAR INGRESOS", self.confirmar, G_AZUL, 34, fuente=(FUENTE, 9, "bold")).grid(
            row=1, column=0, sticky="ew", pady=(6, 0), padx=(0, 3))
        BotonDegradado(fb, "ELIMINAR", lambda: self.eliminar("ing"), G_GRIS, 34).grid(
            row=1, column=1, sticky="ew", pady=(6, 0), padx=(3, 0))

        # Gastos
        caja = tk.Frame(izq, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        caja.pack(fill="x", pady=(8, 0))
        BarraTitulo(caja, "REGISTRAR GASTO", G_ROJO).pack(fill="x")
        f = tk.Frame(caja, bg=PANEL)
        f.pack(fill="x", padx=10, pady=8)
        f.columnconfigure(1, weight=1)
        etiqueta(f, "Fecha").grid(row=0, column=0, sticky="w")
        etiqueta(f, "Efectivo").grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.fecha_g = entrada(f, 11)
        self.fecha_g.grid(row=1, column=0, sticky="ew", ipady=3)
        self.efectivo_g = entrada(f, 8)
        self.efectivo_g.grid(row=1, column=1, sticky="ew", padx=(8, 0), ipady=3)
        etiqueta(f, "Descripción").grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.desc_g = entrada(f, 30)
        self.desc_g.grid(row=3, column=0, columnspan=2, sticky="ew", ipady=3)
        fb = tk.Frame(caja, bg=PANEL)
        fb.pack(fill="x", padx=10, pady=(0, 10))
        fb.columnconfigure((0, 1), weight=1)
        BotonDegradado(fb, "GUARDAR GASTO", self.guardar_gasto, G_ROJO, 34).grid(
            row=0, column=0, sticky="ew", padx=(0, 3))
        BotonDegradado(fb, "ELIMINAR", lambda: self.eliminar("gas"), G_GRIS, 34).grid(
            row=0, column=1, sticky="ew", padx=(3, 0))

        # PDF
        BotonDegradado(izq, "EXPORTAR PDF", self.exportar_pdf, G_NARANJA, 40,
                       fuente=(FUENTE, 11, "bold"), fondo=BG).pack(fill="x", pady=(10, 0))

        for e in (self.fecha_i, self.fecha_g):
            e.insert(0, db.a_texto(self.hoy))
        self.efectivo.bind("<Return>", lambda e: self.yape.focus())
        self.yape.bind("<Return>", lambda e: self.desc.focus())
        self.desc.bind("<Return>", lambda e: self.guardar_ingreso())
        self.efectivo_g.bind("<Return>", lambda e: self.desc_g.focus())
        self.desc_g.bind("<Return>", lambda e: self.guardar_gasto())

        # ---------- columna derecha: azulejos + tablas ----------
        der = tk.Frame(p, bg=BG)
        der.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=10)
        der.columnconfigure(0, weight=1)
        der.rowconfigure(3, weight=3)
        der.rowconfigure(5, weight=2)

        sem = tk.Frame(der, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        sem.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        sem.columnconfigure(1, weight=1)
        tk.Label(sem, text="SEMANA", bg=PANEL, fg=CIAN, font=(FUENTE, 9, "bold")).grid(
            row=0, column=0, padx=(12, 8), pady=8)
        txtf = tk.Frame(sem, bg=PANEL)
        txtf.grid(row=0, column=1, sticky="w", pady=4)
        self.lbl_semana = tk.Label(txtf, bg=PANEL, fg=TXT, font=(FUENTE, 12, "bold"))
        self.lbl_semana.pack(anchor="w")
        self.lbl_estado_semana = tk.Label(txtf, bg=PANEL, fg=TXT2, font=(FUENTE, 8))
        self.lbl_estado_semana.pack(anchor="w")
        BotonDegradado(sem, "ABRIR SEMANA", self.abrir_semana, G_AZUL, 30, width=130).grid(
            row=0, column=3, padx=(0, 6), pady=6)
        BotonDegradado(sem, "SEMANA ACTUAL", self.ir_semana_actual, G_CIAN, 30, width=140).grid(
            row=0, column=4, padx=(0, 8), pady=6)

        az = tk.Frame(der, bg=BG)
        az.grid(row=1, column=0, sticky="ew")
        self.az = {}
        defs = [("ingreso", "INGRESO TOTAL", G_AZUL), ("efectivo", "TOTAL EFECTIVO", G_CIAN),
                ("yape", "TOTAL YAPE", G_VIOLETA), ("gastos", "TOTAL GASTOS", G_ROJO),
                ("neto", "NETO (ING. - GASTOS)", G_VERDE)]
        for i, (k, t, c) in enumerate(defs):
            az.columnconfigure(i, weight=1, uniform="az")
            a = Azulejo(az, t, c, alto=70)
            a.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 4, 0))
            self.az[k] = a

        self.tit_ing = BarraTitulo(der, "INGRESOS", G_AZUL)
        self.tit_ing.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        self.tab_ing = TablaCuadricula(
            der, ["FECHA", "DESCRIPCIÓN", "EFECTIVO", "YAPE", "TOTAL", "ESTADO"],
            [95, 260, 95, 95, 100, 120], ["c", "w", "e", "e", "e", "c"],
            formato={2: soles, 3: soles, 4: soles})
        self.tab_ing.grid(row=3, column=0, sticky="nsew")
        self.tit_gas = BarraTitulo(der, "GASTOS", G_ROJO)
        self.tit_gas.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        self.tab_gas = TablaCuadricula(
            der, ["FECHA", "DESCRIPCIÓN", "EFECTIVO"], [95, 380, 120], ["c", "w", "e"],
            formato={2: soles}, colores_encabezado=G_ROJO)
        self.tab_gas.grid(row=5, column=0, sticky="nsew")

    # ------------------------------------------------------------------
    def _leer_fecha(self, entry):
        try:
            return db.texto_a_date(entry.get())
        except ValueError:
            raise ValueError("La fecha debe tener el formato día-mes-año, por ejemplo %s."
                             % db.a_texto(self.hoy))

    def guardar_ingreso(self):
        try:
            fecha = self._leer_fecha(self.fecha_i)
            ef = numero(self.efectivo.get(), "Efectivo")
            ya = numero(self.yape.get(), "Yape")
            if ef + ya <= 0:
                raise ValueError("Escribe un monto en Efectivo o en Yape.")
            if not self.desc.get().strip():
                raise ValueError("Escribe la descripción del ingreso.")
        except ValueError as e:
            messagebox.showwarning("Revisa los datos", str(e))
            return
        db.insertar_ingreso(fecha, self.desc.get(), ef, ya)
        for e in (self.desc, self.efectivo, self.yape):
            e.delete(0, "end")
        self.lunes_vista = db.lunes_de(fecha)   # muestra la semana donde quedó guardado
        self.refrescar()
        self.desc.focus()

    def guardar_gasto(self):
        try:
            fecha = self._leer_fecha(self.fecha_g)
            ef = numero(self.efectivo_g.get(), "Efectivo")
            if ef <= 0:
                raise ValueError("Escribe el monto del gasto.")
            if not self.desc_g.get().strip():
                raise ValueError("Escribe la descripción del gasto.")
        except ValueError as e:
            messagebox.showwarning("Revisa los datos", str(e))
            return
        db.insertar_gasto(fecha, self.desc_g.get(), ef)
        for e in (self.desc_g, self.efectivo_g):
            e.delete(0, "end")
        self.lunes_vista = db.lunes_de(fecha)
        self.refrescar()

    def confirmar(self):
        d, h = db.rango_semana(self.lunes_vista)
        if not any(f[6] == "PENDIENTE" for f in db.obtener_ingresos(d, h)):
            messagebox.showinfo("Confirmar", "No hay ingresos pendientes en esta semana.")
            return
        n = db.confirmar_ingresos(d, h)
        self.refrescar()
        messagebox.showinfo("Confirmar", "Se confirmaron %d ingreso(s)." % n)

    def eliminar(self, cual):
        tabla = self.tab_ing if cual == "ing" else self.tab_gas
        id_ = tabla.seleccionado()
        if id_ is None:
            messagebox.showinfo("Eliminar", "Primero haz clic en la fila que quieres eliminar.")
            return
        if messagebox.askyesno("Eliminar", "¿Eliminar el registro seleccionado?"):
            (db.eliminar_ingreso if cual == "ing" else db.eliminar_gasto)(id_)
            self.refrescar()

    # ------------------------------------------------------------------
    def abrir_semana(self):
        semanas = db.semanas_con_datos()
        if self.lunes_actual not in [s[0] for s in semanas]:
            semanas.insert(0, (self.lunes_actual, 0, 0, 0))
        top = tk.Toplevel(self.root, bg=BG)
        top.title("Abrir semana")
        top.geometry("620x420")
        top.transient(self.root)
        top.grab_set()
        BarraTitulo(top, "SELECCIONA UNA SEMANA (doble clic para abrir)", G_AZUL, 30).pack(fill="x")
        filas = []
        for lun, i, g, n in semanas:
            dom = lun + timedelta(days=6)
            etq = "%s  al  %s" % (db.a_texto(lun), db.a_texto(dom))
            if lun == self.lunes_actual:
                etq += "  (actual)"
            filas.append((lun, (etq, i, g, n)))

        def elegir(lun):
            self.lunes_vista = lun
            top.destroy()
            self.refrescar()

        t = TablaCuadricula(top, ["SEMANA", "INGRESOS", "GASTOS", "NETO"], [250, 110, 110, 110],
                            ["w", "e", "e", "e"], formato={1: soles, 2: soles, 3: soles},
                            al_doble_click=elegir)
        t.pack(fill="both", expand=True, padx=8, pady=8)
        t.cargar(filas)
        fb = tk.Frame(top, bg=BG)
        fb.pack(fill="x", padx=8, pady=(0, 8))
        fb.columnconfigure((0, 1), weight=1)
        BotonDegradado(fb, "ABRIR", lambda: t.seleccionado() and elegir(t.seleccionado()),
                       G_VERDE, 34, fondo=BG).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        BotonDegradado(fb, "CERRAR", top.destroy, G_GRIS, 34, fondo=BG).grid(
            row=0, column=1, sticky="ew", padx=(4, 0))

    def ir_semana_actual(self):
        self.lunes_vista = self.lunes_actual
        self.refrescar()

    # ------------------------------------------------------------------
    def refrescar(self):
        d, h = db.rango_semana(self.lunes_vista)
        actual = self.lunes_vista == self.lunes_actual
        self.lbl_semana.config(text="%s  →  %s" % (db.a_texto(d), db.a_texto(h)))
        self.lbl_estado_semana.config(
            text="Semana actual - se limpia sola cada lunes" if actual else "Semana anterior (consulta)",
            fg=CIAN if actual else NARANJA)
        t = db.totales(d, h)
        ant = db.totales(d - timedelta(days=7), h - timedelta(days=7))
        txt, fl = pdf.variacion(t["ingreso"], ant["ingreso"])
        self.az["ingreso"].set(soles(t["ingreso"]), txt.replace("vs periodo anterior", "vs sem. ant."), fl)
        self.az["efectivo"].set(soles(t["efectivo"]))
        self.az["yape"].set(soles(t["yape"]))
        self.az["gastos"].set(soles(t["gastos"]))
        self.az["neto"].set(soles(t["neto"]), "Pendiente: %s" % soles(t["pendiente"]) if t["pendiente"] else "")
        ing = db.obtener_ingresos(d, h)
        gas = db.obtener_gastos(d, h)
        self.tab_ing.cargar([(f[0], f[1:]) for f in ing])
        self.tab_gas.cargar([(g[0], g[1:]) for g in gas])
        self.tit_ing.set("INGRESOS  (%d registros)" % len(ing))
        self.tit_gas.set("GASTOS  (%d registros)" % len(gas))

    # ------------------------------------------------------------------
    def _vigilar_cambio_de_dia(self):
        """Cada minuto revisa si cambió el día. Si empezó una semana nueva
        (lunes), la tabla de trabajo se limpia sola y pasa a la semana nueva."""
        hoy = date.today()
        if hoy != self.hoy:
            self.hoy = hoy
            nuevo_lunes = db.lunes_de(hoy)
            if nuevo_lunes != self.lunes_actual:
                self.lunes_actual = nuevo_lunes
                self.lunes_vista = nuevo_lunes
                self.refrescar()
                self.pie.config(text="  Nueva semana iniciada automáticamente (%s). El historial sigue en Reportes."
                                % db.a_texto(nuevo_lunes))
            for e in (self.fecha_i, self.fecha_g):
                e.delete(0, "end")
                e.insert(0, db.a_texto(hoy))
            if self.rep_desde is not None:
                self.generar_reporte()
        self.root.after(60000, self._vigilar_cambio_de_dia)

    # ------------------------------------------------------------------
    def exportar_pdf(self):
        ruta = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
            initialfile="Ingresos_semana_%s.pdf" % db.a_texto(self.lunes_vista))
        if not ruta:
            return
        try:
            pdf.pdf_semana(ruta, self.lunes_vista)
        except Exception as e:
            messagebox.showerror("PDF", "No se pudo crear el PDF:\n%s" % e)
            return
        if messagebox.askyesno("PDF", "PDF generado correctamente.\n¿Quieres abrirlo ahora?"):
            abrir_archivo(ruta)

    def respaldo(self):
        ruta = filedialog.asksaveasfilename(
            defaultextension=".db", filetypes=[("Base de datos", "*.db")],
            initialfile="respaldo_ingresos_%s.db" % datetime.now().strftime("%Y%m%d_%H%M"))
        if ruta:
            try:
                db.respaldar(ruta)
                messagebox.showinfo("Respaldo", "Copia de seguridad guardada en:\n%s" % ruta)
            except Exception as e:
                messagebox.showerror("Respaldo", str(e))

    # ==================================================================
    # PÁGINA REPORTES
    # ==================================================================
    PERIODOS = ["Esta semana", "Semana anterior", "Este mes", "Mes anterior",
                "Últimos 30 días", "Todo el historial", "Personalizado"]

    def _crear_reportes(self):
        p = self.pag_reportes
        p.columnconfigure(0, weight=1)
        p.rowconfigure(2, weight=1)
        p.rowconfigure(3, weight=2)

        # --- filtros ---
        caja = tk.Frame(p, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        caja.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        f = tk.Frame(caja, bg=PANEL)
        f.pack(fill="x", padx=10, pady=8)
        etiqueta(f, "Periodo").pack(side="left")
        self.cmb = ttk.Combobox(f, values=self.PERIODOS, state="readonly", width=18,
                                style="Tec.TCombobox", font=(FUENTE, 10))
        self.cmb.current(0)
        self.cmb.pack(side="left", padx=(6, 14), ipady=2)
        self.cmb.bind("<<ComboboxSelected>>", lambda e: self._preset())
        etiqueta(f, "Desde").pack(side="left")
        self.r_desde = entrada(f, 11)
        self.r_desde.pack(side="left", padx=(6, 10), ipady=3)
        etiqueta(f, "Hasta").pack(side="left")
        self.r_hasta = entrada(f, 11)
        self.r_hasta.pack(side="left", padx=(6, 14), ipady=3)
        BotonDegradado(f, "GENERAR", self._generar_manual, G_VERDE, 32, width=110).pack(side="left")
        BotonDegradado(f, "EXPORTAR PDF", self.exportar_reporte_pdf, G_NARANJA, 32, width=140).pack(side="right")

        # --- azulejos ---
        az = tk.Frame(p, bg=BG)
        az.grid(row=1, column=0, sticky="ew", padx=10, pady=(10, 0))
        self.raz = {}
        defs = [("ingreso", "INGRESOS DEL PERIODO", G_AZUL), ("efectivo", "EFECTIVO", G_CIAN),
                ("yape", "YAPE", G_VIOLETA), ("gastos", "GASTOS", G_ROJO), ("neto", "NETO", G_VERDE)]
        for i, (k, t, c) in enumerate(defs):
            az.columnconfigure(i, weight=1, uniform="raz")
            a = Azulejo(az, t, c, alto=70)
            a.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 4, 0))
            self.raz[k] = a

        # --- gráfico + resumen por día ---
        medio = tk.Frame(p, bg=BG)
        medio.grid(row=2, column=0, sticky="nsew", padx=10, pady=(10, 0))
        medio.rowconfigure(0, weight=1)
        medio.columnconfigure(0, weight=3, uniform="m")
        medio.columnconfigure(1, weight=2, uniform="m")
        izq = tk.Frame(medio, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self.tit_graf = BarraTitulo(izq, "VENTAS POR SEMANA  (▲ subió  /  ▼ bajó vs. semana anterior)", G_AZUL)
        self.tit_graf.pack(fill="x")
        self.graf = tk.Canvas(izq, bg=PANEL, height=150, highlightthickness=0)
        self.graf.pack(fill="both", expand=True)
        self.graf.bind("<Configure>", lambda e: self._dibujar_grafico())
        der = tk.Frame(medio, bg=PANEL, highlightthickness=1, highlightbackground=BORDE)
        der.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        BarraTitulo(der, "RESUMEN POR DÍA", G_CIAN).pack(fill="x")
        self.tab_dia = TablaCuadricula(
            der, ["DÍA", "INGRESO", "GASTOS", "NETO"], [110, 85, 80, 85], ["w", "e", "e", "e"],
            alto_fila=22, formato={1: soles, 2: soles, 3: soles}, colores_encabezado=G_CIAN)
        self.tab_dia.pack(fill="both", expand=True)
        self.tab_dia.config(height=170)

        # --- detalle ---
        fondo = tk.Frame(p, bg=BG)
        fondo.grid(row=3, column=0, sticky="nsew", padx=10, pady=10)
        fondo.columnconfigure(0, weight=1)
        fondo.rowconfigure(1, weight=1)
        self.tit_det = BarraTitulo(fondo, "DETALLE DE MOVIMIENTOS", G_VIOLETA)
        self.tit_det.grid(row=0, column=0, sticky="ew")
        self.tab_det = TablaCuadricula(
            fondo, ["FECHA", "TIPO", "DESCRIPCIÓN", "EFECTIVO", "YAPE", "TOTAL", "ESTADO"],
            [90, 80, 260, 95, 90, 100, 110], ["c", "c", "w", "e", "e", "e", "c"],
            formato={3: soles, 4: soles, 5: soles}, colores_encabezado=G_VIOLETA)
        self.tab_det.grid(row=1, column=0, sticky="nsew")

        self.r_desde.insert(0, "")
        self._preset()

    def _preset(self):
        hoy = date.today()
        lun = db.lunes_de(hoy)
        i = self.cmb.current()
        if i == 0:
            d, h = lun, lun + timedelta(days=6)
        elif i == 1:
            d, h = lun - timedelta(days=7), lun - timedelta(days=1)
        elif i == 2:
            d = hoy.replace(day=1)
            h = (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        elif i == 3:
            h = hoy.replace(day=1) - timedelta(days=1)
            d = h.replace(day=1)
        elif i == 4:
            d, h = hoy - timedelta(days=29), hoy
        elif i == 5:
            semanas = db.semanas_con_datos()
            d = min([s[0] for s in semanas] + [lun])
            h = lun + timedelta(days=6)
        else:
            return
        self.r_desde.delete(0, "end")
        self.r_desde.insert(0, db.a_texto(d))
        self.r_hasta.delete(0, "end")
        self.r_hasta.insert(0, db.a_texto(h))
        self.generar_reporte()

    def _generar_manual(self):
        self.cmb.set("Personalizado")
        self.generar_reporte()

    def generar_reporte(self):
        try:
            d = db.texto_a_date(self.r_desde.get())
            h = db.texto_a_date(self.r_hasta.get())
        except ValueError:
            messagebox.showwarning("Fechas", "Escribe las fechas como día-mes-año, por ejemplo %s."
                                   % db.a_texto(date.today()))
            return
        if h < d:
            messagebox.showwarning("Fechas", "La fecha 'Hasta' no puede ser menor que 'Desde'.")
            return
        self.rep_desde, self.rep_hasta = d, h
        dias = (h - d).days + 1
        ah = d - timedelta(days=1)
        ad = ah - timedelta(days=dias - 1)
        t = db.totales(d, h)
        ta = db.totales(ad, ah)
        txt, fl = pdf.variacion(t["ingreso"], ta["ingreso"])
        self.raz["ingreso"].set(soles(t["ingreso"]), txt.replace("periodo anterior", "periodo ant."), fl)
        self.raz["efectivo"].set(soles(t["efectivo"]))
        self.raz["yape"].set(soles(t["yape"]))
        self.raz["gastos"].set(soles(t["gastos"]))
        self.raz["neto"].set(soles(t["neto"]), "Pendiente: %s" % soles(t["pendiente"]) if t["pendiente"] else "")
        nombres = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
        dias_l = db.resumen_por_dia(d, h)
        if len(dias_l) > 400:
            dias_l = dias_l[-400:]
        self.tab_dia.cargar([(i, ("%s %s" % (nombres[x[0].weekday()], x[0].strftime("%d-%m")), x[1], x[4], x[5]),
                              None) for i, x in enumerate(dias_l)] +
                            [(-1, ("TOTAL", t["ingreso"], t["gastos"], t["neto"]), CIAN)])
        det = db.detalle_movimientos(d, h)
        self.tab_det.cargar([(i, f) for i, f in enumerate(det)])
        self.tit_det.set("DETALLE DE MOVIMIENTOS  (%d registros)" % len(det))
        self.semanas_graf = db.ventas_por_semana(h, 8)
        self._dibujar_grafico()

    def _dibujar_grafico(self):
        cv = self.graf
        cv.delete("all")
        semanas = getattr(self, "semanas_graf", None)
        w, h = cv.winfo_width(), cv.winfo_height()
        if not semanas or w < 60:
            return
        izq, der, base, tope = 50, 14, h - 22, 52
        maxv = max([s[1] for s in semanas] + [1])
        n = len(semanas)
        paso = (w - izq - der) / n
        bw = min(paso * .56, 70)
        for k in range(5):
            y = base - (base - tope) * k / 4
            cv.create_line(izq, y, w - der, y, fill="#1b2f5e")
            cv.create_text(izq - 6, y, text="%d" % (maxv * k / 4), anchor="e", fill=TXT2,
                           font=(FUENTE, 8))
        prev = None
        for i, (lun, ing, gas) in enumerate(semanas):
            cx = izq + i * paso + paso / 2
            alto = (base - tope) * ing / maxv
            x0, x1 = cx - bw / 2, cx + bw / 2
            actual = lun == db.lunes_de(self.rep_hasta)
            c1, c2 = (("#22d3ee", "#1d4ed8") if actual else ("#60a5fa", "#1e3a8a"))
            steps = max(int(alto), 1)
            for s in range(steps):
                t = s / max(steps - 1, 1)
                y = base - s
                cv.create_line(x0, y, x1, y, fill=mezclar(c2, c1, t))
            if ing > 0:
                cv.create_rectangle(x0, base - alto, x1, base, outline="#7dd3fc")
            cv.create_text(cx, base - alto - 9, text="S/ %.0f" % ing, fill="white",
                           font=(FUENTE, 9, "bold"))
            cv.create_text(cx, base + 12, text=lun.strftime("%d/%m"), fill=TXT2, font=(FUENTE, 8))
            if prev is not None and not (prev == 0 and ing == 0):
                var = ((ing - prev) / prev * 100) if prev > 0 else 100.0
                ay = 16
                if ing > prev:
                    col, pts, txt = "#4ade80", [cx, ay - 9, cx + 9, ay + 5, cx - 9, ay + 5], "+%.0f%%" % var
                elif ing < prev:
                    col, pts, txt = "#f87171", [cx, ay + 5, cx + 9, ay - 9, cx - 9, ay - 9], "%.0f%%" % var
                else:
                    col, pts, txt = "#94a3b8", None, "0%"
                if pts:
                    cv.create_polygon(pts, fill=col, outline="white")
                else:
                    cv.create_rectangle(cx - 8, ay - 2, cx + 8, ay + 2, fill=col, outline="")
                if cx + 60 > w:
                    cv.create_text(cx - 13, ay - 2, text=txt, anchor="e", fill=col, font=(FUENTE, 8, "bold"))
                else:
                    cv.create_text(cx + 13, ay - 2, text=txt, anchor="w", fill=col, font=(FUENTE, 8, "bold"))
            prev = ing
        cv.create_line(izq, base, w - der, base, fill="#38bdf8")

    def exportar_reporte_pdf(self):
        if self.rep_desde is None:
            self.generar_reporte()
            if self.rep_desde is None:
                return
        ruta = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
            initialfile="Reporte_%s_a_%s.pdf" % (db.a_texto(self.rep_desde), db.a_texto(self.rep_hasta)))
        if not ruta:
            return
        try:
            pdf.pdf_reporte(ruta, self.rep_desde, self.rep_hasta)
        except Exception as e:
            messagebox.showerror("PDF", "No se pudo crear el PDF:\n%s" % e)
            return
        if messagebox.askyesno("PDF", "PDF generado correctamente.\n¿Quieres abrirlo ahora?"):
            abrir_archivo(ruta)
