# Cumpleaños y Alertas Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Implementar fecha de nacimiento en usuarios y crear sección de cumpleaños en el Centro de Alertas.

**Architecture:** Modificaremos el modelo `UsuarioGym` para reemplazar `edad` con `fecha_nacimiento`, usaremos una migración de datos para preservar las edades actuales, actualizaremos los templates de creación/edición, y añadiremos una pestaña en `alertas.html` filtrando los usuarios que cumplen años hoy, junto con un botón de WhatsApp preconfigurado con una nueva `PlantillaWA`.

**Tech Stack:** Django, Python, HTML/JS.

---

### Task 1: Modificar Modelos y Crear Migraciones

**Files:**
- Modify: `gym/models.py`
- Create: Migraciones de Django

**Step 1: Write the failing test**
```python
# test_models.py (o tests.py)
from django.test import TestCase
from datetime import date, timedelta
from gym.models import UsuarioGym

class UsuarioCumpleanosTest(TestCase):
    def test_edad_property(self):
        hace_20_anios = date.today() - timedelta(days=20*365)
        usuario = UsuarioGym.objects.create(
            nombre="Test", cedula="123", celular="123", peso=70, altura=1.70, genero='M',
            fecha_nacimiento=hace_20_anios
        )
        self.assertEqual(usuario.edad, 20)
```

**Step 2: Run test to verify it fails**
Run: `python manage.py test gym.tests.UsuarioCumpleanosTest`
Expected: FAIL porque `fecha_nacimiento` no existe en `UsuarioGym`.

**Step 3: Write minimal implementation**
En `gym/models.py`:
1. Quitar `edad = models.PositiveIntegerField(verbose_name='Edad')`.
2. Añadir `fecha_nacimiento = models.DateField(verbose_name='Fecha de nacimiento', null=True, blank=True)`.
3. Añadir property `edad`:
```python
    @property
    def edad(self):
        if not self.fecha_nacimiento:
            return 0
        hoy = date.today()
        return hoy.year - self.fecha_nacimiento.year - ((hoy.month, hoy.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day))
```
4. En `PlantillaWA.TIPO_CHOICES` agregar `('cumpleanos', 'Felicitación de Cumpleaños')`.
5. En `PLANTILLAS_WA_DEFAULT` agregar `'cumpleanos': "¡Hola {nombre}! 🎉 Desde The Brother's Gym..."`.

**Step 4: Generar migraciones y crear Data Migration**
Run: `python manage.py makemigrations gym`
Luego, crear una migración de datos vacía:
Run: `python manage.py makemigrations --empty gym`
Editar el archivo de migración generado para que itere sobre `UsuarioGym` e infiera `fecha_nacimiento = date(hoy.year - edad, 1, 1)`.

**Step 5: Run test to verify it passes**
Run: `python manage.py migrate` y `python manage.py test gym.tests.UsuarioCumpleanosTest`
Expected: PASS

**Step 6: Commit**
```bash
git add gym/models.py gym/migrations/ gym/tests.py
git commit -m "feat: add fecha_nacimiento to UsuarioGym and create data migration"
```

---

### Task 2: Actualizar Formularios de Usuario

**Files:**
- Modify: `templates/gym/usuarios/nuevo_usuario.html` (y cualquier template de edición de usuario si existe separado)
- Modify: `gym/views.py` (si la creación es manual en la vista)

**Step 1: Write the implementation (Templates/Views)**
En `templates/gym/usuarios/nuevo_usuario.html` (y edición), reemplazar el input numérico de `edad` por:
```html
<label class="block text-sm font-medium text-gray-700 mb-2">Fecha de Nacimiento *</label>
<input type="date" name="fecha_nacimiento" required class="w-full input-field"
       {% if usuario and usuario.fecha_nacimiento %}value="{{ usuario.fecha_nacimiento|date:'Y-m-d' }}"{% endif %}>
```
En `gym/views.py` (vistas `nuevo_usuario`, `editar_usuario`), asegurarse de que se lee `request.POST['fecha_nacimiento']` en lugar de `edad`.

**Step 2: Run server and test manually**
Run: `python manage.py runserver 8001`
Test: Crear un usuario nuevo y verificar que se guarda la fecha correctamente.

**Step 3: Commit**
```bash
git add templates/gym/usuarios/nuevo_usuario.html gym/views.py
git commit -m "feat: use date input for fecha_nacimiento in user forms"
```

---

### Task 3: Centro de Alertas - Cumpleaños

**Files:**
- Modify: `gym/views.py` (vista `alertas`)
- Modify: `templates/gym/alertas.html`

**Step 1: Write the minimal implementation**
En `gym/views.py` (vista `alertas`):
```python
    hoy = date.today()
    cumpleanos_hoy = UsuarioGym.objects.filter(fecha_nacimiento__month=hoy.month, fecha_nacimiento__day=hoy.day)
    # Pasar al contexto
    context = {
        ...
        'cumpleanos_hoy': cumpleanos_hoy,
    }
```
En `templates/gym/alertas.html`:
Crear una tarjeta "🎂 Cumpleaños de Hoy" al principio de la página. Recorrer `cumpleanos_hoy` y generar el botón de WhatsApp invocando la plantilla `cumpleanos`.

**Step 2: Run server and test manually**
Run: `python manage.py runserver 8001`
Test: Ver el centro de alertas con usuarios que cumplan hoy.

**Step 3: Commit**
```bash
git add gym/views.py templates/gym/alertas.html
git commit -m "feat: add today's birthdays to alert center"
```
