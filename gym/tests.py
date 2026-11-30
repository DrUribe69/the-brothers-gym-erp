from django.test import TestCase, Client
from django.urls import reverse
from gym.models import UsuarioGym, CajaDiaria, MovimientoCaja, Membresia, VisitaValera
from decimal import Decimal
from django.contrib.auth.models import User
from datetime import date, datetime

class CajaModelsTest(TestCase):
    def test_crear_caja_y_movimiento(self):
        caja = CajaDiaria.objects.create(monto_base=Decimal('100000'), estado='ABIERTA')
        movimiento = MovimientoCaja.objects.create(
            caja=caja, tipo='BASE', descripcion='Apertura',
            valor=Decimal('100000'), metodo_pago='N/A'
        )
        self.assertEqual(CajaDiaria.objects.count(), 1)
        self.assertEqual(MovimientoCaja.objects.count(), 1)

class RenovacionCajaTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_superuser('admin', 'admin@example.com', 'pass')
        self.client.login(username='admin', password='pass')
        self.usuario_gym = UsuarioGym.objects.create(
            nombre="Juan Perez", cedula="123456", celular="300", fecha_nacimiento="2001-01-01", peso=70, altura=1.75, genero="M"
        )
        self.url = reverse('renovar_membresia', args=[self.usuario_gym.pk])

    def test_renovar_sin_caja_falla(self):
        response = self.client.post(self.url, {
            'tipo_plan': 'MENSUALIDAD',
            'valor_pagado': 70000,
            'metodo_pago': 'EFECTIVO'
        })
        # Debería mostrar mensaje de error y redirigir (o no guardar)
        self.assertEqual(MovimientoCaja.objects.count(), 0)
        # La renovación no debió crearse porque no hay caja
        self.assertEqual(self.usuario_gym.renovaciones.count(), 0)

    def test_renovar_con_caja_exitosa(self):
        caja = CajaDiaria.objects.create(monto_base=Decimal('0'), estado='ABIERTA')
        response = self.client.post(self.url, {
            'tipo_plan': 'MENSUALIDAD',
            'valor_pagado': 70000,
            'metodo_pago': 'EFECTIVO'
        })
        self.assertEqual(self.usuario_gym.renovaciones.count(), 1)
        self.assertEqual(MovimientoCaja.objects.count(), 1)
        mov = MovimientoCaja.objects.first()
        self.assertEqual(mov.tipo, 'INGRESO')
        self.assertEqual(mov.valor, Decimal('70000'))
        self.assertEqual(mov.caja, caja)

class RegistrarVisitaTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_superuser('admin', 'admin@example.com', 'pass')
        self.client.login(username='admin', password='pass')
        
        self.usuario_gym = UsuarioGym.objects.create(
            nombre="Maria Gomez", cedula="987654", celular="300",
            fecha_nacimiento="1995-01-01", peso=60, altura=1.65, genero="F"
        )
        self.membresia = Membresia.objects.create(
            usuario=self.usuario_gym,
            tipo_plan="VALERA_15",
            fecha_inicio=date.today(),
            activa=True,
            visitas_restantes=15
        )
        self.url = reverse('registrar_visita', args=[self.usuario_gym.pk])

    def test_registrar_primera_visita_exito(self):
        # Primera visita del día
        response = self.client.post(self.url)
        
        self.membresia.refresh_from_db()
        self.assertEqual(self.membresia.visitas_restantes, 14)
        
        # Se debe crear registro en VisitaValera
        self.assertEqual(VisitaValera.objects.count(), 1)
        visita = VisitaValera.objects.first()
        self.assertEqual(visita.membresia, self.membresia)
        self.assertFalse(visita.es_ajuste)
        self.assertEqual(visita.justificacion, '')

    def test_registrar_segunda_visita_sin_justificacion_falla(self):
        # Creamos una visita previa para el día de hoy
        VisitaValera.objects.create(membresia=self.membresia, fecha=date.today())
        
        response = self.client.post(self.url)
        
        # Las visitas restantes no deben disminuir
        self.membresia.refresh_from_db()
        self.assertEqual(self.membresia.visitas_restantes, 15)
        
        # No se debe crear otra visita
        self.assertEqual(VisitaValera.objects.count(), 1)
        
        # Mensaje de error esperado (chequeando redirección o algo, aquí chequemos messages si pudieramos)

    def test_registrar_segunda_visita_con_justificacion_exito(self):
        VisitaValera.objects.create(membresia=self.membresia, fecha=date.today())
        
        response = self.client.post(self.url, {
            'es_ajuste': '1',
            'justificacion': 'Se le olvidó registrarse ayer'
        })
        
        self.membresia.refresh_from_db()
        self.assertEqual(self.membresia.visitas_restantes, 14)
        
        self.assertEqual(VisitaValera.objects.count(), 2)
        nueva_visita = VisitaValera.objects.first() # First is the latest due to ordering=['-fecha', '-hora']
        
        self.assertTrue(nueva_visita.es_ajuste)
        self.assertEqual(nueva_visita.justificacion, 'Se le olvidó registrarse ayer')

    def test_dashboard_caja_render(self):
        # Este test verifica que el dashboard cargue (y por tanto que 'humanize' funcione)
        response = self.client.get(reverse('gestion_caja'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Gestión de Caja")

    def test_dashboard_historial_caja(self):
        from django.utils import timezone
        from datetime import timedelta
        
        caja1 = CajaDiaria.objects.create(monto_base=Decimal('1000'), estado='CERRADA')
        # Simulate an older date since auto_now_add doesn't allow direct override easily, we update it:
        CajaDiaria.objects.filter(id=caja1.id).update(fecha_apertura=timezone.now() - timedelta(days=1))
        caja1.refresh_from_db()
        
        caja2 = CajaDiaria.objects.create(monto_base=Decimal('2000'), estado='CERRADA')
        CajaDiaria.objects.filter(id=caja2.id).update(fecha_apertura=timezone.now() - timedelta(days=2))
        caja2.refresh_from_db()
        
        response = self.client.get(reverse('gestion_caja'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('historial_cajas', response.context)
        self.assertEqual(len(response.context['historial_cajas']), 2)


class TarifasDinamicasTest(TestCase):
    def test_autopoblacion_tarifas(self):
        # Importar dinámicamente para que falle en tiempo de ejecución si no existe
        from gym.models import Tarifa, get_plan_choices
        choices = get_plan_choices()
        self.assertEqual(Tarifa.objects.count(), 7)
        self.assertTrue(any(c[0] == 'VALERA_15' for c in choices))

    def test_renovacion_form_dinamico(self):
        from gym.models import Tarifa, get_plan_choices
        get_plan_choices() # Asegurar auto-población
        t = Tarifa.objects.get(codigo='ZUMBA')
        t.activo = False
        t.save()
        from gym.forms import RenovacionForm
        form = RenovacionForm()
        choices = dict(form.fields['tipo_plan'].choices)
        self.assertNotIn('ZUMBA', choices)


class OrdenamientoUsuariosTest(TestCase):
    def setUp(self):
        self.client = Client()
        from django.contrib.auth.models import User
        self.user = User.objects.create_superuser('admin_orden', 'admin@orden.com', 'pass')
        self.client.login(username='admin_orden', password='pass')
        
        self.u1 = UsuarioGym.objects.create(
            nombre="Alberto", cedula="999001", celular="300", fecha_nacimiento="2001-01-01", peso=70, altura=1.75, genero="M"
        )
        self.u2 = UsuarioGym.objects.create(
            nombre="Zack", cedula="999002", celular="300", fecha_nacimiento="2001-01-01", peso=70, altura=1.75, genero="M"
        )
        
        from datetime import date, timedelta
        from gym.models import Membresia
        hoy = date.today()
        # Alberto vence mañana (fecha más antigua/próxima a vencer)
        Membresia.objects.create(usuario=self.u1, tipo_plan='MENSUALIDAD', fecha_inicio=hoy, fecha_vencimiento=hoy + timedelta(days=1), activa=True)
        # Zack vence en 10 días
        Membresia.objects.create(usuario=self.u2, tipo_plan='MENSUALIDAD', fecha_inicio=hoy, fecha_vencimiento=hoy + timedelta(days=10), activa=True)

    def test_orden_vencimiento_por_defecto(self):
        from django.urls import reverse
        response = self.client.get(reverse('lista_usuarios'))
        self.assertEqual(response.status_code, 200)
        usuarios = response.context['usuarios']
        # Por defecto (fecha) debe estar Alberto primero porque su membresía vence antes (más antigua)
        self.assertEqual(usuarios[0], self.u1)
        self.assertEqual(usuarios[1], self.u2)

    def test_orden_alfabetico(self):
        from django.urls import reverse
        response = self.client.get(reverse('lista_usuarios') + '?orden=alfabeto')
        self.assertEqual(response.status_code, 200)
        usuarios = response.context['usuarios']
        # Por alfabeto debe ser Alberto, luego Zack
        self.assertEqual(usuarios[0], self.u1)
        self.assertEqual(usuarios[1], self.u2)


class SecurityConfigTest(TestCase):
    def test_default_clave_eliminacion(self):
        from gym.models import get_clave_eliminacion
        self.assertEqual(get_clave_eliminacion(), "1234")

    def test_configuracion_registered_in_admin(self):
        from django.contrib import admin
        from gym.models import ConfiguracionGym
        self.assertIn(ConfiguracionGym, admin.site._registry)


class LoggingUtilityTest(TestCase):
    def test_log_action(self):
        from django.contrib.admin.models import LogEntry, ADDITION
        from django.contrib.auth.models import User
        from gym.models import UsuarioGym
        from gym.utils import registrar_accion_admin

        user = User.objects.create_user('testuser', 'test@example.com', 'password')
        usuario = UsuarioGym.objects.create(
            nombre="Pedro", cedula="111", celular="111", fecha_nacimiento="2006-01-01", peso=70, altura=1.70, genero="M"
        )
        registrar_accion_admin(user, usuario, ADDITION, "Creado de prueba")
        self.assertEqual(LogEntry.objects.count(), 1)


class DeletionSecurityTest(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_superuser('admin_sec', 'admin@sec.com', 'pass')
        self.client.login(username='admin_sec', password='pass')
        self.usuario = UsuarioGym.objects.create(
            nombre="Eliminar Me", cedula="8888", celular="123", fecha_nacimiento="1996-01-01", peso=80, altura=1.80, genero="M"
        )
        self.url = reverse('eliminar_usuario', args=[self.usuario.pk])

    def test_delete_fails_with_incorrect_key(self):
        response = self.client.post(self.url, {'password_confirm': 'wrong'})
        self.assertEqual(UsuarioGym.objects.filter(pk=self.usuario.pk).count(), 1)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data['success'])
        self.assertEqual(data['error'], 'La clave de seguridad es incorrecta.')

    def test_delete_succeeds_with_correct_key(self):
        from django.contrib.admin.models import LogEntry, DELETION
        response = self.client.post(self.url, {'password_confirm': '1234'})
        self.assertEqual(UsuarioGym.objects.filter(pk=self.usuario.pk).count(), 0)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('/usuarios/', data['redirect_url'])
        # Check LogEntry was created
        log = LogEntry.objects.filter(action_flag=DELETION).first()
        self.assertIsNotNone(log)
        self.assertIn("Eliminar Me", log.object_repr)


class AuditLogsIntegrationTest(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        from gym.models import CajaDiaria
        self.user = User.objects.create_superuser('admin_audit', 'admin@audit.com', 'pass')
        self.client.login(username='admin_audit', password='pass')
        # Open daily box
        CajaDiaria.objects.create(monto_base=0, estado='ABIERTA')

    def test_create_and_edit_logs(self):
        from django.contrib.admin.models import LogEntry, ADDITION, CHANGE
        # Create
        self.client.post(reverse('crear_usuario'), {
            'nombre': 'Audit User', 'cedula': '777', 'celular': '777',
            'fecha_nacimiento': '2001-01-01', 'peso': 70, 'altura': 1.70, 'genero': 'M',
            'tipo_plan': 'MENSUALIDAD', 'valor_pagado': 70000, 'metodo_pago': 'EFECTIVO'
        })
        u = UsuarioGym.objects.get(cedula='777')
        
        # Check create logs
        logs = LogEntry.objects.filter(object_id=u.pk)
        self.assertTrue(logs.filter(action_flag=ADDITION).exists())


class ReporteRangoFechasTest(TestCase):
    def setUp(self):
        from django.test import Client
        from django.contrib.auth.models import User
        self.client = Client()
        self.user = User.objects.create_superuser('admin_reporte', 'admin@reporte.com', 'pass')
        self.client.login(username='admin_reporte', password='pass')

    def test_reporte_con_rango_personalizado(self):
        from django.urls import reverse
        # Rango de varios días
        response = self.client.get(reverse('reporte_caja') + '?desde=2026-05-10&hasta=2026-05-15')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['periodo'], 'personalizado')
        self.assertEqual(response.context['desde'], '2026-05-10')
        self.assertEqual(response.context['hasta'], '2026-05-15')
        self.assertEqual(response.context['rango_texto'], '10/05/2026 - 15/05/2026')
        self.assertIn("Reporte Personalizado", response.context['titulo'])

    def test_reporte_con_dia_especifico(self):
        from django.urls import reverse
        # Un único día (desde == hasta)
        response = self.client.get(reverse('reporte_caja') + '?desde=2026-05-10&hasta=2026-05-10')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['periodo'], 'dia')
        self.assertEqual(response.context['desde'], '2026-05-10')
        self.assertEqual(response.context['hasta'], '2026-05-10')
        self.assertEqual(response.context['rango_texto'], '10/05/2026')
        self.assertIn("Reporte del Día", response.context['titulo'])


class EstadisticasModelTest(TestCase):
    def test_default_clave_estadisticas(self):
        from gym.models import get_clave_estadisticas
        self.assertEqual(get_clave_estadisticas(), "5678")

    def test_configuracion_admin_exposes_clave_estadisticas(self):
        from django.contrib import admin
        from gym.models import ConfiguracionGym
        model_admin = admin.site._registry[ConfiguracionGym]
        self.assertIn('clave_estadisticas', model_admin.list_display)


class EstadisticasSeguridadTest(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_superuser('admin_est', 'admin@est.com', 'pass')
        self.client.login(username='admin_est', password='pass')
        self.url = reverse('estadisticas_dashboard')

    def test_unauthorized_get_renders_gate_page(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'gym/estadisticas_acceso.html')
        self.assertNotIn('kpis', response.context) # No debe calcular ni enviar datos

    def test_post_incorrect_password_shows_error(self):
        response = self.client.post(self.url, {'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'gym/estadisticas_acceso.html')
        self.assertIn('error', response.context)
        self.assertEqual(response.context['error'], 'Contraseña incorrecta. Inténtalo de nuevo.')

    def test_post_correct_password_authorizes_session(self):
        response = self.client.post(self.url, {'password': '5678'})
        self.assertRedirects(response, self.url)
        
        # Siguiente GET debe renderizar el dashboard real
        response_get = self.client.get(self.url)
        self.assertEqual(response_get.status_code, 200)
        self.assertTemplateUsed(response_get, 'gym/estadisticas.html')
        self.assertIn('kpis', response_get.context)





