class EstadisticasSessionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Si el usuario navega a cualquier página que NO sea de estadísticas,
        # le quitamos la autorización de la sesión para que tenga que
        # volver a ingresar la clave la próxima vez que intente acceder.
        if not request.path.startswith('/estadisticas/'):
            if 'estadisticas_autorizado' in request.session:
                del request.session['estadisticas_autorizado']
                request.session.modified = True

        response = self.get_response(request)
        return response

from datetime import date
from django.shortcuts import redirect
from gym.models import ConfiguracionGym

class LicenciaMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        # Allow static files, license page, and admin
        if path.startswith('/static/') or path.startswith('/licencia/') or path.startswith('/admin/'):
            return self.get_response(request)

        config = ConfiguracionGym.objects.first()
        if not config:
            return self.get_response(request)

        vencimiento = config.fecha_vencimiento_licencia
        hoy = date.today()
        
        # 1. Anti-retroceso de reloj (Time tampering)
        if config.ultima_fecha_uso and hoy < config.ultima_fecha_uso:
            if not path.startswith('/licencia/'):
                return redirect('/licencia/?tampered=1')
                
        # Actualizar la última fecha de uso si es un día nuevo
        if not config.ultima_fecha_uso or hoy > config.ultima_fecha_uso:
            config.ultima_fecha_uso = hoy
            config.save(update_fields=['ultima_fecha_uso'])
        
        # 2. Vencimiento normal
        if not vencimiento or hoy > vencimiento:
            if not path.startswith('/licencia/'):
                return redirect('licencia')
            
        # Alerta de días restantes
        if vencimiento:
            dias_restantes = (vencimiento - hoy).days
            if dias_restantes <= 5:
                request.alerta_licencia = dias_restantes

        return self.get_response(request)
