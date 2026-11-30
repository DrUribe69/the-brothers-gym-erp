# Notas y Recordatorios Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Add a persistent, visually alert-driven notes widget to the cashier dashboard using AJAX for zero page reloads.

**Architecture:** A new Django model `NotaRecordatorio`. Backend JSON endpoints for Create/Update/Delete. Vanilla JS Fetch API on the frontend within the existing Tailwind dashboard.

**Tech Stack:** Django (Backend), Vanilla JavaScript (AJAX), TailwindCSS (UI).

---

### Task 1: Create the Data Model

**Files:**
- Modify: `gym/models.py`

**Step 1: Write the implementation**
Append the model to the end of `gym/models.py`.

```python
class NotaRecordatorio(models.Model):
    texto = models.TextField(verbose_name='Texto de la nota')
    fecha_accion = models.DateField(null=True, blank=True, verbose_name='Fecha de acción')
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Nota/Recordatorio'
        verbose_name_plural = 'Notas y Recordatorios'
        ordering = ['fecha_accion']

    def __str__(self):
        return f"{self.texto[:20]}... ({self.fecha_accion})"
```

**Step 2: Commit**
```bash
git add gym/models.py
git commit -m "feat: add NotaRecordatorio model"
```

### Task 2: Database Migration

**Step 1: Make Migrations**
Run: `python manage.py makemigrations gym`
Expected: "Migrations for 'gym': ... Create model NotaRecordatorio"

**Step 2: Migrate**
Run: `python manage.py migrate`
Expected: "Applying gym.XXXX... OK"

**Step 3: Commit**
```bash
git add gym/migrations/
git commit -m "chore: apply migrations for NotaRecordatorio"
```

### Task 3: Backend JSON Views

**Files:**
- Modify: `gym/views.py`

**Step 1: Write the endpoints**
Add these JSON endpoints at the end of the file.

```python
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_http_methods
import json
from .models import NotaRecordatorio

@login_required
@require_POST
def crear_nota(request):
    try:
        data = json.loads(request.body)
        nota = NotaRecordatorio.objects.create(
            texto=data.get('texto', ''),
            fecha_accion=data.get('fecha_accion') or None
        )
        return JsonResponse({'status': 'ok', 'id': nota.id})
    except Exception as e:
        return JsonResponse({'status': 'error', 'msg': str(e)}, status=400)

@login_required
@require_POST
def eliminar_nota(request, nota_id):
    try:
        nota = NotaRecordatorio.objects.get(id=nota_id)
        nota.delete()
        return JsonResponse({'status': 'ok'})
    except NotaRecordatorio.DoesNotExist:
        return JsonResponse({'status': 'error', 'msg': 'No existe'}, status=404)

@login_required
@require_POST
def editar_nota(request, nota_id):
    try:
        nota = NotaRecordatorio.objects.get(id=nota_id)
        data = json.loads(request.body)
        nota.texto = data.get('texto', nota.texto)
        nota.fecha_accion = data.get('fecha_accion') or None
        nota.save()
        return JsonResponse({'status': 'ok'})
    except NotaRecordatorio.DoesNotExist:
        return JsonResponse({'status': 'error', 'msg': 'No existe'}, status=404)
```

**Step 2: Commit**
```bash
git add gym/views.py
git commit -m "feat: add JSON views for notes CRUD"
```

### Task 4: URL Routing

**Files:**
- Modify: `gym/urls.py`

**Step 1: Write the URL patterns**
Append to `urlpatterns` inside `gym/urls.py`:

```python
    path('notas/crear/', views.crear_nota, name='crear_nota'),
    path('notas/eliminar/<int:nota_id>/', views.eliminar_nota, name='eliminar_nota'),
    path('notas/editar/<int:nota_id>/', views.editar_nota, name='editar_nota'),
```

**Step 2: Commit**
```bash
git add gym/urls.py
git commit -m "feat: add urls for notes"
```

### Task 5: Inject Notes into Dashboard Context

**Files:**
- Modify: `gym/views.py` (specifically `caja_dashboard` view)

**Step 1: Write Context Injection**
Find `def caja_dashboard(request):`. Inside it, query all notes and pass them to the template context.

```python
    notas_activas = NotaRecordatorio.objects.all().order_by('fecha_accion')
    
    context = {
        # existing context...
        'notas': notas_activas,
        'hoy': timezone.now().date(), # make sure from django.utils import timezone
    }
```

**Step 2: Commit**
```bash
git add gym/views.py
git commit -m "feat: inject notes into caja dashboard context"
```

### Task 6: Frontend UI & Javascript

**Files:**
- Modify: `templates/gym/caja/dashboard.html`

**Step 1: Add HTML Structure**
Add a grid column/panel for the notes in the dashboard layout.
Include a loop `{% for nota in notas %}`. Use conditional Tailwind classes to highlight if `nota.fecha_accion <= hoy`.

**Step 2: Add Add/Edit Modal**
Create a hidden Tailwind modal (`div id="notaModal"`) with a form for `texto` and `fecha_accion`.

**Step 3: Add Javascript AJAX**
Write the `fetch` functions `saveNota()`, `deleteNota()`, `openModal()`. Upon success, use `window.location.reload()` or a DOM update. (For simplicity and exact sync, a lightweight `window.location.reload()` is acceptable if DOM manipulation is too complex, but DOM is preferred).

**Step 4: Commit**
```bash
git add templates/gym/caja/dashboard.html
git commit -m "feat: add notes UI and interactions to dashboard"
```
