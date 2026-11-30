# Simplificación del Menú Principal Implementation Plan

> **For Antigravity:** REQUIRED SUB-SKILL: Load executing-plans to implement this plan task-by-task.

**Goal:** Simplificar la barra lateral eliminando el enlace redundante de "Membresías Vencidas" y unificando el estado activo del directorio de usuarios.

**Architecture:** Modificar la plantilla base de Django (`base.html`) para remover código HTML y ajustar las condiciones de renderizado del motor de plantillas de Django.

**Tech Stack:** HTML, Django Templates

---

### Task 1: Unificar Estado Activo del Directorio

**Files:**
- Modify: `templates/base.html:104-108`

**Step 1: Write minimal implementation**

```html
          <a href="{% url 'lista_usuarios' %}"
             class="sidebar-link {% if 'usuario' in request.resolver_match.url_name and request.resolver_match.url_name != 'crear_usuario' %}active{% endif %}">
            <span class="text-xl opacity-80">👥</span>
            <span>Directorio de Usuarios</span>
          </a>
```

**Step 2: Commit**

```bash
git add templates/base.html
git commit -m "refactor: unificar estado activo del directorio de usuarios sin importar el filtro"
```

### Task 2: Eliminar Enlace Membresías Vencidas

**Files:**
- Modify: `templates/base.html:125-129`

**Step 1: Write minimal implementation**

Eliminar el bloque completo del enlace de "Membresías Vencidas":
```html
          <a href="{% url 'lista_usuarios' %}?estado=VENCIDO"
             class="sidebar-link {% if request.resolver_match.url_name == 'lista_usuarios' and request.GET.estado == 'VENCIDO' %}active{% endif %}">
            <span class="text-xl opacity-80">🔴</span>
            <span>Membresías Vencidas</span>
          </a>
```

**Step 2: Commit**

```bash
git add templates/base.html
git commit -m "refactor: eliminar enlace redundante de membresías vencidas en la barra lateral"
```
