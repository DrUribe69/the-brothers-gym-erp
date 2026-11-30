Plan de Desarrollo — Módulo de Estadísticas Inteligentes
The Brother’s Gym Management

Objetivo: crear una nueva sección llamada “Estadísticas” dentro del módulo Gestión y Control, enfocada en métricas reales del gimnasio, análisis de comportamiento de usuarios, retención, desertores, crecimiento y rendimiento mensual mediante dashboards modernos, gráficos interactivos y visualizaciones animadas.

Objetivo del módulo

El módulo de estadísticas debe permitir al administrador entender:

Cómo está creciendo el gimnasio
Qué usuarios desertan y cuándo
Qué planes funcionan mejor
Cuáles son los meses más fuertes y más débiles
Qué porcentaje de usuarios renueva
Cómo evoluciona el negocio mes a mes
Qué decisiones tomar para mejorar ingresos y retención

El sistema debe verse moderno, profesional y visualmente atractivo, similar a dashboards SaaS premium.

Nueva Sección del Sidebar
Gestión y Control

Agregar nuevo botón:

<a href="{% url 'estadisticas_dashboard' %}"
   class="flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-premium-600 transition-colors">
    <svg class="w-5 h-5"><!-- icono gráfico --></svg>
    Estadísticas
</a>
Arquitectura del Módulo
Nuevo módulo visual:
Gestión y Control
    ├── Caja del Día
    ├── Centro de Alertas
    └── Estadísticas
Dashboard de Estadísticas — Secciones Principales
1. KPIs PRINCIPALES (Tarjetas superiores)

Mostrar tarjetas animadas con números en tiempo real.

Métricas recomendadas
Usuarios Totales

Cantidad total registrada históricamente.

Usuarios Activos

Usuarios con membresía vigente.

Usuarios Vencidos

Usuarios que no renovaron.

Tasa de Renovación

Porcentaje de usuarios que renovaron.

(Total renovados / total vencidos) * 100
Desertores

Usuarios que abandonaron el gimnasio.

Nuevos este mes

Usuarios registrados en el mes actual.

Ingresos del mes

Total generado en renovaciones y pagos.

Promedio de permanencia

Cuánto dura un usuario promedio en el gym.

2. Estadística MÁS IMPORTANTE — Retención y Deserción
Objetivo

Detectar:

Cuándo abandona la gente
En qué mes desertan más
Qué tipo de plan tiene más deserción
Gráfico: Curva de Retención
Mostrar:
Mes 1 → 100%
Mes 2 → 82%
Mes 3 → 64%
Mes 6 → 40%
Mes 12 → 18%

Esto permite entender:

En qué momento se pierden más clientes
Cuánto dura realmente un usuario
Gráfico recomendado
Área animada
Línea suave
Hover interactivo
Tooltips
3. Usuarios Próximos a Desertar
Inteligencia recomendada

Detectar usuarios que:

llevan más de X días sin asistir
están por vencer
renovaban constantemente y dejaron de venir
Mostrar:
Usuario	Última asistencia	Riesgo
Carlos	Hace 9 días	Alto
Laura	Hace 6 días	Medio
Score de riesgo
0 - 30 = Bajo
31 - 70 = Medio
71 - 100 = Alto
4. Meses Más Fuertes del Gym
Gráfico mensual

Mostrar:

ingresos por mes
renovaciones por mes
nuevos usuarios por mes
Detectar automáticamente
Mes con más ingresos
Mes con más inscripciones
Mes con más cancelaciones
Insights automáticos

Ejemplo:

“Enero tiene un 42% más registros que el promedio.”
“Junio presenta la mayor tasa de abandono.”
5. Estadísticas de Planes
Comparar membresías

Mostrar:

Plan	Usuarios	Renovación	Deserción
Mensual	120	62%	Alta
Trimestral	58	81%	Baja
Insights útiles

Detectar:

cuál plan fideliza más
cuál deja más dinero
cuál abandonan más rápido
6. Evolución del Gym
Línea de crecimiento histórico

Mostrar evolución de:

usuarios activos
ingresos
renovaciones
asistencia

por:

semana
mes
año
7. Heatmap de Asistencia
Muy útil para gimnasios

Mostrar:

horas más concurridas
días más fuertes
horas muertas
Ejemplo:
Lunes 6PM → saturado
Martes 10AM → vacío
8. Ranking de Usuarios Más Constantes

Mostrar:

usuarios con más asistencia
usuarios con más antigüedad
usuarios que nunca han dejado vencer membresía
9. Predicción Inteligente (MUY IMPORTANTE)
Objetivo

Usar estadísticas simples para predecir:

usuarios con alta probabilidad de desertar
ingresos proyectados del próximo mes
cantidad estimada de renovaciones
Ejemplo
“Se estima que 14 usuarios no renovarán este mes.”
10. Alertas Inteligentes
Crear sistema de alertas automáticas

Ejemplos:

“La deserción aumentó un 12% este mes”
“Hay 25 usuarios sin asistir hace más de 7 días”
“Las renovaciones bajaron respecto al mes anterior”
Diseño Visual Recomendado
Estilo

Debe verse:

moderno
premium
minimalista
elegante
oscuro con dorado
animaciones suaves
Librerías Recomendadas
Frontend visual
ApexCharts.js

MUY recomendada.

Permite:

gráficas animadas
dark mode
tooltips
líneas suaves
gráficos modernos
Alternativas
Chart.js
ECharts
Recharts
Recomendación Oficial
Django + HTMX + Alpine.js + ApexCharts
Animaciones Recomendadas
Tarjetas KPI
count-up animation
fade-in
hover elevation
Gráficos
entrada animada
transición suave
actualización dinámica
Layout recomendado
┌────────────────────────────┐
│ KPIs Superiores            │
├──────────────┬─────────────┤
│ Retención    │ Ingresos    │
├──────────────┼─────────────┤
│ Heatmap      │ Planes      │
├──────────────┴─────────────┤
│ Evolución histórica        │
└────────────────────────────┘
Nuevos modelos sugeridos
Asistencia
class Asistencia(models.Model):
    usuario = models.ForeignKey(UsuarioGym)
    fecha = models.DateTimeField(auto_now_add=True)
HistorialMembresia
class HistorialMembresia(models.Model):
    usuario = models.ForeignKey(UsuarioGym)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    renovo = models.BooleanField(default=False)
Nuevas métricas calculadas
Tasa de retención
Usuarios activos después de X meses
/
Usuarios registrados originalmente
Tasa de deserción
Usuarios que dejaron vencer
/
Usuarios totales
ETAPAS DE IMPLEMENTACIÓN
ETAPA 1 — Backend de estadísticas
Tasks
crear vista estadisticas_dashboard
crear cálculos KPI
crear consultas agregadas
preparar endpoints JSON
ETAPA 2 — Dashboard visual
Tasks
cards KPI
gráficos ApexCharts
animaciones
dark mode premium
ETAPA 3 — Inteligencia de negocio
Tasks
predicción de abandono
cálculo de retención
insights automáticos
ETAPA 4 — Optimización
Tasks
filtros por fecha
exportar PDF/Excel
cache de estadísticas
Métricas MÁS IMPORTANTES para un gym

Estas son las verdaderamente útiles:

Métrica	Importancia
Retención	MUY ALTA
Deserción	MUY ALTA
Renovaciones	MUY ALTA
Ingresos mensuales	MUY ALTA
Asistencia	ALTA
Planes más usados	ALTA
Horas pico	MEDIA
Nuevos usuarios	ALTA
Recomendación estratégica MÁS IMPORTANTE

La mejor estadística que puedes tener no es cuántos usuarios tienes.

Es:

Cuánto tiempo permanecen antes de abandonar.

Porque eso define:

ingresos futuros
estabilidad del gym
satisfacción real
fidelización

Esa debe ser la métrica principal del dashboard.