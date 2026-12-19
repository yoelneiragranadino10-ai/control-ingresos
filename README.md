# Control de Ingresos

Programa de escritorio para Windows que controla los **ingresos y gastos semanales** de una microempresa. Lo desarrollé para uso real en el negocio donde trabajo: reemplazó el registro manual por una herramienta con base de datos, reportes y PDF.

> Proyecto hecho con Python, usando IA como herramienta de apoyo durante el desarrollo. Lo sigo estudiando y mejorando.

## Capturas

| Registro semanal | Reportes |
|---|---|
| ![Registro](capturas/registro.png) | ![Reportes](capturas/reportes.png) |

PDF generado: [ver ejemplo](capturas/ejemplo_reporte.pdf)

## Qué hace

- **Registro de ingresos** en efectivo y por Yape, con estado *pendiente* o *confirmado*.
- **Registro de gastos** con descripción y monto.
- **Semana de lunes a domingo:** cada lunes la tabla de trabajo aparece vacía sola. Nada se borra; el historial queda guardado.
- **Abrir semanas anteriores** y consultar sus totales.
- **Reportes** por semana, mes, últimos 30 días, todo el historial o fechas a elección:
  - resumen de ingresos, efectivo, Yape, gastos y neto
  - resumen por día y detalle de movimientos
  - gráfico de barras de las últimas 8 semanas con flechas ▲ / ▼ que indican si las ventas subieron o bajaron
- **Exportación a PDF** del registro semanal y de los reportes.
- **Base de datos SQLite** local y botón de **respaldo**.
- Interfaz que se adapta al tamaño de la ventana y a pantallas con escala de 125 % o 150 %.

## Tecnologías

| Parte | Herramienta |
|---|---|
| Lenguaje | Python 3 |
| Interfaz | Tkinter (widgets propios con degradados) |
| Base de datos | SQLite |
| PDF | ReportLab |
| Empaquetado | PyInstaller (+ Inno Setup para el instalador) |

## Estructura

```
main.py          punto de entrada
ui.py            ventana principal, pestañas Registro y Reportes
tema.py          colores, botones, tarjetas y tabla en cuadrícula
database.py      base de datos, semanas, totales y reportes
pdf_export.py    generación de los PDF
```

## Cómo ejecutarlo

Requiere Python 3.8 o superior.

```
pip install -r requirements.txt
python main.py
```

La base de datos se crea sola la primera vez en la carpeta `datos/`. Si el programa está instalado como `.exe`, queda en `%APPDATA%\ControlIngresos`.

## Crear el programa para Windows

```
pyinstaller --noconfirm --clean --windowed --name Control_Ingresos --icon icon.ico --add-data "icon.ico;." main.py
```

Para crear un instalador, usa `construir_exe.bat` junto con Inno Setup (`instalador.iss`). Para que funcione en Windows 7 se necesita compilar con Python 3.8.

## Aprendizajes

- Diseño de una base de datos relacional sencilla y consultas con SQL.
- Lógica de semanas por fecha, sin guardar la semana como dato aparte.
- Interfaces con Tkinter y dibujo de gráficos con Canvas.
- Generación de documentos PDF con tablas y gráficos.
- Control de versiones con Git y GitHub.

## Autor

**Yoel Neira** — estudiante de Ingeniería de Sistemas.
