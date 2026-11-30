# Diseño Arquitectónico: Gestión Dinámica de Tarifas

**Fecha:** 2026-05-12  
**Autor:** Antigravity  

## 1. Objetivo
Permitir a los administradores del gimnasio agregar, modificar, activar y desactivar tarifas y planes directamente desde el panel de administración de Django, sustituyendo los diccionarios fijos a nivel de código sin alterar la integridad referencial de los datos históricos.

## 2. Decisiones de Diseño

### 2.1 Preservación de Claves (Opción A)
Se mantendrá el campo `tipo_plan` en `Membresia` y `Renovacion` como un `CharField` que almacena el `codigo` de la tarifa (ej. `VALERA_15`, `MENSUALIDAD`). Esto asegura que:
- No se requiere una riesgosa migración de esquema en tablas críticas de producción con miles de registros.
- El código existente (tanto plantillas como JS) sigue funcionando de manera transparente.

### 2.2 Modelo de Base de Datos (`Tarifa`)
```python
class Tarifa(models.Model):
    codigo = models.CharField(max_length=50, unique=True, verbose_name='Código Interno')
    nombre = models.CharField(max_length=100, verbose_name='Nombre del Plan')
    precio = models.DecimalField(max_digits=10, decimal_places=0, verbose_name='Precio Oficial ($)')
    duracion_dias = models.PositiveIntegerField(null=True, blank=True, verbose_name='Duración (Días)')
    visitas_incluidas = models.PositiveIntegerField(default=15, null=True, blank=True, verbose_name='Visitas (Valera)')
    activo = models.BooleanField(default=True, verbose_name='Activa')
```

### 2.3 Capa de Servicio y Auto-población
Para garantizar un despliegue sin fricción, se implementarán funciones de consulta (helpers) en `models.py` que intercepten las lecturas de los antiguos diccionarios. Si la tabla `Tarifa` se encuentra vacía, se inyectarán y persistirán automáticamente las 7 tarifas originales del sistema.

### 2.4 Formularios y Vistas
- **`RenovacionForm`**: Carga de forma viva el listado de opciones llamando a `Tarifa.objects.filter(activo=True)`.
- **Vistas**: Exponen las tarifas dinámicas en un objeto JSON inyectado en el contexto de las plantillas para nutrir la reactividad de la calculadora en el cliente.
