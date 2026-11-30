# Seguridad de Eliminación y Auditoría Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Implement a security password for deleting users and register critical application events in Django's built-in Admin Recent Actions log.

**Architecture:** Create a singleton configuration model for the security password, update the deletion view to require it, add a password input to the frontend deletion modal, and write a utility to write LogEntry records to Django's built-in log on critical events.

**Tech Stack:** Django, SQLite

---

### Task 1: Create ConfiguracionGym Model
Add the `ConfiguracionGym` model to store the deletion PIN/password, and a helper to fetch it.

**Files:**
- Modify: `gym/models.py`

**Step 1: Write the failing test**
In `gym/tests.py`, add a test to verify `get_clave_eliminacion()` returns the default "1234".
```python
class SecurityConfigTest(TestCase):
    def test_default_clave_eliminacion(self):
        from gym.models import get_clave_eliminacion
        self.assertEqual(get_clave_eliminacion(), "1234")
```

**Step 2: Run test to verify it fails**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.SecurityConfigTest`
Expected: FAIL (ImportError or AttributeError because get_clave_eliminacion doesn't exist)

**Step 3: Write minimal implementation**
In `gym/models.py`, define the model and the `get_clave_eliminacion` helper:
```python
class ConfiguracionGym(models.Model):
    clave_eliminacion = models.CharField(
        max_length=100,
        default="1234",
        verbose_name="Clave para eliminar usuarios",
        help_text="Clave requerida para confirmar la eliminación de un usuario desde la aplicación."
    )

    class Meta:
        verbose_name = "Configuración del Sistema"
        verbose_name_plural = "Configuraciones del Sistema"

    def __str__(self):
        return "Configuración General del Gym"


def get_clave_eliminacion():
    config = ConfiguracionGym.objects.first()
    if not config:
        config = ConfiguracionGym.objects.create(clave_eliminacion="1234")
    return config.clave_eliminacion
```

**Step 4: Run test to verify it passes**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.SecurityConfigTest`
Expected: PASS

**Step 5: Commit**
```bash
git add gym/models.py gym/tests.py
git commit -m "feat: add ConfiguracionGym model and test"
```

---

### Task 2: Register ConfiguracionGym in Django Admin
Register `ConfiguracionGym` in `gym/admin.py` limiting it to a singleton.

**Files:**
- Modify: `gym/admin.py`

**Step 1: Write the failing test**
In `gym/tests.py`, verify `ConfiguracionGym` is registered in `admin.site`.
```python
    def test_configuracion_registered_in_admin(self):
        from django.contrib import admin
        from gym.models import ConfiguracionGym
        self.assertIn(ConfiguracionGym, admin.site._registry)
```

**Step 2: Run test to verify it fails**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.SecurityConfigTest`
Expected: FAIL (AssertionError: ConfiguracionGym not in registry)

**Step 3: Write minimal implementation**
In `gym/admin.py`, register the model:
```python
from .models import UsuarioGym, Membresia, Renovacion, Tarifa, PlantillaWA, ConfiguracionGym

@admin.register(ConfiguracionGym)
class ConfiguracionGymAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not ConfiguracionGym.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
```

**Step 4: Run test to verify it passes**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.SecurityConfigTest`
Expected: PASS

**Step 5: Commit**
```bash
git add gym/admin.py gym/tests.py
git commit -m "feat: register ConfiguracionGym in admin"
```

---

### Task 3: Create Logging Utility
Create a helper function to log custom actions into `LogEntry`.

**Files:**
- Create: `gym/utils.py`

**Step 1: Write the failing test**
In `gym/tests.py`, write a test that creates a user, logs a custom action, and checks `LogEntry.objects.count()`.
```python
class LoggingUtilityTest(TestCase):
    def test_log_action(self):
        from django.contrib.admin.models import LogEntry, ADDITION
        from django.contrib.auth.models import User
        from gym.models import UsuarioGym
        from gym.utils import registrar_accion_admin

        user = User.objects.create_user('testuser', 'test@example.com', 'password')
        usuario = UsuarioGym.objects.create(
            nombre="Pedro", cedula="111", celular="111", edad=20, peso=70, altura=1.70, genero="M"
        )
        registrar_accion_admin(user, usuario, ADDITION, "Creado de prueba")
        self.assertEqual(LogEntry.objects.count(), 1)
```

**Step 2: Run test to verify it fails**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.LoggingUtilityTest`
Expected: FAIL (ModuleNotFoundError or AttributeError)

**Step 3: Write minimal implementation**
Create `gym/utils.py` with:
```python
from django.contrib.admin.models import LogEntry
from django.contrib.contenttypes.models import ContentType

def registrar_accion_admin(user, instance, flag, mensaje=""):
    try:
        LogEntry.objects.log_action(
            user_id=user.id,
            content_type_id=ContentType.objects.get_for_model(instance).pk,
            object_id=instance.pk,
            object_repr=str(instance),
            action_flag=flag,
            change_message=mensaje
        )
    except Exception:
        pass
```

**Step 4: Run test to verify it passes**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.LoggingUtilityTest`
Expected: PASS

**Step 5: Commit**
```bash
git add gym/utils.py gym/tests.py
git commit -m "feat: add admin logging utility and test"
```

---

### Task 4: Implement Delete Security Prompt (Frontend)
Update the HTML template to add a password confirmation field inside the modal.

**Files:**
- Modify: `templates/base.html`

**Step 1: Add input field to the delete modal**
In `templates/base.html`, find the `<form id="deleteForm" method="post">` and add the password confirmation field:
```html
      <form id="deleteForm" method="post">
        {% csrf_token %}
        <div class="mb-4 text-left">
          <label for="password_confirm" class="block text-sm font-medium text-gray-700 mb-1">Clave de Seguridad:</label>
          <input type="password" id="password_confirm" name="password_confirm" class="w-full px-3 py-2 border border-gray-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent transition-all duration-200" placeholder="Introduce la clave de autorización" required>
        </div>
        <div class="flex gap-3">
          <button type="button" onclick="closeDeleteModal()" class="flex-1 btn-secondary justify-center">Cancelar</button>
          <button type="submit" class="flex-1 btn-danger justify-center">Eliminar</button>
        </div>
      </form>
```
Also update `closeDeleteModal` JS function to clear this input so it starts fresh next time:
```javascript
    function closeDeleteModal() {
      document.getElementById('password_confirm').value = '';
      document.getElementById('deleteModal').classList.add('hidden');
    }
```

**Step 2: Commit**
```bash
git add templates/base.html
git commit -m "fe: add security password input to deletion modal"
```

---

### Task 5: Implement Deletion Validation and Logging in Views
Update `views.py` views to validate deletion PIN and log actions.

**Files:**
- Modify: `gym/views.py`

**Step 1: Write the failing test**
In `gym/tests.py`, verify that deleting a user requires the correct key, fails with an incorrect key, and logs the action on success.
```python
class DeletionSecurityTest(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_superuser('admin_sec', 'admin@sec.com', 'pass')
        self.client.login(username='admin_sec', password='pass')
        self.usuario = UsuarioGym.objects.create(
            nombre="Eliminar Me", cedula="8888", celular="123", edad=30, peso=80, altura=1.80, genero="M"
        )
        self.url = reverse('eliminar_usuario', args=[self.usuario.pk])

    def test_delete_fails_with_incorrect_key(self):
        response = self.client.post(self.url, {'password_confirm': 'wrong'})
        self.assertEqual(UsuarioGym.objects.filter(pk=self.usuario.pk).count(), 1)

    def test_delete_succeeds_with_correct_key(self):
        from django.contrib.admin.models import LogEntry, DELETION
        response = self.client.post(self.url, {'password_confirm': '1234'})
        self.assertEqual(UsuarioGym.objects.filter(pk=self.usuario.pk).count(), 0)
        # Check LogEntry was created
        log = LogEntry.objects.filter(action_flag=DELETION).first()
        self.assertIsNotNone(log)
        self.assertIn("Eliminar Me", log.object_repr)
```

**Step 2: Run test to verify it fails**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.DeletionSecurityTest`
Expected: FAIL (AssertionError: 1 != 0 - since it deleted without validating password)

**Step 3: Write minimal implementation**
In `gym/views.py`, modify `eliminar_usuario` to load and check the PIN, and log the deletion:
```python
@login_required
def eliminar_usuario(request, pk):
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para eliminar usuarios.')
        return redirect('lista_usuarios')
    usuario = get_object_or_404(UsuarioGym, pk=pk)
    if request.method == 'POST':
        clave_ingresada = request.POST.get('password_confirm', '').strip()
        from .models import get_clave_eliminacion
        if clave_ingresada != get_clave_eliminacion():
            messages.error(request, 'La clave de seguridad es incorrecta. No se pudo eliminar el usuario.')
            return redirect('detalle_usuario', pk=pk)

        nombre = usuario.nombre
        # Registrar acción antes de eliminar
        from django.contrib.admin.models import DELETION
        from .utils import registrar_accion_admin
        registrar_accion_admin(request.user, usuario, DELETION, f"Usuario eliminado desde la app. Nombre: {nombre}, Cédula: {usuario.cedula}")

        usuario.delete()
        messages.success(request, f'Usuario {nombre} eliminado.')
        return redirect('lista_usuarios')
    return redirect('detalle_usuario', pk=pk)
```

**Step 4: Run test to verify it passes**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.DeletionSecurityTest`
Expected: PASS

**Step 5: Commit**
```bash
git add gym/views.py gym/tests.py
git commit -m "feat: enforce deletion password check and log deletions"
```

---

### Task 6: Audit Log Integration in Other Views
Integrate `registrar_accion_admin` in creations, edits, renewals, box actions, and expenses.

**Files:**
- Modify: `gym/views.py`

**Step 1: Write the failing test**
In `gym/tests.py`, write a test that executes user creation, edit, and renewal through the client and checks that corresponding `LogEntry` records are generated.
```python
class AuditLogsIntegrationTest(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_superuser('admin_audit', 'admin@audit.com', 'pass')
        self.client.login(username='admin_audit', password='pass')

    def test_create_and_edit_logs(self):
        from django.contrib.admin.models import LogEntry, ADDITION, CHANGE
        # Create
        self.client.post(reverse('crear_usuario'), {
            'nombre': 'Audit User', 'cedula': '777', 'celular': '777',
            'edad': 25, 'peso': 70, 'altura': 1.70, 'genero': 'M',
            'tipo_plan': 'MENSUALIDAD', 'valor_pagado': 70000, 'metodo_pago': 'EFECTIVO'
        })
        u = UsuarioGym.objects.get(cedula='777')
        
        # Check create logs
        logs = LogEntry.objects.filter(object_id=u.pk)
        self.assertTrue(logs.filter(action_flag=ADDITION).exists())
```

**Step 2: Run test to verify it fails**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.AuditLogsIntegrationTest`
Expected: FAIL (AssertionError: False is not True - no ADDITION log entry)

**Step 3: Write minimal implementation**
In `gym/views.py`:
- Import logging helper and admin flags:
  ```python
  from django.contrib.admin.models import ADDITION, CHANGE, DELETION
  from .utils import registrar_accion_admin
  ```
- Modify `crear_usuario` inside `if form.is_valid() and form_renovacion.is_valid():` to log the created user and the renewal:
  ```python
            usuario = form.save()
            registrar_accion_admin(request.user, usuario, ADDITION, "Usuario registrado desde la app.")
            # ... after creating renovacion:
            registrar_accion_admin(request.user, renovacion, ADDITION, f"Plan asignado: {plan}. Valor: {renovacion.valor_pagado}")
  ```
- Modify `editar_usuario` inside `if form.is_valid():` to log the edit:
  ```python
            form.save()
            registrar_accion_admin(request.user, usuario, CHANGE, "Datos del usuario editados desde la app.")
  ```
- Modify `renovar_membresia` inside `if form.is_valid():` to log the renewal:
  ```python
            # ... after creating renovacion:
            registrar_accion_admin(request.user, renovacion, ADDITION, f"Renovación de membresía. Plan: {plan}. Valor: {renovacion.valor_pagado}")
  ```
- Modify `registrar_visita` inside `if membresia:` to log the visit registration:
  ```python
            membresia.visitas_restantes -= 1
            membresia.save()
            registrar_accion_admin(request.user, membresia, CHANGE, f"Visita registrada. Visitas restantes: {membresia.visitas_restantes}")
  ```
- Modify `gestion_caja` inside box opening and expense creation:
  ```python
            # ... after creating caja_abierta:
            registrar_accion_admin(request.user, caja_abierta, ADDITION, f"Caja abierta con base: {base}")
            # ... after creating gasto:
            registrar_accion_admin(request.user, caja_abierta, CHANGE, f"Gasto registrado: {form_gasto.cleaned_data['descripcion']} por {form_gasto.cleaned_data['valor']}")
  ```
- Modify `cerrar_caja` inside POST handler:
  ```python
            # ... after closing caja_abierta:
            registrar_accion_admin(request.user, caja_abierta, CHANGE, f"Caja cerrada. Total acumulado: {caja_abierta.get_totales()['acumulado']}")
            # ... after creating nueva_caja:
            registrar_accion_admin(request.user, nueva_caja, ADDITION, f"Nueva caja abierta tras cierre con base: {monto_nuevo}")
  ```

**Step 4: Run test to verify it passes**
Run: `.\venv\Scripts\python.exe manage.py test gym.tests.AuditLogsIntegrationTest`
Expected: PASS

**Step 5: Commit**
```bash
git add gym/views.py gym/tests.py
git commit -m "feat: integrate admin audit logging in all critical views"
```

---

### Task 7: Database Migration
Generate and run migrations to create the `ConfiguracionGym` table.

**Step 1: Make Migrations**
Run: `.\venv\Scripts\python.exe manage.py makemigrations`
Expected: Create model ConfiguracionGym migration generated.

**Step 2: Apply Migrations**
Run: `.\venv\Scripts\python.exe manage.py migrate`
Expected: Migrations applied successfully.

**Step 3: Run all tests**
Run: `.\venv\Scripts\python.exe manage.py test`
Expected: All 15+ tests pass (OK)

**Step 4: Commit**
```bash
git add gym/migrations/
git commit -m "db: add migration for ConfiguracionGym"
```
