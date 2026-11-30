# Diseño: Ordenamiento Dinámico del Directorio de Usuarios

**Fecha:** 2026-05-12  
**Contexto:** Actualmente el modelo `UsuarioGym` tiene un ordenamiento por defecto por nombre (`ordering = ['nombre']`). El usuario solicitó organizar el directorio de usuarios mostrando los más recientes primero por defecto, pero permitiendo alternar con orden alfabético desde la interfaz.

## Enfoque Aprobado
**Enfoque 1: Control de ordenamiento en la vista y plantilla**
- Mantener el orden por defecto en la clase `Meta` del modelo `UsuarioGym` para preservar el orden alfabético en los selectores del panel de administración y otros formularios internos del sistema.
- Modificar la vista `lista_usuarios` en `gym/views.py` para capturar el parámetro `orden` mediante `request.GET.get('orden', 'reciente')`.
- Si `orden == 'reciente'`, aplicar `qs.order_by('-id')`.
- Si `orden == 'alfabeto'`, aplicar `qs.order_by('nombre')`.
- En la plantilla `templates/gym/usuarios/lista.html`, añadir un selector desplegable (`<select name="orden">`) en la barra de filtros para permitir al usuario elegir la visualización deseada de forma dinámica.
