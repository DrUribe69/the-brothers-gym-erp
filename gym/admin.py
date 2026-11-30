from django.contrib import admin
from .models import UsuarioGym, Membresia, Renovacion, Tarifa, PlantillaWA, ConfiguracionGym, VisitaValera

@admin.register(VisitaValera)
class VisitaValeraAdmin(admin.ModelAdmin):
    list_display = ['membresia', 'fecha', 'hora', 'es_ajuste', 'justificacion']
    list_filter  = ['es_ajuste', 'fecha']
    search_fields = ['membresia__usuario__nombre', 'justificacion']
    readonly_fields = ['fecha', 'hora']


@admin.register(ConfiguracionGym)
class ConfiguracionGymAdmin(admin.ModelAdmin):
    list_display = ['clave_eliminacion', 'clave_estadisticas']
    list_display_links = ['clave_eliminacion', 'clave_estadisticas']
    
    def has_add_permission(self, request):
        return not ConfiguracionGym.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(UsuarioGym)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'cedula', 'celular', 'genero', 'fecha_registro']
    search_fields = ['nombre', 'cedula']

@admin.register(Membresia)
class MembresiaAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'tipo_plan', 'fecha_vencimiento', 'activa']

@admin.register(Renovacion)
class RenovacionAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'tipo_plan', 'valor_pagado', 'metodo_pago', 'fecha_renovacion']

@admin.register(Tarifa)
class TarifaAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'nombre', 'precio_formateado', 'tipo_duracion', 'activo']
    search_fields = ['codigo', 'nombre']
    list_filter = ['activo']

    def precio_formateado(self, obj):
        return f"${obj.precio:,.0f}"
    precio_formateado.short_description = 'Precio'

    def tipo_duracion(self, obj):
        if obj.duracion_dias is None:
            return f"Valera ({obj.visitas_incluidas or 15} visitas)"
        return f"{obj.duracion_dias} días"
    tipo_duracion.short_description = 'Duración'


@admin.register(PlantillaWA)
class PlantillaWAAdmin(admin.ModelAdmin):
    list_display   = ['get_tipo_display_col', 'mensaje_preview']
    readonly_fields = ['tipo']

    def get_tipo_display_col(self, obj):
        return obj.get_tipo_display()
    get_tipo_display_col.short_description = 'Tipo de Alerta'

    def mensaje_preview(self, obj):
        preview = obj.mensaje[:90]
        return preview + '...' if len(obj.mensaje) > 90 else preview
    mensaje_preview.short_description = 'Vista previa del mensaje'
