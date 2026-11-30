# Diseño: Exportación de PDF por Rango de Fechas o Día Único (Calendario)

Este documento detalla el diseño técnico para la exportación de reportes de caja en base a una fecha específica o un rango de fechas personalizado usando Flatpickr, con una interfaz adaptada a la estética premium oscura y dorada (Dark & Gold) del gimnasio, e indicación de la hora exacta local del PC del usuario.

## Requerimientos

1. **Rango o Día Único en Calendario:** Permitir que el usuario seleccione una sola fecha o un rango de fechas.
2. **Interfaz Limpia:** Mostrar únicamente "Día" y "Calendario" en el panel principal y reporte.
3. **Botón Dinámico de Calendario:** Reemplazar el input del calendario por un botón estilizado que muestra la fecha seleccionada (`rango_texto`) y cambia de estado (activo/inactivo).
4. **Backend Flexible:** Adaptar la vista `reporte_caja` para titular adecuadamente si las fechas son iguales y pasar `rango_texto` en el contexto.
5. **Alineación de Colores (Dark & Gold):** Reemplazar los colores morados/violetas en `reporte.html` por tonos de dorado y negro carbón que armonicen con el resto de la aplicación.
6. **Hora de Generación Local:** Mostrar la fecha y hora exacta (con hora, minuto, segundo y AM/PM) del PC del cliente al abrir o generar el reporte.

## Detalles del Diseño

### 1. Cambios en Backend (`gym/views.py`)

* Si se reciben `desde` y `hasta`:
  * Asignar `inicio = desde` e `fin = hasta`.
  * Si `inicio == fin`:
    * `titulo = "Reporte del Día — DD/MM/AAAA"`
    * `periodo = "dia"`
    * `rango_texto = "DD/MM/AAAA"`
  * Si `inicio != fin`:
    * `titulo = "Reporte Personalizado — DD/MM/AAAA al DD/MM/AAAA"`
    * `periodo = "personalizado"`
    * `rango_texto = "DD/MM/AAAA - DD/MM/AAAA"`

### 2. Cambios en Panel de Caja (`caja/dashboard.html`)

* Se eliminan los botones rápidos de Semana y Mes.
* Quedará el botón `📄 Día Hoy` y el botón `📅 Calendario`.
* Flatpickr procesará `onClose` para manejar `selectedDates.length === 1` o `=== 2`.

### 3. Cambios en Vista de Reporte (`caja/reporte.html`)

* Se eliminan los botones rápidos de Semana y Mes de la barra superior.
* Quedará el botón `📄 Día Hoy` y el botón `📅 <rango_texto o "Seleccionar Fecha/Rango">` que abrirá Flatpickr directamente al hacer clic.
* Se redefine `:root` CSS:
  * `--brand: #a68c34;` (dorado oscuro).
  * `--brand-light: #fffdf0;` (dorado muy claro/crema).
* Se actualiza `.screen-only` a un degradado oscuro:
  `background: linear-gradient(135deg, #0a0a0a 0%, #1c1c1c 100%);`
  `border-bottom: 1px solid rgba(245,223,135,0.15);`
* Los botones activos tendrán fondo dorado (`#f5df87`) y texto negro (`#0a0a0a`).
* Se agregan los identificadores `#report-generation-time` y `#report-footer-time` a la fecha de generación de encabezado y pie de página.
* Un script JS al final del body lee la hora del PC (`new Date()`), la formatea y actualiza estos contenedores al cargar.
