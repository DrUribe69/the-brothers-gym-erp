# Gestión de Caja del Día Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Implement a daily cash register module to open/close shifts, log expenses, and auto-sync membership payments into a unified ledger.

**Architecture:** Create `CajaDiaria` and `MovimientoCaja` models. Update the `Renovacion` creation flow to validate against an open `CajaDiaria` and automatically generate an `INGRESO` movement. Create views and a premium Tailwind CSS UI for managing the register.

**Tech Stack:** Django, SQLite, Tailwind CSS.

---

### Task 1: Create Models and Run Migrations

**Files:**
- Modify: `gym/models.py`
- Modify: `gym/tests.py`

**Step 1: Write the failing test**

```python
# En gym/tests.py
from django.test import TestCase
from gym.models import UsuarioGym, CajaDiaria, MovimientoCaja
from decimal import Decimal

class CajaModelsTest(TestCase):
    def test_crear_caja_y_movimiento(self):
        caja = CajaDiaria.objects.create(monto_base=Decimal('100000'), estado='ABIERTA')
        movimiento = MovimientoCaja.objects.create(
            caja=caja, tipo='BASE', descripcion='Apertura',
            valor=Decimal('100000'), metodo_pago='N/A'
        )
        self.assertEqual(CajaDiaria.objects.count(), 1)
        self.assertEqual(MovimientoCaja.objects.count(), 1)
```

**Step 2: Run test to verify it fails**

Run: `python manage.py test gym.tests.CajaModelsTest -v 2`
Expected: FAIL with "ImportError: cannot import name 'CajaDiaria'"

**Step 3: Write minimal implementation**

```python
# Al final de gym/models.py
class CajaDiaria(models.Model):
    ESTADO_CHOICES = [('ABIERTA', 'Abierta'), ('CERRADA', 'Cerrada')]
    fecha_apertura = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de apertura')
    fecha_cierre = models.DateTimeField(null=True, blank=True, verbose_name='Fecha de cierre')
    monto_base = models.DecimalField(max_digits=10, decimal_places=0, verbose_name='Monto base')
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='ABIERTA', verbose_name='Estado')

    class Meta:
        verbose_name = 'Caja Diaria'
        verbose_name_plural = 'Cajas Diarias'
        ordering = ['-fecha_apertura']

class MovimientoCaja(models.Model):
    TIPO_CHOICES = [('BASE', 'Base Inicial'), ('INGRESO', 'Ingreso'), ('GASTO', 'Gasto')]
    METODO_PAGO_CHOICES = [('EFECTIVO', 'Efectivo'), ('CONSIGNACION', 'Consignación'), ('MIXTO', 'Mixto'), ('N/A', 'N/A')]
    
    caja = models.ForeignKey(CajaDiaria, on_delete=models.CASCADE, related_name='movimientos')
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    descripcion = models.CharField(max_length=200)
    valor = models.DecimalField(max_digits=10, decimal_places=0)
    metodo_pago = models.CharField(max_length=15, choices=METODO_PAGO_CHOICES)
    hora = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey('UsuarioGym', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = 'Movimiento de Caja'
        verbose_name_plural = 'Movimientos de Caja'
        ordering = ['hora']
```

**Step 4: Create and apply migrations**

Run: `python manage.py makemigrations gym`
Run: `python manage.py migrate`

**Step 5: Run test to verify it passes**

Run: `python manage.py test gym.tests.CajaModelsTest -v 2`
Expected: PASS

**Step 6: Commit**

```bash
git add gym/models.py gym/tests.py gym/migrations/
git commit -m "feat(caja): add CajaDiaria and MovimientoCaja models"
```

---

### Task 2: Implement Sync between Renovacion and Caja

**Files:**
- Modify: `gym/views.py` (specifically the view that handles `Renovacion` creation)

**Step 1: Write the failing test**

```python
# En gym/tests.py
# Se añadirá un test que verifique que si no hay caja abierta, renovar falla.
# Y otro test que verifique que si hay caja, la renovación crea un MovimientoCaja.
```

**Step 2: Run test to verify it fails**

Run: `python manage.py test gym.tests`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# En gym/views.py, en la función `renovar_membresia`
# Antes de procesar el pago:
# caja_abierta = CajaDiaria.objects.filter(estado='ABIERTA').first()
# if not caja_abierta:
#     messages.error(request, "Debe abrir una caja antes de registrar pagos.")
#     return redirect('...')
# Después de crear la Renovacion:
# MovimientoCaja.objects.create(
#     caja=caja_abierta, tipo='INGRESO', descripcion=f'Renovación: {usuario.nombre}',
#     valor=renovacion.valor_pagado, metodo_pago=renovacion.metodo_pago, usuario=usuario
# )
```

**Step 4: Run test to verify it passes**

Run: `python manage.py test gym.tests`
Expected: PASS

**Step 5: Commit**

```bash
git add gym/views.py gym/tests.py
git commit -m "feat(caja): auto-create MovimientoCaja on Renovacion and block if no caja open"
```

---

### Task 3: Develop Caja Views and Forms

**Files:**
- Modify: `gym/urls.py`
- Modify: `gym/forms.py`
- Modify: `gym/views.py`

**Step 1: Write minimal implementation (Views & Forms)**

```python
# En gym/forms.py crear AbrirCajaForm y GastoForm
# En gym/urls.py añadir rutas para /caja/
# En gym/views.py crear la vista `gestion_caja` que renderiza movimientos y calcula totales.
```

**Step 2: Commit**

```bash
git add gym/urls.py gym/forms.py gym/views.py
git commit -m "feat(caja): add backend views and forms for caja management"
```

---

### Task 4: Premium Tailwind UI for Caja Dashboard

**Files:**
- Create: `templates/gym/caja/dashboard.html`
- Modify: `templates/base.html` (Add Sidebar link)

**Step 1: Write minimal implementation (UI)**

- Añadir el enlace a "Caja" en el sidebar en `base.html`.
- Crear el template `dashboard.html` con las tarjetas de métricas, glassmorphism, y la tabla oscura según la especificación Premium. Los botones para abrir caja y añadir gasto usarán modales nativos de Tailwind.

**Step 2: Commit**

```bash
git add templates/
git commit -m "feat(caja): implement premium tailwind UI for dashboard"
```
