# Plan de Diseño: Seguridad de Eliminación y Bitácora de Auditoría

Este documento detalla el diseño técnico para implementar una clave de seguridad requerida al eliminar usuarios y registrar todas las acciones del sistema en el panel de administración de Django (Recent Actions / Acciones Recientes).

## 1. Requerimientos
*   **Clave de confirmación**: Solicitar una clave de seguridad antes de permitir que cualquier administrador elimine un usuario desde el frontend.
*   **Gestión de clave**: La clave de seguridad debe poder cambiarse fácilmente desde el Administrador de Django.
*   **Bitácora de auditoría**: Registrar en el panel de control de Django todas las acciones críticas:
    *   Registro de nuevos usuarios.
    *   Edición de usuarios.
    *   Eliminación de usuarios.
    *   Renovaciones/pagos de membresía.
    *   Registro de visitas (reducción de visitas en valera).
    *   Apertura y cierre de caja.
    *   Registro de gastos.

## 2. Propuesta Técnica

### A. Modelo de Configuración (`ConfiguracionGym`)
Añadiremos un nuevo modelo singleton `ConfiguracionGym` en [models.py](file:///c:/Users/rozoj/Documents/Gym/gym/models.py):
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
```

Añadiremos un helper para recuperar la clave de eliminación:
```python
def get_clave_eliminacion():
    config = ConfiguracionGym.objects.first()
    if not config:
        config = ConfiguracionGym.objects.create(clave_eliminacion="1234")
    return config.clave_eliminacion
```

En [admin.py](file:///c:/Users/rozoj/Documents/Gym/gym/admin.py) registraremos el modelo asegurando que solo se pueda añadir o editar un registro (Singleton):
```python
@admin.register(ConfiguracionGym)
class ConfiguracionGymAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        # Evitar crear más de un registro de configuración
        return not ConfiguracionGym.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
```

### B. Interfaz de Confirmación (Frontend)
Modificaremos el modal en [base.html](file:///c:/Users/rozoj/Documents/Gym/templates/base.html) para incluir un campo de entrada obligatorio para la contraseña:
```html
<div class="mb-4 text-left">
  <label for="password_confirm" class="form-label">Clave de Seguridad:</label>
  <input type="password" id="password_confirm" name="password_confirm" class="form-input" placeholder="Introduce la clave de autorización" required>
</div>
```

### C. Bitácora de Acciones (`LogEntry`)
Crearemos un helper en `gym/utils.py` para registrar acciones de forma segura en `LogEntry`:
```python
from django.contrib.admin.models import LogEntry, ADDITION, CHANGE, DELETION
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

### D. Modificaciones en las Vistas ([views.py](file:///c:/Users/rozoj/Documents/Gym/gym/views.py))
Integraremos el helper de auditoría y la validación de claves en las siguientes vistas:
1.  `crear_usuario`: Registrar `ADDITION` en `UsuarioGym`.
2.  `editar_usuario`: Registrar `CHANGE` en `UsuarioGym`.
3.  `eliminar_usuario`:
    *   Validar la clave de confirmación recibida por POST contra la base de datos.
    *   Registrar `DELETION` en `UsuarioGym`.
4.  `renovar_membresia`: Registrar `ADDITION` en `Renovacion` con detalles del pago.
5.  `registrar_visita`: Registrar `CHANGE` en `Membresia`.
6.  `gestion_caja` (Apertura y Gasto): Registrar `ADDITION` en `CajaDiaria` o `MovimientoCaja`.
7.  `cerrar_caja`: Registrar `CHANGE` en `CajaDiaria`.

## 3. Plan de Pruebas
1.  **Seguridad**: Intentar eliminar un usuario con clave vacía o incorrecta (debe fallar y mostrar mensaje de error).
2.  **Seguridad**: Eliminar un usuario con la clave correcta (debe permitirlo y redirigir).
3.  **Auditoría**: Verificar que las operaciones de creación, edición, eliminación, pagos y caja creen un registro visible en el dashboard del Administrador de Django.
