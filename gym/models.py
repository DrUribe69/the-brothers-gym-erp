from django.db import models
from datetime import date, timedelta
from functools import lru_cache
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
import sys

def conditional_lru_cache(maxsize=128):
    def decorator(func):
        if 'test' in sys.argv:
            func.cache_clear = lambda: None
            return func
        return lru_cache(maxsize=maxsize)(func)
    return decorator

# ─── Choices ────────────────────────────────────────────────────────────────

GENERO_CHOICES = [
    ('M', 'Masculino'),
    ('F', 'Femenino'),
    ('O', 'Otro'),
]

PLAN_CHOICES = [
    ('VALERA_15',        'Valera 15 días'),
    ('MES_PERSONALIZADO','Mes Personalizado'),
    ('MENSUALIDAD',      'Mensualidad'),
    ('ESTUDIANTE',       'Estudiante Colegio'),
    ('QUINCENA',         '15 Días de Gym'),
    ('DIARIO',           'Pago Diario'),
    ('ZUMBA',            'Clase Zumba'),
]

PLAN_PRECIOS = {
    'VALERA_15':         100000,
    'MES_PERSONALIZADO':  83000,
    'MENSUALIDAD':         70000,
    'ESTUDIANTE':          50000,
    'QUINCENA':            35000,
    'DIARIO':               8000,
    'ZUMBA':                8000,
}

# Duración en días (None = Valera, usa visitas)
PLAN_DURACION_DIAS = {
    'VALERA_15':          None,
    'MES_PERSONALIZADO':   30,
    'MENSUALIDAD':         30,
    'ESTUDIANTE':          30,
    'QUINCENA':            15,
    'DIARIO':               1,
    'ZUMBA':                1,
}

METODO_PAGO_CHOICES = [
    ('EFECTIVO',     'Efectivo'),
    ('CONSIGNACION', 'Consignación'),
    ('MIXTO',        'Mixto'),
]

ESTADO_CHOICES = [
    ('ACTIVO',          'Activo'),
    ('VENCIDO',         'Vencido'),
    ('POR_VENCER',      'Por vencer'),
    ('VALERA_ACTIVA',   'Valera activa'),
    ('VALERA_AGOTADA',  'Valera agotada'),
    ('SIN_MEMBRESIA',   'Sin membresía'),
]


# ─── Modelos ────────────────────────────────────────────────────────────────

class Tarifa(models.Model):
    codigo = models.CharField(max_length=50, unique=True, verbose_name='Código Interno')
    nombre = models.CharField(max_length=100, verbose_name='Nombre del Plan')
    precio = models.DecimalField(max_digits=10, decimal_places=0, verbose_name='Precio Oficial ($)')
    duracion_dias = models.PositiveIntegerField(null=True, blank=True, verbose_name='Duración (Días)')
    visitas_incluidas = models.PositiveIntegerField(default=15, null=True, blank=True, verbose_name='Visitas (Valera)')
    activo = models.BooleanField(default=True, verbose_name='Activa')

    class Meta:
        verbose_name = 'Tarifa Oficial'
        verbose_name_plural = 'Tarifas Oficiales'
        ordering = ['precio']

    def __str__(self):
        return f"{self.nombre} (${self.precio:,.0f})"


def _asegurar_tarifas_base():
    """Auto-pobla la tabla Tarifa si está vacía."""
    try:
        if not Tarifa.objects.exists():
            for cod, nom in PLAN_CHOICES:
                Tarifa.objects.create(
                    codigo=cod,
                    nombre=nom,
                    precio=PLAN_PRECIOS.get(cod, 0),
                    duracion_dias=PLAN_DURACION_DIAS.get(cod),
                    visitas_incluidas=15 if PLAN_DURACION_DIAS.get(cod) is None else None,
                    activo=True
                )
    except Exception:
        pass


@conditional_lru_cache(maxsize=128)
def get_plan_choices():
    _asegurar_tarifas_base()
    try:
        tarifas = Tarifa.objects.filter(activo=True)
        if tarifas.exists():
            return [(t.codigo, t.nombre) for t in tarifas]
    except Exception:
        pass
    return PLAN_CHOICES


@conditional_lru_cache(maxsize=128)
def get_plan_precios():
    _asegurar_tarifas_base()
    try:
        tarifas = Tarifa.objects.filter(activo=True)
        if tarifas.exists():
            return {t.codigo: int(t.precio) for t in tarifas}
    except Exception:
        pass
    return PLAN_PRECIOS


@conditional_lru_cache(maxsize=128)
def get_plan_duracion():
    _asegurar_tarifas_base()
    try:
        tarifas = Tarifa.objects.filter(activo=True)
        if tarifas.exists():
            return {t.codigo: t.duracion_dias for t in tarifas}
    except Exception:
        pass
    return PLAN_DURACION_DIAS


# ─── Plantillas de WhatsApp ──────────────────────────────────────────────────

PLANTILLAS_WA_DEFAULT = {
    'vencido': (
        "Hola {nombre}! Te contactamos desde *The Brother's Gym*.\n\n"
        "Tu membresia esta *VENCIDA*. No dejes que eso te detenga!\n\n"
        "Renovela hoy mismo y vuelve a entrenar con todo.\n\n"
        "Te esperamos en el gym!"
    ),
    'por_vencer': (
        "Hola {nombre}! Te escribimos desde *The Brother's Gym*.\n\n"
        "Tu membresia esta *proxima a vencer*. No te quedes sin acceso!\n\n"
        "Renovela antes de que caduque y manten tu racha de entrenamiento.\n\n"
        "Te esperamos!"
    ),
    'valera_agotada': (
        "Hola {nombre}! Te contactamos desde *The Brother's Gym*.\n\n"
        "Tu valera esta *agotada*. Ya usaste todas tus visitas!\n\n"
        "Renovela y sigue entrenando con nosotros.\n\n"
        "Te esperamos pronto!"
    ),
    'cumpleanos': (
        "¡Hola {nombre}! 🎉 Desde *The Brother's Gym* te deseamos un muy feliz cumpleaños.\n\n"
        "Que este nuevo año de vida esté lleno de salud, fuerza y muchos logros.\n\n"
        "¡A celebrar entrenando! 🎂💪"
    ),
}


class PlantillaWA(models.Model):
    TIPO_CHOICES = [
        ('vencido',        'Membresía Vencida'),
        ('por_vencer',     'Próxima a Vencer'),
        ('valera_agotada', 'Valera Agotada'),
        ('cumpleanos',     'Felicitación de Cumpleaños'),
    ]
    tipo    = models.CharField(max_length=20, choices=TIPO_CHOICES, unique=True, verbose_name='Tipo de alerta')
    mensaje = models.TextField(
        verbose_name='Mensaje de WhatsApp',
        help_text='Usa {nombre} donde quieras que aparezca el nombre del cliente. Ejemplo: ¡Hola {nombre}!'
    )

    class Meta:
        verbose_name = 'Plantilla de WhatsApp'
        verbose_name_plural = 'Plantillas de WhatsApp'

    def __str__(self):
        return self.get_tipo_display()


def _asegurar_plantillas_wa():
    """Auto-pobla la tabla PlantillaWA si está vacía."""
    try:
        if not PlantillaWA.objects.exists():
            for tipo, mensaje in PLANTILLAS_WA_DEFAULT.items():
                PlantillaWA.objects.create(tipo=tipo, mensaje=mensaje)
    except Exception:
        pass


def get_plantillas_wa():
    """Devuelve dict {tipo: mensaje} desde la BD. Crea los registros si no existen."""
    _asegurar_plantillas_wa()
    try:
        qs = PlantillaWA.objects.all()
        if qs.exists():
            return {p.tipo: p.mensaje for p in qs}
    except Exception:
        pass
    return PLANTILLAS_WA_DEFAULT


class UsuarioGym(models.Model):
    nombre          = models.CharField(max_length=200, verbose_name='Nombre completo')
    cedula          = models.CharField(max_length=20, unique=True, verbose_name='Cédula')
    celular         = models.CharField(max_length=20, verbose_name='Celular')
    fecha_nacimiento= models.DateField(verbose_name='Fecha de nacimiento', null=True, blank=True)
    peso            = models.DecimalField(max_digits=5, decimal_places=2, verbose_name='Peso (kg)')
    altura          = models.DecimalField(max_digits=4, decimal_places=2, verbose_name='Altura (m)')
    genero          = models.CharField(max_length=1, choices=GENERO_CHOICES, verbose_name='Género')
    fecha_registro  = models.DateField(auto_now_add=True, verbose_name='Fecha de registro')
    is_active       = models.BooleanField(default=True, verbose_name='Activo')

    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} ({self.cedula})"

    @property
    def edad(self):
        if not self.fecha_nacimiento:
            return 0
        hoy = date.today()
        return hoy.year - self.fecha_nacimiento.year - ((hoy.month, hoy.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day))

    @property
    def membresia_activa(self):
        # Iterate over all() in memory to avoid N+1 database queries when prefetched
        for m in self.membresias.all():
            if m.activa:
                return m
        return None

    @property
    def estado_membresia(self):
        if not self.is_active:
            return 'INACTIVO'
        m = self.membresia_activa
        if not m:
            return 'SIN_MEMBRESIA'
        return m.estado


class Membresia(models.Model):
    usuario             = models.ForeignKey(
        UsuarioGym, on_delete=models.CASCADE,
        related_name='membresias', verbose_name='Usuario'
    )
    tipo_plan           = models.CharField(max_length=30, choices=PLAN_CHOICES, verbose_name='Plan')
    fecha_inicio        = models.DateField(verbose_name='Fecha de inicio')
    fecha_vencimiento   = models.DateField(null=True, blank=True, verbose_name='Fecha de vencimiento')
    visitas_restantes   = models.PositiveIntegerField(null=True, blank=True, verbose_name='Visitas restantes')
    observacion         = models.TextField(blank=True, verbose_name='Observación')
    activa              = models.BooleanField(default=True, verbose_name='Activa')
    fecha_creacion      = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Membresía'
        verbose_name_plural = 'Membresías'
        ordering = ['-fecha_creacion']

    def __str__(self):
        nom = dict(get_plan_choices()).get(self.tipo_plan, self.tipo_plan)
        return f"{self.usuario.nombre} — {nom}"

    @property
    def estado(self):
        duraciones = get_plan_duracion()
        es_valera = duraciones.get(self.tipo_plan) is None
        if es_valera:
            if self.visitas_restantes and self.visitas_restantes > 0:
                return 'VALERA_ACTIVA'
            return 'VALERA_AGOTADA'
        if not self.fecha_vencimiento:
            return 'SIN_MEMBRESIA'
        hoy = date.today()
        delta = (self.fecha_vencimiento - hoy).days
        if delta < 0:
            return 'VENCIDO'
        if delta <= 5:
            return 'POR_VENCER'
        return 'ACTIVO'

    @property
    def dias_restantes(self):
        duraciones = get_plan_duracion()
        if duraciones.get(self.tipo_plan) is None:
            return None
        if not self.fecha_vencimiento:
            return None
        return (self.fecha_vencimiento - date.today()).days


class Renovacion(models.Model):
    usuario                 = models.ForeignKey(
        UsuarioGym, on_delete=models.CASCADE,
        related_name='renovaciones', verbose_name='Usuario'
    )
    membresia               = models.ForeignKey(
        Membresia, on_delete=models.CASCADE,
        related_name='renovaciones', verbose_name='Membresía'
    )
    fecha_renovacion        = models.DateField(auto_now_add=True, verbose_name='Fecha de renovación')
    tipo_plan               = models.CharField(max_length=30, choices=PLAN_CHOICES, verbose_name='Plan')
    valor_pagado            = models.DecimalField(max_digits=10, decimal_places=0, verbose_name='Valor pagado')
    metodo_pago             = models.CharField(max_length=15, choices=METODO_PAGO_CHOICES, verbose_name='Método de pago')
    valor_efectivo          = models.DecimalField(max_digits=10, decimal_places=0, null=True, blank=True, verbose_name='Valor efectivo')
    valor_consignacion      = models.DecimalField(max_digits=10, decimal_places=0, null=True, blank=True, verbose_name='Valor consignación')
    referencia_consignacion = models.CharField(max_length=100, blank=True, verbose_name='Referencia consignación')
    observacion             = models.TextField(blank=True, verbose_name='Observación')

    class Meta:
        verbose_name = 'Renovación'
        verbose_name_plural = 'Renovaciones'
        ordering = ['-fecha_renovacion']

    def __str__(self):
        nom = dict(get_plan_choices()).get(self.tipo_plan, self.tipo_plan)
        return f"{self.usuario.nombre} — {nom} ({self.fecha_renovacion})"


class VisitaValera(models.Model):
    """Registra cada visita consumida de una valera, con su fecha/hora y justificación si aplica."""
    membresia   = models.ForeignKey(
        'Membresia', on_delete=models.CASCADE,
        related_name='visitas', verbose_name='Membresía'
    )
    fecha       = models.DateField(auto_now_add=True, verbose_name='Fecha')
    hora        = models.TimeField(auto_now_add=True, verbose_name='Hora')
    es_ajuste   = models.BooleanField(default=False, verbose_name='Visita extra (ajuste)')
    justificacion = models.TextField(blank=True, verbose_name='Justificación del ajuste')

    class Meta:
        verbose_name = 'Visita Valera'
        verbose_name_plural = 'Visitas Valera'
        ordering = ['-fecha', '-hora']

    def __str__(self):
        return f"{self.membresia.usuario.nombre} — {self.fecha} {self.hora}"


class CajaDiaria(models.Model):

    ESTADO_CHOICES = [('ABIERTA', 'Abierta'), ('CERRADA', 'Cerrada')]
    fecha_apertura = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de apertura')
    fecha_cierre = models.DateTimeField(null=True, blank=True, verbose_name='Fecha de cierre')
    monto_base = models.DecimalField(max_digits=10, decimal_places=0, verbose_name='Monto base')
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='ABIERTA', verbose_name='Estado')

    class Meta:
        verbose_name = 'Caja Diaria'
        verbose_name_plural = 'Cajas Diarias'
        ordering = ['-fecha_apertura']

    def __str__(self):
        return f"Caja #{self.id} - {self.fecha_apertura.strftime('%Y-%m-%d')}"

    def get_totales(self):
        movimientos = self.movimientos.all()
        totales = {
            'efectivo': 0, 
            'consignacion': 0, 
            'gastos': 0, 
            'acumulado': 0,
            'ingresos_totales': 0,
            'efectivo_neto': 0
        }
        
        for m in movimientos:
            if m.tipo == 'GASTO':
                totales['gastos'] += m.valor
            elif m.tipo == 'BASE':
                totales['efectivo'] += m.valor
            elif m.tipo == 'INGRESO':
                totales['ingresos_totales'] += m.valor
                if m.metodo_pago == 'CONSIGNACION':
                    totales['consignacion'] += m.valor
                else:
                    totales['efectivo'] += m.valor
        
        totales['acumulado'] = self.monto_base + totales['ingresos_totales'] - totales['gastos']
        totales['efectivo_neto'] = totales['efectivo'] - totales['gastos']
        return totales


class MovimientoCaja(models.Model):
    TIPO_CHOICES = [('BASE', 'Base Inicial'), ('INGRESO', 'Ingreso'), ('GASTO', 'Gasto')]
    METODO_PAGO_CHOICES = [('EFECTIVO', 'Efectivo'), ('CONSIGNACION', 'Consignación'), ('MIXTO', 'Mixto'), ('N/A', 'N/A')]
    
    caja = models.ForeignKey(CajaDiaria, on_delete=models.CASCADE, related_name='movimientos')
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    descripcion = models.CharField(max_length=200)
    valor = models.DecimalField(max_digits=10, decimal_places=0)
    metodo_pago = models.CharField(max_length=15, choices=METODO_PAGO_CHOICES)
    hora = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey('UsuarioGym', on_delete=models.SET_NULL, null=True, blank=True)
    es_ajustado = models.BooleanField(default=False, verbose_name='Precio Ajustado')
    observacion = models.TextField(blank=True, null=True, verbose_name='Justificación del Ajuste')

    class Meta:
        verbose_name = 'Movimiento de Caja'
        verbose_name_plural = 'Movimientos de Caja'
        ordering = ['hora']

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.descripcion} (${self.valor})"


@receiver(post_save, sender=Tarifa)
@receiver(post_delete, sender=Tarifa)
def clear_tarifa_caches(sender, **kwargs):
    get_plan_choices.cache_clear()
    get_plan_precios.cache_clear()
    get_plan_duracion.cache_clear()


class ConfiguracionGym(models.Model):
    clave_eliminacion = models.CharField(
        max_length=100,
        default="1234",
        verbose_name="Clave para eliminar usuarios",
        help_text="Clave requerida para confirmar la eliminación de un usuario desde la aplicación."
    )
    clave_estadisticas = models.CharField(
        max_length=100,
        default="5678",
        verbose_name="Clave para ver estadísticas",
        help_text="Clave requerida para acceder al panel de estadísticas del gimnasio."
    )
    fecha_vencimiento_licencia = models.DateField(
        null=True, blank=True,
        verbose_name="Fecha de Vencimiento del Sistema",
        help_text="Fecha límite hasta la cual el sistema funcionará antes de pedir pago."
    )
    ultima_fecha_uso = models.DateField(
        null=True, blank=True,
        verbose_name="Última fecha de uso (Anti-trampa)",
        help_text="Registra el último día que se usó el sistema para evitar que retrasen el reloj."
    )

    class Meta:
        verbose_name = "Configuración del Sistema"
        verbose_name_plural = "Configuraciones del Sistema"

    def __str__(self):
        return "Configuración General del Gym"


def get_clave_eliminacion():
    config = ConfiguracionGym.objects.first()
    if not config:
        config = ConfiguracionGym.objects.create(clave_eliminacion="1234", clave_estadisticas="5678")
    return config.clave_eliminacion

def get_clave_estadisticas():
    config = ConfiguracionGym.objects.first()
    if not config:
        config = ConfiguracionGym.objects.create(clave_eliminacion="1234", clave_estadisticas="5678")
    return config.clave_estadisticas

class NotaRecordatorio(models.Model):
    texto = models.TextField(verbose_name='Texto de la nota')
    fecha_accion = models.DateField(null=True, blank=True, verbose_name='Fecha de acción')
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Nota/Recordatorio'
        verbose_name_plural = 'Notas y Recordatorios'
        ordering = ['fecha_accion']

    def __str__(self):
        return f"{self.texto[:20]}... ({self.fecha_accion})"
