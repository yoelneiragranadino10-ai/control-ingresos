# Control de Ingresos v2.0

## Probar en VS Code
1. Instala Python 3.8 o superior (marca "Add Python to PATH").
2. Abre esta carpeta en VS Code, abre una terminal y ejecuta:
   ```
   pip install -r requirements.txt
   python main.py
   ```
   (o doble clic en `ejecutar.bat`, o F5 en VS Code).

En modo VS Code la base de datos queda en `datos/ingresos.db` (junto al código).
Cuando el programa está instalado, queda en `%APPDATA%\ControlIngresos\ingresos.db`
(así sobrevive a reinstalaciones y no necesita permisos de administrador).

La primera vez, el programa importa solo los datos de la versión anterior
(carpeta `datos_antiguos/`). No se duplican si lo abres otra vez.

## Crear el instalador (.exe) para otras PC (Windows 7, 8, 10, 11)
1. Instala **Python 3.8.10** (último compatible con Windows 7; la versión de 32 bits
   sirve para PC de 32 y 64 bits).
2. Instala **Inno Setup** (gratis): https://jrsoftware.org/isdl.php
3. Doble clic en `construir_exe.bat`.
   - Genera `dist\Control_Ingresos\Control_Ingresos.exe` (programa portátil).
   - Genera `instalador\Instalador_Control_Ingresos.exe` (el que instalas en cualquier PC).

## Cómo funciona
- **Semana de lunes a domingo.** Cada lunes la tabla de trabajo aparece vacía sola
  (aunque el programa esté abierto desde el domingo). Nada se borra: todo queda en la BD.
- **ABRIR SEMANA** muestra semanas anteriores; **SEMANA ACTUAL** vuelve a la actual.
- **Totales:** solo cuentan los ingresos CONFIRMADOS. Neto = ingresos - gastos.
- **Reportes:** periodo (semana, mes, últimos 30 días, historial o fechas a elección),
  resumen por día, detalle, gráfico de barras semanal con flechas ▲/▼ y exportación a PDF.
- **RESPALDO BD:** guarda una copia del archivo de base de datos donde tú quieras.
