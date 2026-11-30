# Estadísticas Contraseña Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Restringir el acceso a la sección de estadísticas del gimnasio mediante una contraseña configurable por el administrador y guardada en base de datos. Si el usuario no tiene una sesión autorizada, se muestra una pantalla de acceso premium; de lo contrario, se renderizan los datos.

**Architecture:** Modificación de `ConfiguracionGym` para agregar el campo `clave_estadisticas`. Modificación de la vista `estadisticas_dashboard` en `gym/views.py` para bloquear y validar el acceso de sesión. Creación del template `gym/estadisticas_acceso.html` para la pantalla de desbloqueo.

**Tech Stack:** Django, HTML, CSS/Tailwind.

---

### Task 1: Modelo de Datos, Admin y Migraciones

**Files:**
- Modify: `gym/models.py:395-420`
- Modify: `gym/admin.py:4-10`
- Test: `gym/tests.py:138-148`

**Step 1: Write the failing tests**
Añadir las pruebas unitarias en `gym/tests.py`:
```python
class EstadisticasModelTest(TestCase):
    def test_default_clave_estadisticas(self):
        from gym.models import get_clave_estadisticas
        self.assertEqual(get_clave_estadisticas(), "5678")

    def test_configuracion_admin_exposes_clave_estadisticas(self):
        from django.contrib import admin
        from gym.models import ConfiguracionGym
        model_admin = admin.site._registry[ConfiguracionGym]
        self.assertIn('clave_estadisticas', model_admin.list_display)
```

**Step 2: Run tests to verify they fail**
Run: `python manage.py test gym.tests.SecurityConfigTest gym.tests.EstadisticasModelTest`
Expected: FAIL with AttributeError or ImportError.

**Step 3: Modify `gym/models.py` and `gym/admin.py`**
En `gym/models.py`, añadir el campo `clave_estadisticas` y actualizar el helper:
```python
class ConfiguracionGym(models.Model):
    clave_eliminacion = models.CharField(
        max_length=100,
        default="1234",
        verbose_name="Clave para eliminar usuarios",
        help_text="Clave requerida para confirmar la eliminación de un usuario desde la aplicación."
    )
    clave_estadisticas = models.CharField(
        max_length=100,
        default="5678",
        verbose_name="Clave para ver estadísticas",
        help_text="Clave requerida para acceder al panel de estadísticas del gimnasio."
    )

    class Meta:
        verbose_name = "Configuración del Sistema"
        verbose_name_plural = "Configuraciones del Sistema"

    def __str__(self):
        return "Configuración General del Gym"


def get_clave_eliminacion():
    config = ConfiguracionGym.objects.first()
    if not config:
        config = ConfiguracionGym.objects.create(clave_eliminacion="1234", clave_estadisticas="5678")
    return config.clave_eliminacion

def get_clave_estadisticas():
    config = ConfiguracionGym.objects.first()
    if not config:
        config = ConfiguracionGym.objects.create(clave_eliminacion="1234", clave_estadisticas="5678")
    return config.clave_estadisticas
```

En `gym/admin.py`:
```python
@admin.register(ConfiguracionGym)
class ConfiguracionGymAdmin(admin.ModelAdmin):
    list_display = ['clave_eliminacion', 'clave_estadisticas']
```

**Step 4: Run tests to verify they pass**
Run: `python manage.py test gym.tests.SecurityConfigTest gym.tests.EstadisticasModelTest`
Expected: PASS

**Step 5: Create and apply Django migrations**
Run:
`python manage.py makemigrations`
`python manage.py migrate`
Expected: Migración creada y aplicada correctamente.

**Step 6: Commit**
```bash
git add gym/models.py gym/admin.py gym/tests.py
git commit -m "feat: add clave_estadisticas field, helper and admin config"
```

---

### Task 2: Modificación de la Vista y Pruebas Unitarias de Seguridad

**Files:**
- Modify: `gym/views.py:691-700`
- Test: `gym/tests.py`

**Step 1: Write the failing view tests**
En `gym/tests.py`, añadir la clase `EstadisticasSeguridadTest`:
```python
class EstadisticasSeguridadTest(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_superuser('admin_est', 'admin@est.com', 'pass')
        self.client.login(username='admin_est', password='pass')
        self.url = reverse('estadisticas_dashboard')

    def test_unauthorized_get_renders_gate_page(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'gym/estadisticas_acceso.html')
        self.assertNotIn('kpis', response.context) # No debe calcular ni enviar datos

    def test_post_incorrect_password_shows_error(self):
        response = self.client.post(self.url, {'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'gym/estadisticas_acceso.html')
        self.assertIn('error', response.context)
        self.assertEqual(response.context['error'], 'Contraseña incorrecta. Inténtalo de nuevo.')

    def test_post_correct_password_authorizes_session(self):
        response = self.client.post(self.url, {'password': '5678'})
        self.assertRedirects(response, self.url)
        
        # Siguiente GET debe renderizar el dashboard real
        response_get = self.client.get(self.url)
        self.assertEqual(response_get.status_code, 200)
        self.assertTemplateUsed(response_get, 'gym/estadisticas.html')
        self.assertIn('kpis', response_get.context)
```

**Step 2: Run tests to verify they fail**
Run: `python manage.py test gym.tests.EstadisticasSeguridadTest`
Expected: FAIL (no se usa la plantilla `estadisticas_acceso.html` y no restringe la información).

**Step 3: Modify `gym/views.py`**
Actualizar la función `estadisticas_dashboard` en `gym/views.py`:
```python
@login_required
def estadisticas_dashboard(request):
    # Verificar si está autorizado en sesión
    if not request.session.get('estadisticas_autorizado'):
        if request.method == 'POST':
            password_ingresado = request.POST.get('password', '').strip()
            from .models import get_clave_estadisticas
            if password_ingresado == get_clave_estadisticas():
                request.session['estadisticas_autorizado'] = True
                return redirect('estadisticas_dashboard')
            else:
                return render(request, 'gym/estadisticas_acceso.html', {
                    'error': 'Contraseña incorrecta. Inténtalo de nuevo.'
                })
        else:
            return render(request, 'gym/estadisticas_acceso.html')

    # Continuar con el flujo normal de estadísticas...
    from django.db.models import Sum, Count, Max
    # (resto del código existente)
```

**Step 4: Run tests to verify they pass**
Run: `python manage.py test gym.tests.EstadisticasSeguridadTest`
Expected: PASS

**Step 5: Commit**
```bash
git add gym/views.py gym/tests.py
git commit -m "feat: implement statistics view password authorization and tests"
```

---

### Task 3: Crear Plantilla de Acceso Premium

**Files:**
- Create: `templates/gym/estadisticas_acceso.html`

**Step 1: Crear el archivo y aplicar el diseño**
Crear `templates/gym/estadisticas_acceso.html` con un modal de acceso premium:
```html
{% extends 'base.html' %}
{% load static %}

{% block title %}Acceso Restringido — Estadísticas{% endblock %}
{% block page_title %}🔒 Acceso Restringido{% endblock %}
{% block page_subtitle %}Se requiere autorización para ver el panel financiero y de rendimiento.{% endblock %}

{% block content %}
<div class="flex items-center justify-center min-h-[60vh] px-4">
    <div class="w-full max-w-md bg-white rounded-2xl p-8 border border-gray-200/80 shadow-2xl transition-all duration-300 transform hover:-translate-y-1">
        <div class="text-center mb-6">
            <div class="text-6xl mb-4 animate-bounce">🔑</div>
            <h3 class="text-xl font-bold text-gray-900">Verificar Identidad</h3>
            <p class="text-sm text-gray-500 mt-2">
                Introduce la contraseña de estadísticas para visualizar la información confidencial de rendimiento e ingresos.
            </p>
        </div>
        
        <form method="post" action="{% url 'estadisticas_dashboard' %}">
            {% csrf_token %}
            {% if error %}
            <div class="flex items-center gap-3 px-4 py-3 rounded-xl mb-4 text-sm font-medium bg-red-50 text-red-700 border border-red-200 animate-pulse">
                <span>⚠️</span>
                {{ error }}
            </div>
            {% endif %}
            
            <div class="mb-6">
                <label for="password" class="block text-sm font-medium text-gray-700 mb-2">Contraseña de Estadísticas:</label>
                <input type="password" id="password" name="password" 
                       class="form-input text-center text-lg tracking-widest font-mono focus:border-brand-500 focus:ring-2 focus:ring-brand-500" 
                       placeholder="••••" required autofocus>
            </div>
            
            <button type="submit" class="btn-primary w-full justify-center text-base py-3 font-bold">
                Desbloquear Panel 🔓
            </button>
        </form>
    </div>
</div>
{% endblock %}
```

**Step 2: Verificar la renderización**
Ejecutar todos los tests para confirmar que todo funciona correctamente:
Run: `python manage.py test`
Expected: Todos los tests del proyecto pasan (incluyendo los nuevos).

**Step 3: Commit**
```bash
git add templates/gym/estadisticas_acceso.html
git commit -m "style: create premium password gate page for statistics"
```
