# Reporte por Calendario (Día / Rango) Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Permitir al usuario generar el reporte PDF seleccionando hoy (Día), un día específico, o un rango de fechas con Flatpickr, mostrando la hora exacta local del PC en el PDF.

**Architecture:** Modificar `gym/views.py` para adecuar el título y generar `rango_texto` en el contexto. Actualizar `templates/gym/caja/reporte.html` para usar un botón que abra Flatpickr e indique las fechas seleccionadas, y actualizar los colores CSS de la página a dorado/negro. Añadir script JS para inyectar la fecha y hora local del navegador.

**Tech Stack:** Django, Flatpickr (JS library), CSS, HTML5.

---

### Task 1: Backend View Update and Tests
(Already completed and tested)

---

### Task 2: Update Report Page Template Styles, Colors and Local Time

**Files:**
- Modify: `templates/gym/caja/reporte.html`

**Step 1: Write implementation**

* Reemplazar la fecha en el encabezado (`reporte.html`):
```html
      <div class="report-date" id="report-generation-time">Generado el {{ hoy|date:"d \d\e F, Y" }}</div>
```

* Reemplazar la fecha en el pie de página (`reporte.html`):
```html
    <p style="margin-top:3px">Reporte generado el <span id="report-footer-time">{{ hoy|date:"d \d\e F Y" }}</span> &bull; Período: {{ inicio|date:"d/m/Y" }} – {{ fin|date:"d/m/Y" }}</p>
```

* Agregar script al final del body (`reporte.html`) para inicializar el reloj del PC local:
```html
<script>
  (function() {
    const meses = [
      "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
      "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
    ];
    const now = new Date();
    const dia = now.getDate();
    const mes = meses[now.getMonth()];
    const anio = now.getFullYear();
    const timeOptions = { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true };
    const timeStr = now.toLocaleTimeString('es-ES', timeOptions);

    const displayStrHeader = `Generado el ${dia} de ${mes}, ${anio} a las ${timeStr}`;
    const displayStrFooter = `${dia} de ${mes} ${anio} a las ${timeStr}`;

    const headerEl = document.getElementById('report-generation-time');
    const footerEl = document.getElementById('report-footer-time');
    if (headerEl) headerEl.textContent = displayStrHeader;
    if (footerEl) footerEl.textContent = displayStrFooter;
  })();
</script>
```

**Step 2: Verify tests**

Run: `.\venv\Scripts\python.exe manage.py test`
Expected: PASS
