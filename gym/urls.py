from django.urls import path
from . import views

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    path('api/stats/', views.api_stats, name='api_stats'),

    # Usuarios
    path('usuarios/', views.lista_usuarios, name='lista_usuarios'),
    path('usuarios/nuevo/', views.crear_usuario, name='crear_usuario'),
    path('usuarios/<int:pk>/', views.detalle_usuario, name='detalle_usuario'),
    path('usuarios/<int:pk>/editar/', views.editar_usuario, name='editar_usuario'),
    path('usuarios/<int:pk>/eliminar/', views.eliminar_usuario, name='eliminar_usuario'),
    path('usuarios/<int:pk>/desactivar/', views.desactivar_usuario, name='desactivar_usuario'),
    path('usuarios/<int:pk>/reactivar/', views.reactivar_usuario, name='reactivar_usuario'),

    # Membresías
    path('usuarios/<int:pk>/renovar/', views.renovar_membresia, name='renovar_membresia'),
    path('usuarios/<int:pk>/visita/', views.registrar_visita, name='registrar_visita'),

    # Alertas
    path('alertas/', views.alertas, name='alertas'),

    # Tarifas
    path('tarifas/', views.tarifas, name='tarifas'),

    # Caja
    path('caja/', views.gestion_caja, name='gestion_caja'),
    path('caja/<int:pk>/', views.detalle_caja, name='detalle_caja'),
    path('caja/cerrar/', views.cerrar_caja, name='cerrar_caja'),
    path('caja/reporte/', views.reporte_caja, name='reporte_caja'),

    # Estadísticas
    path('estadisticas/', views.estadisticas_dashboard, name='estadisticas_dashboard'),

    # Notas / Recordatorios
    path('notas/crear/', views.crear_nota, name='crear_nota'),
    path('notas/eliminar/<int:nota_id>/', views.eliminar_nota, name='eliminar_nota'),
    path('notas/editar/<int:nota_id>/', views.editar_nota, name='editar_nota'),
    
    # Licencia
    path('licencia/', views.ingresar_licencia, name='licencia'),
]
