# Diseño: Fecha de Nacimiento y Alertas de Cumpleaños

Este documento detalla el diseño técnico para la implementación de la fecha de nacimiento en la gestión de usuarios y su integración con el Centro de Alertas para envío de felicitaciones de cumpleaños a través de WhatsApp.

## 1. Migración de Datos y Modelos (`gym/models.py`)

### Cambios en `UsuarioGym`
- Se eliminará el campo manual `edad`.
- Se añadirá el campo `fecha_nacimiento = models.DateField(verbose_name='Fecha de nacimiento', null=True, blank=True)`. *(Nota: Se permite `null` temporalmente durante la migración)*.
- Se implementará un método `@property def edad(self)` que calculará dinámicamente la edad basada en la fecha de nacimiento actual (`date.today()`) y la fecha de nacimiento del usuario. Si no hay fecha de nacimiento, puede devolver 0 temporalmente.
- **Migración de Datos:** Se creará un script de migración que iterará sobre todos los usuarios existentes y estimará su `fecha_nacimiento` basándose en el valor de `edad` que tenían (`hoy.year - edad`, asumiendo 1 de enero). Posteriormente, el campo `edad` será removido de la base de datos.

### Cambios en `PlantillaWA`
- En la constante `TIPO_CHOICES`, se agregará la opción `('cumpleanos', 'Felicitación de Cumpleaños')`.
- En `PLANTILLAS_WA_DEFAULT`, se agregará el mensaje predeterminado: `"¡Hola {nombre}! 🎉 Desde The Brother's Gym te deseamos un muy feliz cumpleaños. Que este nuevo año de vida esté lleno de salud, fuerza y muchos logros. ¡A celebrar entrenando! 🎂💪"`

## 2. Formularios e Interfaz de Creación de Usuarios

- En los formularios de creación (`nuevo_usuario.html`) y edición de usuarios, el `input` de edad (texto/número) se cambiará por un `<input type="date">` llamado `fecha_nacimiento`.
- Si el usuario existe, el valor del `input` se precargará con su `fecha_nacimiento` actual.

## 3. Centro de Alertas (`gym/views.py` y `alertas.html`)

- **Vista (`alertas`):** 
  - Se obtendrá la fecha actual (`hoy = date.today()`).
  - Se filtrarán los usuarios cuyo cumpleaños sea hoy: `cumpleanos_hoy = UsuarioGym.objects.filter(fecha_nacimiento__month=hoy.month, fecha_nacimiento__day=hoy.day)`.
  - Se enviarán los `cumpleanos_hoy` al contexto y se actualizará el contador de `total_alertas`.
- **Plantilla (`alertas.html`):** 
  - Se agregará una nueva sección o tarjeta destacada en la parte superior o lateral del listado actual.
  - Título sugerido: "🎂 Cumpleaños de Hoy".
  - Se listarán los usuarios e incluirá un botón de acción rápida que redirija a la API de WhatsApp web usando la URL generada con la nueva plantilla de `cumpleanos` cargada y el teléfono del usuario.
