"""Base de datos SQLite única para Control de Ingresos.

Toda la información (ingresos, gastos de todas las semanas) vive en UN solo
archivo: ingresos.db.  La "semana" no se guarda aparte: se calcula a partir de
la fecha (semana = de lunes a domingo).  Así cada lunes la tabla de trabajo
queda vacía sola y el historial completo queda disponible en Reportes.
"""
import os
import sys
import shutil
import sqlite3
from datetime import datetime, date, timedelta

NOMBRE_APP = "ControlIngresos"


# ----------------------------------------------------------------------
# Ubicación de la base de datos
# ----------------------------------------------------------------------
def carpeta_programa():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def carpeta_recursos():
    """Carpeta donde están los archivos incluidos (icono, datos antiguos)."""
    return getattr(sys, "_MEIPASS", carpeta_programa())


def _probar(carpeta):
    """True si la carpeta existe (o se puede crear) y se puede escribir en ella."""
    try:
        os.makedirs(carpeta, exist_ok=True)
        prueba = os.path.join(carpeta, ".escritura")
        with open(prueba, "w") as f:
            f.write("ok")
        os.remove(prueba)
        return True
    except Exception:
        return False


def carpeta_datos():
    candidatas = []
    env = os.environ.get("CONTROL_INGRESOS_DATOS")
    if env:
        candidatas.append(env)
    if not getattr(sys, "frozen", False):
        # Modo desarrollo (VS Code): carpeta "datos" junto al código
        candidatas.append(os.path.join(carpeta_programa(), "datos"))
    # Programa instalado (o si la carpeta anterior no se puede usar): AppData
    for var in ("APPDATA", "LOCALAPPDATA"):
        if os.environ.get(var):
            candidatas.append(os.path.join(os.environ[var], NOMBRE_APP))
    candidatas.append(os.path.join(os.path.expanduser("~"), NOMBRE_APP))
    for c in candidatas:
        if _probar(c):
            return c
    raise RuntimeError("No se pudo crear una carpeta para guardar la base de datos.")


DB_PATH = os.path.join(carpeta_datos(), "ingresos.db")


def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ----------------------------------------------------------------------
# Fechas / semanas
# ----------------------------------------------------------------------
def lunes_de(d):
    """Devuelve el lunes de la semana de la fecha d (objeto date)."""
    return d - timedelta(days=d.weekday())


def a_iso(d):
    return d.strftime("%Y-%m-%d")


def de_iso(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def a_texto(d):
    """date -> dd-mm-aaaa"""
    return d.strftime("%d-%m-%Y")


def iso_a_texto(s):
    try:
        return a_texto(de_iso(s))
    except Exception:
        return s


def texto_a_date(s):
    """dd-mm-aaaa (o dd/mm/aaaa) -> date. Lanza ValueError si es inválida."""
    s = s.strip().replace("/", "-").replace(".", "-")
    return datetime.strptime(s, "%d-%m-%Y").date()


def rango_semana(lunes):
    return lunes, lunes + timedelta(days=6)


# ----------------------------------------------------------------------
# Creación de tablas
# ----------------------------------------------------------------------
def crear_tablas():
    conn = conectar()
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS ingresos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,              -- AAAA-MM-DD
        descripcion TEXT,
        efectivo REAL DEFAULT 0,
        yape REAL DEFAULT 0,
        total REAL DEFAULT 0,
        estado TEXT DEFAULT 'PENDIENTE'   -- PENDIENTE / CONFIRMADO
    )""")
    c.execute("""
    CREATE TABLE IF NOT EXISTS gastos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,
        descripcion TEXT,
        efectivo REAL DEFAULT 0
    )""")
    c.execute("CREATE TABLE IF NOT EXISTS meta (clave TEXT PRIMARY KEY, valor TEXT)")
    c.execute("CREATE INDEX IF NOT EXISTS ix_ing_fecha ON ingresos(fecha)")
    c.execute("CREATE INDEX IF NOT EXISTS ix_gas_fecha ON gastos(fecha)")
    conn.commit()
    conn.close()


# ----------------------------------------------------------------------
# Ingresos
# ----------------------------------------------------------------------
def insertar_ingreso(fecha, descripcion, efectivo, yape):
    conn = conectar()
    conn.execute(
        "INSERT INTO ingresos (fecha, descripcion, efectivo, yape, total, estado) "
        "VALUES (?,?,?,?,?, 'PENDIENTE')",
        (a_iso(fecha), descripcion.strip(), efectivo, yape, efectivo + yape))
    conn.commit()
    conn.close()


def confirmar_ingresos(desde, hasta):
    """Confirma los pendientes del rango. Devuelve cuántos se confirmaron."""
    conn = conectar()
    cur = conn.execute(
        "UPDATE ingresos SET estado='CONFIRMADO' "
        "WHERE estado='PENDIENTE' AND fecha BETWEEN ? AND ?",
        (a_iso(desde), a_iso(hasta)))
    n = cur.rowcount
    conn.commit()
    conn.close()
    return n


def eliminar_ingreso(id_):
    conn = conectar()
    conn.execute("DELETE FROM ingresos WHERE id=?", (id_,))
    conn.commit()
    conn.close()


def obtener_ingresos(desde, hasta):
    """Filas: (id, fecha_texto, descripcion, efectivo, yape, total, estado)"""
    conn = conectar()
    filas = conn.execute(
        "SELECT id, fecha, descripcion, efectivo, yape, total, estado "
        "FROM ingresos WHERE fecha BETWEEN ? AND ? ORDER BY fecha DESC, id DESC",
        (a_iso(desde), a_iso(hasta))).fetchall()
    conn.close()
    return [(i, iso_a_texto(f), d, e, y, t, s) for i, f, d, e, y, t, s in filas]


# ----------------------------------------------------------------------
# Gastos
# ----------------------------------------------------------------------
def insertar_gasto(fecha, descripcion, efectivo):
    conn = conectar()
    conn.execute("INSERT INTO gastos (fecha, descripcion, efectivo) VALUES (?,?,?)",
                 (a_iso(fecha), descripcion.strip(), efectivo))
    conn.commit()
    conn.close()


def eliminar_gasto(id_):
    conn = conectar()
    conn.execute("DELETE FROM gastos WHERE id=?", (id_,))
    conn.commit()
    conn.close()


def obtener_gastos(desde, hasta):
    """Filas: (id, fecha_texto, descripcion, efectivo)"""
    conn = conectar()
    filas = conn.execute(
        "SELECT id, fecha, descripcion, efectivo FROM gastos "
        "WHERE fecha BETWEEN ? AND ? ORDER BY fecha DESC, id DESC",
        (a_iso(desde), a_iso(hasta))).fetchall()
    conn.close()
    return [(i, iso_a_texto(f), d, e) for i, f, d, e in filas]


# ----------------------------------------------------------------------
# Totales y reportes
# ----------------------------------------------------------------------
def totales(desde, hasta):
    """dict con efectivo, yape, ingreso (bruto confirmado), gastos, neto, pendiente."""
    conn = conectar()
    d, h = a_iso(desde), a_iso(hasta)
    ef, ya, tot = conn.execute(
        "SELECT COALESCE(SUM(efectivo),0), COALESCE(SUM(yape),0), COALESCE(SUM(total),0) "
        "FROM ingresos WHERE estado='CONFIRMADO' AND fecha BETWEEN ? AND ?", (d, h)).fetchone()
    pend = conn.execute(
        "SELECT COALESCE(SUM(total),0) FROM ingresos "
        "WHERE estado='PENDIENTE' AND fecha BETWEEN ? AND ?", (d, h)).fetchone()[0]
    gas = conn.execute(
        "SELECT COALESCE(SUM(efectivo),0) FROM gastos WHERE fecha BETWEEN ? AND ?",
        (d, h)).fetchone()[0]
    conn.close()
    return {"efectivo": ef, "yape": ya, "ingreso": tot, "gastos": gas,
            "neto": tot - gas, "pendiente": pend}


def resumen_por_dia(desde, hasta):
    """Lista de (date, ingreso_confirmado, efectivo, yape, gastos, neto) por cada día."""
    conn = conectar()
    d, h = a_iso(desde), a_iso(hasta)
    ing = {f: (e, y) for f, e, y in conn.execute(
        "SELECT fecha, SUM(efectivo), SUM(yape) FROM ingresos "
        "WHERE estado='CONFIRMADO' AND fecha BETWEEN ? AND ? GROUP BY fecha", (d, h))}
    gas = {f: g for f, g in conn.execute(
        "SELECT fecha, SUM(efectivo) FROM gastos WHERE fecha BETWEEN ? AND ? GROUP BY fecha",
        (d, h))}
    conn.close()
    filas, dia = [], desde
    while dia <= hasta:
        k = a_iso(dia)
        e, y = ing.get(k, (0, 0))
        g = gas.get(k, 0)
        filas.append((dia, e + y, e, y, g, e + y - g))
        dia += timedelta(days=1)
    return filas


def detalle_movimientos(desde, hasta):
    """Ingresos + gastos mezclados, ordenados por fecha.
    Filas: (fecha_texto, tipo, detalle, efectivo, yape, total, estado)"""
    conn = conectar()
    d, h = a_iso(desde), a_iso(hasta)
    filas = []
    for f, desc, e, y, t, s in conn.execute(
            "SELECT fecha, descripcion, efectivo, yape, total, estado FROM ingresos "
            "WHERE fecha BETWEEN ? AND ?", (d, h)):
        filas.append((f, 0, "INGRESO", desc, e, y, t, s))
    for f, desc, e in conn.execute(
            "SELECT fecha, descripcion, efectivo FROM gastos WHERE fecha BETWEEN ? AND ?",
            (d, h)):
        filas.append((f, 1, "GASTO", desc, e, 0, e, "-"))
    conn.close()
    filas.sort(key=lambda r: (r[0], r[1]))
    return [(iso_a_texto(f), tipo, desc, e, y, t, s) for f, _, tipo, desc, e, y, t, s in filas]


def ventas_por_semana(hasta, cantidad=8):
    """Ingresos confirmados de las últimas `cantidad` semanas (terminando en la
    semana de `hasta`). Lista de (lunes, ingreso, gastos)."""
    lun_fin = lunes_de(hasta)
    res = []
    for k in range(cantidad - 1, -1, -1):
        lun = lun_fin - timedelta(weeks=k)
        t = totales(lun, lun + timedelta(days=6))
        res.append((lun, t["ingreso"], t["gastos"]))
    return res


def semanas_con_datos():
    """Lista de (lunes, ingreso, gastos, neto), más recientes primero."""
    conn = conectar()
    fechas = {r[0] for r in conn.execute("SELECT DISTINCT fecha FROM ingresos")}
    fechas |= {r[0] for r in conn.execute("SELECT DISTINCT fecha FROM gastos")}
    conn.close()
    lunes = sorted({lunes_de(de_iso(f)) for f in fechas}, reverse=True)
    res = []
    for l in lunes:
        t = totales(l, l + timedelta(days=6))
        res.append((l, t["ingreso"], t["gastos"], t["neto"]))
    return res


# ----------------------------------------------------------------------
# Respaldo e importación de datos de la versión anterior
# ----------------------------------------------------------------------
def respaldar(destino):
    conn = conectar()
    conn.commit()
    conn.close()
    shutil.copyfile(DB_PATH, destino)


def importar_antiguos(rutas=None):
    """Importa las bases viejas (tablas ingresos/gastos con fecha dd-mm-aaaa).
    Solo se ejecuta una vez por archivo (se recuerda en la tabla meta).
    Devuelve (ingresos_importados, gastos_importados)."""
    if rutas is None:
        rutas = []
        for base in {carpeta_recursos(), carpeta_programa()}:
            for sub in ("datos_antiguos",):
                p = os.path.join(base, sub)
                if os.path.isdir(p):
                    rutas += [os.path.join(p, f) for f in sorted(os.listdir(p))
                              if f.lower().endswith(".db")]
        # bases de la carpeta "datos" de la versión anterior
        viejo = os.path.join(carpeta_programa(), "datos")
        if os.path.isdir(viejo) and os.path.abspath(viejo) != os.path.abspath(carpeta_datos()):
            rutas += [os.path.join(viejo, f) for f in sorted(os.listdir(viejo))
                      if f.lower().endswith(".db")]
    n_i = n_g = 0
    conn = conectar()
    for ruta in rutas:
        try:
            firma = "imp:%s:%d" % (os.path.basename(ruta), os.path.getsize(ruta))
            if conn.execute("SELECT 1 FROM meta WHERE clave=?", (firma,)).fetchone():
                continue
            src = sqlite3.connect(ruta)
            try:
                for f, d, e, y, t, s in src.execute(
                        "SELECT fecha, descripcion, efectivo, yape, total, estado FROM ingresos"):
                    try:
                        fi = a_iso(texto_a_date(f))
                    except Exception:
                        continue
                    existe = conn.execute(
                        "SELECT 1 FROM ingresos WHERE fecha=? AND descripcion=? AND efectivo=? AND yape=?",
                        (fi, d, e or 0, y or 0)).fetchone()
                    if existe:
                        continue
                    conn.execute(
                        "INSERT INTO ingresos (fecha, descripcion, efectivo, yape, total, estado) "
                        "VALUES (?,?,?,?,?,?)", (fi, d, e or 0, y or 0, (e or 0) + (y or 0),
                                                 s or "CONFIRMADO"))
                    n_i += 1
                for f, d, e in src.execute("SELECT fecha, descripcion, efectivo FROM gastos"):
                    try:
                        fi = a_iso(texto_a_date(f))
                    except Exception:
                        continue
                    existe = conn.execute(
                        "SELECT 1 FROM gastos WHERE fecha=? AND descripcion=? AND efectivo=?",
                        (fi, d, e or 0)).fetchone()
                    if existe:
                        continue
                    conn.execute("INSERT INTO gastos (fecha, descripcion, efectivo) VALUES (?,?,?)",
                                 (fi, d, e or 0))
                    n_g += 1
            finally:
                src.close()
            conn.execute("INSERT OR REPLACE INTO meta (clave, valor) VALUES (?, '1')", (firma,))
            conn.commit()
        except Exception:
            continue
    conn.commit()
    conn.close()
    return n_i, n_g
