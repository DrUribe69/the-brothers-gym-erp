# Tarifas Dinámicas Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Permitir gestionar tarifas, precios, duraciones y visitas desde el panel de administración de Django con sincronización viva.

**Architecture:** Se creará el modelo `Tarifa` con sincronización/auto-población en `models.py`, preservando compatibilidad relacional mediante códigos de string en las membresías históricas.

**Tech Stack:** Django 6.0, Python, SQLite

---

### Task 1: Modelo Tarifa y Helpers de Sincronización

**Files:**
- Modify: `gym/models.py`
- Modify: `gym/tests.py`

**Step 1: Write the failing test**

```python
# Añadir a gym/tests.py
from gym.models import Tarifa, get_plan_choices, get_plan_precios, get_plan_duracion

class TarifasDinamicasTest(TestCase):
    def test_autopoblacion_tarifas(self):
        # Al consultar get_plan_choices en base vacía, auto-pobla los 7 iniciales
        choices = get_plan_choices()
        self.assertEqual(Tarifa.objects.count(), 7)
        self.assertTrue(any(c[0] == 'VALERA_15' for c in choices))
```

**Step 2: Run test to verify it fails**

Run: `python manage.py test gym.tests.TarifasDinamicasTest`
Expected: FAIL con `ImportError` o `NameError` indicando que `Tarifa` no está definido.

**Step 3: Write minimal implementation**

Implementar la clase `Tarifa` y las funciones de caché/auto-población en `gym/models.py`. Generar la migración con `python manage.py makemigrations gym` y aplicarla con `python manage.py migrate`.

**Step 4: Run test to verify it passes**

Run: `python manage.py test gym.tests.TarifasDinamicasTest`
Expected: PASS

**Step 5: Commit**

```bash
git add gym/models.py gym/tests.py gym/migrations/
git commit -m "feat: implementar modelo Tarifa y auto-poblacion"
```

---

### Task 2: Registro en el Admin y Actualización de Formularios/Vistas

**Files:**
- Modify: `gym/admin.py`
- Modify: `gym/forms.py`
- Modify: `gym/views.py`

**Step 1: Write the failing test**

```python
    def test_renovacion_form_dinamico(self):
        # Desactivar una tarifa y verificar que no aparece en el ChoiceField
        get_plan_choices() # Asegurar poblacion
        t = Tarifa.objects.get(codigo='ZUMBA')
        t.activo = False
        t.save()
        from gym.forms import RenovacionForm
        form = RenovacionForm()
        choices = dict(form.fields['tipo_plan'].choices)
        self.assertNotIn('ZUMBA', choices)
```

**Step 2: Run test to verify it fails**

Run: `python manage.py test gym.tests.TarifasDinamicasTest.test_renovacion_form_dinamico`
Expected: FAIL porque `RenovacionForm` sigue usando la constante estática de nivel de módulo.

**Step 3: Write minimal implementation**

Registrar `TarifaAdmin` en `gym/admin.py`. Actualizar `RenovacionForm.__init__` en `gym/forms.py` y el paso de contextos de precios/duraciones dinámicas en `gym/views.py`.

**Step 4: Run test to verify it passes**

Run: `python manage.py test gym`
Expected: PASS

**Step 5: Commit**

```bash
git add gym/admin.py gym/forms.py gym/views.py gym/tests.py
git commit -m "feat: integrar tarifas dinamicas en admin, formularios y vistas"
```
