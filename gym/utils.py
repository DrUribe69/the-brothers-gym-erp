from django.contrib.admin.models import LogEntry
from django.contrib.contenttypes.models import ContentType

def registrar_accion_admin(user, instance, flag, mensaje=""):
    """
    Registra una acción en el historial del admin de Django (LogEntry).
    """
    try:
        LogEntry.objects.log_actions(
            user_id=user.id,
            queryset=[instance],
            action_flag=flag,
            change_message=mensaje,
            single_object=True
        )
    except Exception:
        pass
