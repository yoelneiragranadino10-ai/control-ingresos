import sys
import tkinter as tk
from tkinter import messagebox


def _dpi_nitido():
    """Evita que Windows desenfoque el programa en pantallas con escala 125%/150%."""
    if not sys.platform.startswith("win"):
        return
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)      # Windows 8.1 / 10 / 11
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()       # Windows 7 / 8
        except Exception:
            pass


def principal():
    _dpi_nitido()
    import database as db
    db.crear_tablas()
    n_i, n_g = db.importar_antiguos()      # trae los datos de la versión anterior (solo 1 vez)
    root = tk.Tk()
    from ui import App
    App(root)
    if n_i or n_g:
        messagebox.showinfo("Datos importados",
                            "Se importaron los datos de la versión anterior:\n"
                            "%d ingresos y %d gastos." % (n_i, n_g))
    root.mainloop()


if __name__ == "__main__":
    principal()
