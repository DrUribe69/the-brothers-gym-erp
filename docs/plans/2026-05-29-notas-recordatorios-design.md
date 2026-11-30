# Notas y Recordatorios Design

## Overview
A new widget integrated directly into the main cashier Dashboard (`caja/dashboard.html`) to manage notes and reminders. This solves the problem of gym administrators needing a quick, on-hand tool to remember operational tasks (e.g. calling maintenance, collecting payments) with specific action dates.

## Architecture & Data Flow
- **Data Model**: `NotaRecordatorio` in `gym.models`.
  - `texto` (TextField)
  - `fecha_accion` (DateField)
  - `fecha_creacion` (DateTimeField, auto_now_add=True)
- **View Layer**: 
  - Initial load context passed via `caja_dashboard` view.
  - CRUD operations handled via lightweight AJAX JSON endpoints (`/notas/crear/`, `/notas/editar/<id>/`, `/notas/eliminar/<id>/`).
- **Frontend**: 
  - Rendered with TailwindCSS matching the existing glass-panel aesthetic.
  - Javascript Fetch API handles background requests to ensure zero page reloads for note operations.

## UI / UX
- **Widget Placement**: Integrated into the main dashboard grid.
- **Sorting**: Ascending by `fecha_accion` so the most urgent items appear at the top.
- **Visual Cues**: 
  - Overdue / Due Today (<= today): Red alert styling (red borders, subtle red background, ⚠️ icon).
  - Future Notes (> today): Standard styling (blue/gray, 🕒 icon).
- **Interactions**:
  - Tailwind Modals for Add/Edit actions.
  - Confirm dialog for deletions to prevent accidental loss.

## Security
- Endpoints protected by `@login_required`.
- CSRF tokens included in all Fetch requests.
