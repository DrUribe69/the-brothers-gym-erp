# Estadísticas Inteligentes — Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Crear un dashboard de estadísticas premium con KPIs en tiempo real, gráficos interactivos con ApexCharts, análisis de retención/deserción e inteligencia de negocio, todo usando los datos existentes de `UsuarioGym`, `Membresia` y `Renovacion`.

**Architecture:** Vista Django que calcula métricas y las serializa a JSON. Template `estadisticas.html` renderiza con ApexCharts.js (CDN), Alpine.js para animaciones de KPIs, y el diseño oscuro dorado del sistema. Sin nuevos modelos en esta fase — toda la inteligencia viene de consultas sobre los modelos existentes.

**Tech Stack:** Django (views + ORM), ApexCharts.js (CDN), Alpine.js, Django Templates, Tailwind CSS (existente)

---

### Task 1: URL + Vista Esqueleto

**Files:**
- Modify: `gym/urls.py`
- Modify: `gym/views.py`

**Step 1: Registrar la URL**

En `gym/urls.py`, añadir antes del cierre de `urlpatterns`:
```python
    # Estadísticas
    path('estadisticas/', views.estadisticas_dashboard, name='estadisticas_dashboard'),
```

**Step 2: Crear la vista esqueleto**

En `gym/views.py`, añadir al final del archivo:
```python
@login_required
def estadisticas_dashboard(request):
    return render(request, 'gym/estadisticas.html', {})
```

**Step 3: Crear template esqueleto**

Crear `templates/gym/estadisticas.html` con:
```html
{% extends 'base.html' %}
{% block title %}Estadísticas — The Brother's Gym{% endblock %}
{% block page_title %}📊 Estadísticas Inteligentes{% endblock %}
{% block page_subtitle %}Métricas y análisis del rendimiento del gimnasio{% endblock %}
{% block content %}
<p class="text-gray-500">Cargando dashboard...</p>
{% endblock %}
```

**Step 4: Añadir enlace al sidebar**

En `templates/base.html`, dentro del bloque "Gestión y Control" (después del enlace de Caja del Día, antes de Centro de Alertas):
```html
          <a href="{% url 'estadisticas_dashboard' %}"
             class="sidebar-link {% if request.resolver_match.url_name == 'estadisticas_dashboard' %}active{% endif %}">
            <span class="text-xl opacity-80">📈</span>
            <span>Estadísticas</span>
          </a>
```

**Step 5: Verificar manualmente**

Navegar a `http://127.0.0.1:8001/estadisticas/` — debe cargar sin errores con el texto "Cargando dashboard..."

**Step 6: Commit**
```bash
git add gym/urls.py gym/views.py templates/gym/estadisticas.html templates/base.html
git commit -m "feat: añadir ruta y vista esqueleto del dashboard de estadísticas"
```

---

### Task 2: Backend — Cálculo de KPIs

**Files:**
- Modify: `gym/views.py` (función `estadisticas_dashboard`)

**Contexto:** Los modelos existentes son suficientes para calcular todos los KPIs. `UsuarioGym` tiene `fecha_registro`. `Membresia` tiene `activa`, `tipo_plan`, `fecha_vencimiento`. `Renovacion` tiene `fecha_renovacion` y `valor_pagado`.

**Step 1: Implementar el cálculo de KPIs**

Reemplazar la vista esqueleto con la implementación completa:

```python
@login_required
def estadisticas_dashboard(request):
    from django.db.models import Sum, Count
    from datetime import date, timedelta
    import json

    hoy = date.today()
    inicio_mes = hoy.replace(day=1)

    # ── KPIs básicos ─────────────────────────────────────────────────────────
    total_usuarios = UsuarioGym.objects.count()

    # Activos: tienen membresía activa cuya fecha no venció
    usuarios_con_membresia = UsuarioGym.objects.prefetch_related('membresias').all()
    activos = 0
    vencidos = 0
    por_vencer = 0
    sin_membresia = 0
    for u in usuarios_con_membresia:
        estado = u.estado_membresia
        if estado in ('ACTIVO', 'POR_VENCER', 'VALERA_ACTIVA'):
            activos += 1
        if estado == 'VENCIDO':
            vencidos += 1
        if estado == 'POR_VENCER':
            por_vencer += 1
        if estado == 'SIN_MEMBRESIA':
            sin_membresia += 1

    nuevos_mes = UsuarioGym.objects.filter(fecha_registro__gte=inicio_mes).count()

    ingresos_mes = Renovacion.objects.filter(
        fecha_renovacion__gte=inicio_mes
    ).aggregate(total=Sum('valor_pagado'))['total'] or 0

    # Tasa de renovación: renovados en los últimos 90 días / usuarios con alguna membresía vencida
    hace_90 = hoy - timedelta(days=90)
    renovados_90 = Renovacion.objects.filter(
        fecha_renovacion__gte=hace_90
    ).values('usuario').distinct().count()
    tasa_renovacion = round((renovados_90 / total_usuarios * 100), 1) if total_usuarios > 0 else 0

    # ── Evolución mensual (últimos 12 meses) ──────────────────────────────────
    meses_labels = []
    meses_ingresos = []
    meses_nuevos = []
    meses_renovaciones = []

    for i in range(11, -1, -1):
        if hoy.month - i <= 0:
            mes = hoy.month - i + 12
            anio = hoy.year - 1
        else:
            mes = hoy.month - i
            anio = hoy.year
        inicio = date(anio, mes, 1)
        if mes == 12:
            fin = date(anio + 1, 1, 1)
        else:
            fin = date(anio, mes + 1, 1)

        label = inicio.strftime('%b %Y')
        meses_labels.append(label)

        ingreso = Renovacion.objects.filter(
            fecha_renovacion__gte=inicio, fecha_renovacion__lt=fin
        ).aggregate(total=Sum('valor_pagado'))['total'] or 0
        meses_ingresos.append(float(ingreso))

        nuevos = UsuarioGym.objects.filter(
            fecha_registro__gte=inicio, fecha_registro__lt=fin
        ).count()
        meses_nuevos.append(nuevos)

        reno = Renovacion.objects.filter(
            fecha_renovacion__gte=inicio, fecha_renovacion__lt=fin
        ).count()
        meses_renovaciones.append(reno)

    # ── Planes más usados ─────────────────────────────────────────────────────
    planes_raw = (
        Membresia.objects.values('tipo_plan')
        .annotate(total=Count('id'))
        .order_by('-total')[:6]
    )
    plan_nombres = dict(PLAN_CHOICES)
    planes_labels = [plan_nombres.get(p['tipo_plan'], p['tipo_plan']) for p in planes_raw]
    planes_valores = [p['total'] for p in planes_raw]

    # ── Usuarios en riesgo de deserción ──────────────────────────────────────
    # Usuarios con membresía vencida o por vencer (se estiman como deserción potencial)
    en_riesgo = []
    for u in usuarios_con_membresia:
        estado = u.estado_membresia
        m = u.membresia_activa
        if estado in ('VENCIDO', 'POR_VENCER') and m and m.fecha_vencimiento:
            dias = (hoy - m.fecha_vencimiento).days if estado == 'VENCIDO' else 0
            if estado == 'VENCIDO':
                if dias > 30:
                    riesgo = 'Alto'
                elif dias > 7:
                    riesgo = 'Medio'
                else:
                    riesgo = 'Bajo'
            else:
                riesgo = 'Bajo'
            en_riesgo.append({
                'nombre': u.nombre,
                'estado': estado,
                'dias': dias,
                'riesgo': riesgo,
                'pk': u.pk,
            })
    en_riesgo = sorted(en_riesgo, key=lambda x: x['dias'], reverse=True)[:10]

    # ── Insight de mes más fuerte ─────────────────────────────────────────────
    if meses_ingresos:
        idx_mejor = meses_ingresos.index(max(meses_ingresos))
        mes_estrella = meses_labels[idx_mejor]
        ingreso_estrella = meses_ingresos[idx_mejor]
    else:
        mes_estrella = '—'
        ingreso_estrella = 0

    context = {
        'kpis': {
            'total': total_usuarios,
            'activos': activos,
            'vencidos': vencidos,
            'por_vencer': por_vencer,
            'sin_membresia': sin_membresia,
            'nuevos_mes': nuevos_mes,
            'ingresos_mes': int(ingresos_mes),
            'tasa_renovacion': tasa_renovacion,
        },
        'chart_meses_labels': json.dumps(meses_labels),
        'chart_ingresos': json.dumps(meses_ingresos),
        'chart_nuevos': json.dumps(meses_nuevos),
        'chart_renovaciones': json.dumps(meses_renovaciones),
        'chart_planes_labels': json.dumps(planes_labels),
        'chart_planes_valores': json.dumps(planes_valores),
        'en_riesgo': en_riesgo,
        'mes_estrella': mes_estrella,
        'ingreso_estrella': int(ingreso_estrella),
    }
    return render(request, 'gym/estadisticas.html', context)
```

También añadir `PLAN_CHOICES` al import en la vista (ya está en models.py como constante):
```python
from gym.models import UsuarioGym, Membresia, Renovacion, PLAN_CHOICES
```
(Verificar que `PLAN_CHOICES` ya está importado o añadirlo al bloque de imports al tope de `views.py`.)

**Step 2: Verificar en Django shell que la vista no lanza errores**
```bash
python manage.py check
```
Expected output: `System check identified no issues (0 silenced).`

**Step 3: Commit**
```bash
git add gym/views.py
git commit -m "feat: calcular KPIs y series temporales en la vista de estadísticas"
```

---

### Task 3: Template Premium — KPIs y Gráficos

**Files:**
- Overwrite: `templates/gym/estadisticas.html`

**Step 1: Implementar el template completo**

Crear el template `templates/gym/estadisticas.html` con el diseño premium oscuro/dorado:

```html
{% extends 'base.html' %}
{% block title %}Estadísticas — The Brother's Gym{% endblock %}
{% block page_title %}📊 Estadísticas Inteligentes{% endblock %}
{% block page_subtitle %}Análisis en tiempo real del rendimiento del gimnasio{% endblock %}

{% block extra_head %}
<script src="https://cdn.jsdelivr.net/npm/apexcharts"></script>
<script src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js" defer></script>
<style>
  .kpi-card {
    background: linear-gradient(135deg, #141414 0%, #1a1a1a 100%);
    border: 1px solid rgba(253, 224, 71, 0.15);
    border-radius: 16px;
    padding: 1.5rem;
    transition: all 0.3s ease;
  }
  .kpi-card:hover {
    border-color: rgba(253, 224, 71, 0.4);
    box-shadow: 0 8px 32px rgba(253, 224, 71, 0.08);
    transform: translateY(-2px);
  }
  .kpi-value {
    font-size: 2.25rem;
    font-weight: 800;
    color: #fde047;
    line-height: 1;
  }
  .kpi-label {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #9ca3af;
    margin-top: 0.5rem;
  }
  .kpi-icon {
    font-size: 1.75rem;
    margin-bottom: 0.75rem;
  }
  .chart-card {
    background: #141414;
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 16px;
    padding: 1.5rem;
  }
  .chart-title {
    font-size: 0.875rem;
    font-weight: 700;
    color: #fde047;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 1.25rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }
  .riesgo-alto   { color: #f87171; }
  .riesgo-medio  { color: #fbbf24; }
  .riesgo-bajo   { color: #34d399; }
  .insight-box {
    background: linear-gradient(135deg, rgba(253,224,71,0.08) 0%, rgba(253,224,71,0.03) 100%);
    border: 1px solid rgba(253, 224, 71, 0.2);
    border-radius: 12px;
    padding: 1rem 1.25rem;
    margin-bottom: 1rem;
    font-size: 0.875rem;
    color: #d1d5db;
  }
  .insight-box strong { color: #fde047; }
</style>
{% endblock %}

{% block content %}
<div class="space-y-8" x-data="statsApp()">

  <!-- ── KPIs ──────────────────────────────────────────────────────────── -->
  <div class="grid grid-cols-2 md:grid-cols-4 gap-4">

    <div class="kpi-card">
      <div class="kpi-icon">🏋️</div>
      <div class="kpi-value" x-text="fmt({{ kpis.total }})">0</div>
      <div class="kpi-label">Usuarios Totales</div>
    </div>

    <div class="kpi-card">
      <div class="kpi-icon">✅</div>
      <div class="kpi-value" style="color:#34d399" x-text="fmt({{ kpis.activos }})">0</div>
      <div class="kpi-label">Activos Ahora</div>
    </div>

    <div class="kpi-card">
      <div class="kpi-icon">🔴</div>
      <div class="kpi-value" style="color:#f87171" x-text="fmt({{ kpis.vencidos }})">0</div>
      <div class="kpi-label">Membresías Vencidas</div>
    </div>

    <div class="kpi-card">
      <div class="kpi-icon">⚡</div>
      <div class="kpi-value" style="color:#60a5fa" x-text="fmt({{ kpis.por_vencer }})">0</div>
      <div class="kpi-label">Por Vencer (≤5 días)</div>
    </div>

    <div class="kpi-card">
      <div class="kpi-icon">🆕</div>
      <div class="kpi-value" x-text="fmt({{ kpis.nuevos_mes }})">0</div>
      <div class="kpi-label">Nuevos Este Mes</div>
    </div>

    <div class="kpi-card">
      <div class="kpi-icon">💰</div>
      <div class="kpi-value" style="font-size:1.6rem" x-text="'$'+fmtM({{ kpis.ingresos_mes }})">$0</div>
      <div class="kpi-label">Ingresos del Mes</div>
    </div>

    <div class="kpi-card">
      <div class="kpi-icon">🔄</div>
      <div class="kpi-value" x-text="'{{ kpis.tasa_renovacion }}%'">0%</div>
      <div class="kpi-label">Tasa Renovación 90d</div>
    </div>

    <div class="kpi-card">
      <div class="kpi-icon">⚫</div>
      <div class="kpi-value" style="color:#6b7280" x-text="fmt({{ kpis.sin_membresia }})">0</div>
      <div class="kpi-label">Sin Membresía</div>
    </div>
  </div>

  <!-- ── Insight principal ─────────────────────────────────────────────── -->
  <div class="insight-box">
    🏆 <strong>Mes estrella:</strong> {{ mes_estrella }} con ingresos de
    <strong>${{ ingreso_estrella|floatformat:0 }}</strong>.
    El gym tiene <strong>{{ kpis.activos }}</strong> miembros activos de
    <strong>{{ kpis.total }}</strong> registrados
    (<strong>{% widthratio kpis.activos kpis.total 100 %}%</strong> de retención actual).
  </div>

  <!-- ── Gráficos principales ──────────────────────────────────────────── -->
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">

    <!-- Ingresos mensuales -->
    <div class="chart-card">
      <div class="chart-title">💵 Ingresos por Mes (últimos 12 meses)</div>
      <div id="chart-ingresos"></div>
    </div>

    <!-- Nuevos usuarios y renovaciones -->
    <div class="chart-card">
      <div class="chart-title">📈 Nuevos Usuarios vs. Renovaciones</div>
      <div id="chart-crecimiento"></div>
    </div>

    <!-- Distribución de planes -->
    <div class="chart-card">
      <div class="chart-title">🎯 Distribución de Planes</div>
      <div id="chart-planes"></div>
    </div>

    <!-- Estado actual del gym -->
    <div class="chart-card">
      <div class="chart-title">🔵 Estado Actual de Usuarios</div>
      <div id="chart-estados"></div>
    </div>

  </div>

  <!-- ── Usuarios en riesgo ────────────────────────────────────────────── -->
  {% if en_riesgo %}
  <div class="chart-card">
    <div class="chart-title">⚠️ Usuarios en Riesgo de Deserción</div>
    <table class="w-full text-sm">
      <thead>
        <tr class="border-b border-white/10">
          <th class="text-left py-2 pr-4 text-gray-400 font-semibold">Usuario</th>
          <th class="text-left py-2 pr-4 text-gray-400 font-semibold">Estado</th>
          <th class="text-left py-2 pr-4 text-gray-400 font-semibold">Días vencido</th>
          <th class="text-left py-2 text-gray-400 font-semibold">Riesgo</th>
        </tr>
      </thead>
      <tbody>
        {% for u in en_riesgo %}
        <tr class="border-b border-white/5 hover:bg-white/3 transition-colors">
          <td class="py-2.5 pr-4">
            <a href="{% url 'detalle_usuario' u.pk %}" class="text-brand-300 hover:text-brand-400 font-medium">
              {{ u.nombre }}
            </a>
          </td>
          <td class="py-2.5 pr-4 text-gray-400">
            {% if u.estado == 'VENCIDO' %}🔴 Vencido{% else %}🟡 Por vencer{% endif %}
          </td>
          <td class="py-2.5 pr-4 text-gray-300">{{ u.dias }} días</td>
          <td class="py-2.5 font-bold riesgo-{{ u.riesgo|lower }}">{{ u.riesgo }}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% endif %}

</div>
{% endblock %}

{% block extra_js %}
<script>
const CHART_OPTS = {
  chart: { background: 'transparent', foreColor: '#9ca3af', fontFamily: 'Inter, sans-serif', toolbar: { show: false } },
  grid: { borderColor: 'rgba(255,255,255,0.06)' },
  tooltip: { theme: 'dark' },
};

// Ingresos mensuales
new ApexCharts(document.getElementById('chart-ingresos'), {
  ...CHART_OPTS,
  chart: { ...CHART_OPTS.chart, type: 'area', height: 250, sparkline: { enabled: false } },
  series: [{ name: 'Ingresos ($)', data: {{ chart_ingresos }} }],
  xaxis: { categories: {{ chart_meses_labels }}, labels: { style: { colors: '#6b7280', fontSize: '11px' } } },
  yaxis: { labels: { formatter: v => '$' + (v/1000).toFixed(0) + 'k', style: { colors: '#6b7280' } } },
  colors: ['#fde047'],
  fill: { type: 'gradient', gradient: { shadeIntensity: 1, opacityFrom: 0.4, opacityTo: 0.05 } },
  stroke: { curve: 'smooth', width: 2 },
}).render();

// Crecimiento
new ApexCharts(document.getElementById('chart-crecimiento'), {
  ...CHART_OPTS,
  chart: { ...CHART_OPTS.chart, type: 'bar', height: 250 },
  series: [
    { name: 'Nuevos Usuarios', data: {{ chart_nuevos }} },
    { name: 'Renovaciones', data: {{ chart_renovaciones }} },
  ],
  xaxis: { categories: {{ chart_meses_labels }}, labels: { style: { colors: '#6b7280', fontSize: '11px' } } },
  colors: ['#fde047', '#34d399'],
  plotOptions: { bar: { borderRadius: 4, columnWidth: '60%' } },
}).render();

// Planes
new ApexCharts(document.getElementById('chart-planes'), {
  ...CHART_OPTS,
  chart: { ...CHART_OPTS.chart, type: 'donut', height: 250 },
  series: {{ chart_planes_valores }},
  labels: {{ chart_planes_labels }},
  colors: ['#fde047','#34d399','#60a5fa','#f87171','#a78bfa','#fb923c'],
  legend: { position: 'bottom', labels: { colors: '#9ca3af' } },
  dataLabels: { style: { colors: ['#141414'] } },
}).render();

// Estados
new ApexCharts(document.getElementById('chart-estados'), {
  ...CHART_OPTS,
  chart: { ...CHART_OPTS.chart, type: 'radialBar', height: 250 },
  series: [
    Math.round({{ kpis.activos }} / ({{ kpis.total }} || 1) * 100),
    Math.round({{ kpis.vencidos }} / ({{ kpis.total }} || 1) * 100),
    Math.round({{ kpis.por_vencer }} / ({{ kpis.total }} || 1) * 100),
  ],
  labels: ['Activos', 'Vencidos', 'Por vencer'],
  colors: ['#34d399', '#f87171', '#fbbf24'],
  plotOptions: { radialBar: { dataLabels: { name: { color: '#9ca3af' }, value: { color: '#fde047', fontWeight: 700 } } } },
}).render();

// Alpine.js KPI count-up
function statsApp() {
  return {
    fmt(n) { return Number(n).toLocaleString('es-CO'); },
    fmtM(n) { return n >= 1000000 ? (n/1000000).toFixed(1)+'M' : n >= 1000 ? (n/1000).toFixed(0)+'K' : n; },
  };
}
</script>
{% endblock %}
```

**Step 2: Verificar visualmente**

Navegar a `http://127.0.0.1:8001/estadisticas/` — debe mostrar KPIs con datos reales y 4 gráficos ApexCharts correctamente renderizados.

**Step 3: Commit**
```bash
git add templates/gym/estadisticas.html
git commit -m "feat: implementar dashboard de estadísticas premium con KPIs y gráficos ApexCharts"
```

---

### Task 4: Endpoint JSON para datos en tiempo real (opcional, YAGNI — omitir si el template funciona)

> Omitido por YAGNI. Los datos ya se renderizan desde el servidor. Si en el futuro se necesita actualización sin recargar, se añade un endpoint `/estadisticas/json/`.

---

### Verificación Final

```bash
python manage.py test gym
```
Expected: todos los tests pasan (el dashboard no tiene tests propios ya que es una vista de solo lectura sin lógica de negocio nueva).

```bash
python manage.py check
```
Expected: `System check identified no issues (0 silenced).`
