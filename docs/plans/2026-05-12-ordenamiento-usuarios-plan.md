# Ordenamiento Dinámico de Usuarios Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Implementar un ordenamiento por defecto mostrando los usuarios más recientes primero en el directorio, con la opción en la UI de alternar a orden alfabético.

**Architecture:** Se captura el parámetro `orden` en la vista `lista_usuarios` aplicando `.order_by('-id')` o `.order_by('nombre')` sin alterar el orden global del modelo `UsuarioGym`, agregando el menú desplegable correspondiente en la plantilla de filtros.

**Tech Stack:** Django, Python, HTML5, Tailwind CSS

---

### Task 1: Lógica de Vista y Pruebas Unitarias (TDD)

**Files:**
- Modify: `gym/tests.py:95`
- Modify: `gym/views.py:79-108`

**Step 1: Write the failing test**

Añadir al final de `gym/tests.py`:

```python
class OrdenamientoUsuariosTest(TestCase):
    def setUp(self):
        self.client = Client()
        from django.contrib.auth.models import User
        self.user = User.objects.create_superuser('admin_orden', 'admin@orden.com', 'pass')
        self.client.login(username='admin_orden', password='pass')
        
        # Usuario más antiguo (id menor)
        self.u1 = UsuarioGym.objects.create(
            nombre="Alberto", cedula="999001", celular="300", edad=25, peso=70, altura=1.75, genero="M"
        )
        # Usuario más reciente (id mayor)
        self.u2 = UsuarioGym.objects.create(
            nombre="Zack", cedula="999002", celular="300", edad=25, peso=70, altura=1.75, genero="M"
        )

    def test_orden_reciente_por_defecto(self):
        response = self.client.get(reverse('lista_usuarios'))
        self.assertEqual(response.status_code, 200)
        usuarios = response.context['usuarios']
        # Por defecto debe ser el más reciente primero (Zack, luego Alberto)
        self.assertEqual(usuarios[0], self.u2)
        self.assertEqual(usuarios[1], self.u1)

    def test_orden_alfabetico(self):
        response = self.client.get(reverse('lista_usuarios') + '?orden=alfabeto')
        self.assertEqual(response.status_code, 200)
        usuarios = response.context['usuarios']
        # Por alfabeto debe ser Alberto, luego Zack
        self.assertEqual(usuarios[0], self.u1)
        self.assertEqual(usuarios[1], self.u2)
```

**Step 2: Run test to verify it fails**

Run: `python manage.py test gym.tests.OrdenamientoUsuariosTest`
Expected: FAIL (fallará `test_orden_reciente_por_defecto` porque el orden por defecto actual del modelo es alfabético, devolviendo a Alberto primero)

**Step 3: Write minimal implementation**

Modificar la vista `lista_usuarios` en `gym/views.py`:

```python
@login_required
def lista_usuarios(request):
    qs = UsuarioGym.objects.prefetch_related('membresias').all()

    q       = request.GET.get('q', '').strip()
    estado  = request.GET.get('estado', '')
    genero  = request.GET.get('genero', '')
    orden   = request.GET.get('orden', 'reciente')

    if q:
        from django.db.models import Q
        qs = qs.filter(Q(nombre__icontains=q) | Q(cedula__icontains=q))
    if genero:
        qs = qs.filter(genero=genero)

    if orden == 'alfabeto':
        qs = qs.order_by('nombre')
    else:
        qs = qs.order_by('-id')

    # Filtro por estado requiere evaluación en Python (property calculada)
    usuarios = list(qs)
    if estado:
        usuarios = [u for u in usuarios if u.estado_membresia == estado]

    # Añadir badge class a cada usuario
    for u in usuarios:
        u.badge_class = _get_estado_badge(u.estado_membresia)

    return render(request, 'gym/usuarios/lista.html', {
        'usuarios': usuarios,
        'q': q,
        'estado': estado,
        'genero': genero,
        'orden': orden,
        'total': len(usuarios),
    })
```

**Step 4: Run test to verify it passes**

Run: `python manage.py test gym.tests.OrdenamientoUsuariosTest`
Expected: OK (Pasan las dos pruebas exitosamente)

**Step 5: Commit**

```bash
git add gym/tests.py gym/views.py
git commit -m "feat: implementar ordenamiento dinámico por fecha y alfabeto en la vista de usuarios"
```

---

### Task 2: Interfaz de Usuario (Plantilla)

**Files:**
- Modify: `templates/gym/usuarios/lista.html:36-45`

**Step 1: Implementar control UI**

Añadir el selector desplegable `orden` justo antes de los botones de acción en `templates/gym/usuarios/lista.html`:

```html
    <div class="w-40">
      <label class="form-label">Ordenar por</label>
      <select name="orden" class="form-select">
        <option value="reciente" {% if orden == 'reciente' or not orden %}selected{% endif %}>📅 Más recientes</option>
        <option value="alfabeto" {% if orden == 'alfabeto' %}selected{% endif %}>🔤 Alfabético (A-Z)</option>
      </select>
    </div>
```

**Step 2: Verificar renderizado de la plantilla**

Run: `python manage.py test gym.tests.OrdenamientoUsuariosTest`
Expected: OK (Asegura que las etiquetas del template estén balanceadas y sin errores de parseo)

**Step 3: Commit**

```bash
git add templates/gym/usuarios/lista.html
git commit -m "feat: añadir selector de ordenamiento en la interfaz del directorio de usuarios"
```
