# Diseño: Simplificación del Menú Principal

## Objetivo
Eliminar el enlace redundante "Membresías Vencidas" de la barra lateral, ya que esta funcionalidad es idéntica a aplicar el filtro "Vencido" en el Directorio de Usuarios.

## Cambios a Realizar

1. **Eliminar Enlace:** Remover el bloque del enlace "Membresías Vencidas" en `templates/base.html` (bajo la sección Gestión y Control).
2. **Unificar Estado Activo:** Modificar la lógica de clase `active` en el enlace "Directorio de Usuarios" en `templates/base.html`. Actualmente tiene la condición `request.GET.estado != 'VENCIDO'`, la cual se debe eliminar para que el directorio siempre se marque como activo, sin importar el filtro aplicado.

## Impacto
El usuario experimentará una navegación más cohesiva; al filtrar por membresías vencidas en el directorio, la barra lateral no lo "moverá" engañosamente a otra sección.
