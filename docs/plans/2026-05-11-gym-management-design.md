# The Brother's Gym — Diseño del Sistema de Gestión
**Fecha:** 2026-05-11

## Objetivo
Desarrollar en Django un sistema de gestión local para The Brother's Gym que permita administrar usuarios, controlar membresías con planes y precios fijos, detectar vencimientos y mostrar alertas automáticas sobre renovaciones pendientes.

## Contexto
- Datos actuales en Excel — migración con script (openpyxl)
- Deployment local (PC del gimnasio), SQLite
- UI con Tailwind CSS, patrón similar a proyecto Unitek

---

## Arquitectura

Django monolítico con app única `gym`. SQLite local. Tailwind CSS vía CDN o compilado.

```
thebrothers/
├── gym/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── forms.py
│   ├── templates/gym/
│   └── management/commands/importar_excel.py
├── static/
├── thebrothers/settings.py
├── manage.py
└── db.sqlite3
```

---

## Modelo de Datos

### UsuarioGym
- `nombre` (CharField)
- `cedula` (CharField, unique)
- `celular` (CharField)
- `edad` (IntegerField)
- `peso` (DecimalField)
- `altura` (DecimalField)
- `genero` (choices: M/F/Otro)
- `fecha_registro` (DateField, auto)

### Membresia
- FK → UsuarioGym (OneToOne activo)
- `tipo_plan` (choices: ver abajo)
- `fecha_inicio` (DateField)
- `fecha_vencimiento` (DateField, nullable para Valera)
- `visitas_restantes` (IntegerField, nullable — solo Valera)
- `observacion` (TextField, optional)
- `activa` (BooleanField)
- **Estado calculado** (property): ACTIVO / VENCIDO / POR_VENCER / VALERA_ACTIVA / VALERA_AGOTADA

### Renovacion
- FK → UsuarioGym
- FK → Membresia
- `fecha_renovacion` (DateField, auto)
- `tipo_plan` (choices)
- `valor_pagado` (DecimalField)
- `metodo_pago` (choices: EFECTIVO / CONSIGNACION / MIXTO)
- `valor_efectivo` (DecimalField, nullable)
- `valor_consignacion` (DecimalField, nullable)
- `referencia_consignacion` (CharField, optional)
- `observacion` (TextField, optional)

---

## Planes y Precios

| Constante | Nombre visible | Precio | Duración |
|---|---|---|---|
| VALERA_15 | Valera 15 días | $100.000 | 15 visitas |
| MES_PERSONALIZADO | Mes Personalizado | $83.000 | 30 días |
| MENSUALIDAD | Mensualidad | $70.000 | 30 días |
| ESTUDIANTE | Estudiante Colegio | $50.000 | 30 días |
| QUINCENA | 15 Días de Gym | $35.000 | 15 días |
| DIARIO | Pago Diario | $8.000 | 1 día |
| ZUMBA | Clase Zumba | $8.000 | 1 día |

---

## Lógica de Estado

- **Valera**: `activa` si `visitas_restantes > 0`
- **Resto**: comparar `fecha_vencimiento` con `date.today()`
  - ACTIVO: vence en > 5 días
  - POR_VENCER: vence en 0–5 días
  - VENCIDO: ya pasó

---

## Módulos y Vistas

| Módulo | URL | Descripción |
|---|---|---|
| Dashboard | `/` | Estadísticas + alertas urgentes |
| Usuarios | `/usuarios/` | Lista + filtros + búsqueda |
| Crear usuario | `/usuarios/nuevo/` | Form con membresía inicial |
| Detalle usuario | `/usuarios/<id>/` | Info + membresía + historial |
| Renovar | `/usuarios/<id>/renovar/` | Form de renovación con pago |
| Registrar visita | `/usuarios/<id>/visita/` | Solo para Valera (POST) |
| Alertas | `/alertas/` | Vencidos + por vencer |
| Importar | CLI: `manage.py importar_excel <archivo>` |

---

## Decisiones de Diseño

1. **Sin HTMX en MVP** — filtros y búsqueda via query params GET estándar
2. **Valera sin módulo de asistencia** — recepcionista marca visita con botón en perfil
3. **Precio sugerido por plan** — editable al momento de pago (para descuentos)
4. **Roles excluidos del MVP** — admin Django nativo para control de acceso si se necesita
5. **Importación Excel** — management command CLI, no UI
