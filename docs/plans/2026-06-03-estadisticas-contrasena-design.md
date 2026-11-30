# Diseño: Contraseña para Visualización de Estadísticas

Este documento detalla el diseño técnico para restringir el acceso a la sección de estadísticas del gimnasio mediante una contraseña configurable por el administrador, previniendo que clientes o empleados accedan a información financiera o KPIs sensibles.

## Requerimientos

1. **Contraseña Configurable:** Añadir un campo `clave_estadisticas` al modelo `ConfiguracionGym` en la base de datos (con valor por defecto `"5678"`).
2. **Restricción en el Servidor (Backend Gate):** No calcular ni transferir ningún dato sensible del panel de estadísticas si el usuario no tiene una sesión autorizada (`request.session.get('estadisticas_autorizado')`).
3. **Pantalla de Acceso con Estética Premium:** Renderizar un formulario con modal en una pantalla dedicada cuando el acceso no esté autorizado.
4. **Autorización Temporal por Sesión:** Al ingresar la contraseña correcta, el usuario permanece autorizado hasta que cierre sesión o finalice su sesión web actual.
5. **Manejo de Errores:** Mostrar un mensaje claro de "Contraseña incorrecta" si se introduce una contraseña errónea.

## Detalles del Diseño

### 1. Cambios en Base de Datos (`gym/models.py`)

* Añadir `clave_estadisticas` al modelo `ConfiguracionGym`:
  ```python
  clave_estadisticas = models.CharField(
      max_length=100,
      default="5678",
      verbose_name="Clave para ver estadísticas",
      help_text="Clave requerida para acceder al panel de estadísticas del gimnasio."
  )
  ```
* Actualizar el helper `get_clave_estadisticas()` para recuperar o crear la configuración inicial:
  ```python
  def get_clave_estadisticas():
      config = ConfiguracionGym.objects.first()
      if not config:
          config = ConfiguracionGym.objects.create(clave_eliminacion="1234", clave_estadisticas="5678")
      return config.clave_estadisticas
  ```

### 2. Cambios en Backend (`gym/views.py`)

* En `estadisticas_dashboard(request)`:
  * Si `request.session.get('estadisticas_autorizado')` es `True`:
    * Ejecutar el flujo normal (cálculo de KPIs y renderizado de `gym/estadisticas.html`).
  * Si **no** está autorizado:
    * Si es una petición **POST**:
      * Recuperar la clave ingresada: `password = request.POST.get('password', '').strip()`.
      * Si `password == get_clave_estadisticas()`:
        * Guardar `request.session['estadisticas_autorizado'] = True`.
        * Redirigir a `estadisticas_dashboard`.
      * Si **no** coincide:
        * Renderizar `gym/estadisticas_acceso.html` pasando `error = "Contraseña incorrecta. Inténtalo de nuevo."`
    * Si es una petición **GET**:
      * Renderizar `gym/estadisticas_acceso.html` sin datos financieros ni KPIs.

### 3. Nueva Plantilla de Acceso (`templates/gym/estadisticas_acceso.html`)

* Un diseño premium de tarjeta central con desenfoque de fondo y estilo glassmorphic.
* Campos:
  * Token CSRF (`{% csrf_token %}`).
  * Input de tipo `password` con auto-foco y alineado al centro.
  * Botón dorado de desbloqueo.
  * Mensaje de error dinámico si existe.
