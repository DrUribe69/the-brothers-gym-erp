"""
Comando de gestión Django para importar miembros desde gym.xlsx.

Uso:
    python manage.py importar_excel
    python manage.py importar_excel --limpiar       # Elimina todos los usuarios ANTES de importar
    python manage.py importar_excel --solo-nuevos   # Solo agrega los que no existen por cédula

Mapeo de columnas del Excel (hoja "Bade de datos"):
    A=N(numero), B=NOMBRE, C=CEDULA, D=CELULAR, E=EDAD, F=PESO, G=ESTATURA,
    H=GENERO, I=ACT_LABORAL, J=CLIENTE_NUEVO, K=FECHA_NAC,
    L=VALERA_EFECT, M=VALERA_CONSIG,
    N=MENSUAL_EFECT, O=MENSUAL_CONSIG,
    P=15DIAS_EFECT, Q=15DIAS_CONSIG,
    R=DIARIO_EFECT, S=DIARIO_CONSIG,
    T=OTROS_EFECT,  U=OTROS_CONSIG, V=OBSERV,
    W=FECHA_PAGO, X=ESTADO_FORMULA, Y=GESTION
"""

import os
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

import openpyxl

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from gym.models import (
    UsuarioGym, Membresia, Renovacion,
    MovimientoCaja,
    PLAN_DURACION_DIAS,
)


# ────────────────────────────────────────────────
#  Helpers
# ────────────────────────────────────────────────

def _normalizar_genero(valor):
    """Convierte M/F/m/f a choice del modelo."""
    if not valor:
        return 'O'
    v = str(valor).strip().upper()
    if v in ('M', 'MASCULINO', 'MASC'):
        return 'M'
    if v in ('F', 'FEMENINO', 'FEM'):
        return 'F'
    return 'O'


def _a_fecha(valor):
    """Convierte datetime / date / string / None a date."""
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
        try:
            return datetime.strptime(str(valor).strip(), fmt).date()
        except ValueError:
            pass
    return None


def _a_decimal(valor):
    """Convierte número a Decimal positivo o None."""
    if valor is None:
        return None
    try:
        v = Decimal(str(valor))
        return v if v > 0 else None
    except (InvalidOperation, ValueError):
        return None


def _detectar_plan_y_pago(row):
    """
    Lee las columnas de pago del Excel y devuelve:
        (tipo_plan, total, metodo_pago, valor_efectivo, valor_consig)
    o None si no hay ningún pago registrado.

    Columnas (0-indexed):
        11=L VALERA_EFECT, 12=M VALERA_CONSIG
        13=N MENSUAL_EFECT, 14=O MENSUAL_CONSIG
        15=P 15DIAS_EFECT,  16=Q 15DIAS_CONSIG
        17=R DIARIO_EFECT,  18=S DIARIO_CONSIG
        19=T OTROS_EFECT,   20=U OTROS_CONSIG
    """
    columnas = [
        ('VALERA_15',   11, 12),
        ('MENSUALIDAD', 13, 14),
        ('QUINCENA',    15, 16),
        ('DIARIO',      17, 18),
        ('MENSUALIDAD', 19, 20),   # "OTROS" → Mensualidad genérica
    ]

    for tipo_plan, col_ef, col_co in columnas:
        val_ef = _a_decimal(row[col_ef])
        val_co = _a_decimal(row[col_co])

        if val_ef or val_co:
            efectivo = val_ef or Decimal('0')
            consig   = val_co or Decimal('0')
            total    = efectivo + consig

            if efectivo > 0 and consig > 0:
                metodo = 'MIXTO'
            elif consig > 0:
                metodo = 'CONSIGNACION'
            else:
                metodo = 'EFECTIVO'

            return tipo_plan, total, metodo, efectivo, consig

    return None


def _calcular_fecha_vencimiento(fecha_pago, tipo_plan):
    """Calcula la fecha de vencimiento según el plan."""
    if not fecha_pago:
        return None
    duracion = PLAN_DURACION_DIAS.get(tipo_plan)
    if duracion is None:
        return None  # Valera → se maneja con visitas_restantes
    return fecha_pago + timedelta(days=duracion)


# ────────────────────────────────────────────────
#  Comando principal
# ────────────────────────────────────────────────

class Command(BaseCommand):
    help = 'Importa miembros del gym desde gym.xlsx a la base de datos'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limpiar',
            action='store_true',
            help='Elimina TODOS los usuarios, membresías y renovaciones antes de importar',
        )
        parser.add_argument(
            '--solo-nuevos',
            action='store_true',
            help='Solo importa usuarios que no existan (identificados por cédula). No elimina nada.',
        )
        parser.add_argument(
            '--archivo',
            default='gym.xlsx',
            help='Nombre del archivo Excel en la raíz del proyecto (default: gym.xlsx)',
        )

    def handle(self, *args, **options):
        # Construir ruta al archivo Excel (raíz del proyecto)
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))))
        ruta = os.path.join(base_dir, options['archivo'])

        if not os.path.exists(ruta):
            raise CommandError(f'No se encontró el archivo: {ruta}')

        self.stdout.write(f'\n[*] Leyendo: {ruta}')

        # ── 1. Leer el Excel ─────────────────────────────────────────────────
        wb = openpyxl.load_workbook(ruta, data_only=True)

        if 'Bade de datos' not in wb.sheetnames:
            raise CommandError(f'No se encontró la hoja "Bade de datos". Hojas disponibles: {wb.sheetnames}')

        ws = wb['Bade de datos']
        # min_row=3 porque fila 1=encabezados, fila 2=sub-encabezados (EFECTIVO/CONSIG)
        filas = list(ws.iter_rows(min_row=3, values_only=True))
        self.stdout.write(f'[*] Filas totales en el Excel: {len(filas)}')

        # ── 2. Limpiar BD si se pidió ────────────────────────────────────────
        if options['limpiar']:
            self.stdout.write(self.style.WARNING(
                '\n[!] ATENCION: Eliminando todos los usuarios, membresias y renovaciones...'
            ))
            with transaction.atomic():
                Renovacion.objects.all().delete()
                Membresia.objects.all().delete()
                # Quitar la FK de movimientos de caja para no perder el historial de caja
                MovimientoCaja.objects.filter(usuario__isnull=False).update(usuario=None)
                eliminados = UsuarioGym.objects.count()
                UsuarioGym.objects.all().delete()
            self.stdout.write(self.style.SUCCESS(
                f'[OK] {eliminados} usuarios eliminados de la base de datos.\n'
            ))

        # ── 3. Importar filas ────────────────────────────────────────────────
        creados    = 0
        omitidos   = 0
        sin_nombre = 0
        errores    = []

        for i, row in enumerate(filas, start=3):
            nombre = row[1]

            # Saltar filas sin nombre
            if not nombre or str(nombre).strip() == '':
                sin_nombre += 1
                continue

            nombre = str(nombre).strip().title()

            # ── Cédula ───────────────────────────────────────────────────────
            cedula_raw = row[2]
            if cedula_raw:
                # Viene como número float o int en Excel
                try:
                    cedula = str(int(float(str(cedula_raw))))
                except (ValueError, TypeError):
                    cedula = str(cedula_raw).strip()
            else:
                # Sin cédula → placeholder único para no romper la restricción unique
                cedula = f'SIN_CC_{i}_{nombre[:15].replace(" ", "_").upper()}'

            # ── Solo-nuevos: saltar si ya existe ─────────────────────────────
            if options['solo_nuevos'] and UsuarioGym.objects.filter(cedula=cedula).exists():
                omitidos += 1
                continue

            # ── Celular ──────────────────────────────────────────────────────
            celular_raw = row[3]
            if celular_raw:
                try:
                    celular = str(int(float(str(celular_raw))))
                except (ValueError, TypeError):
                    celular = str(celular_raw).strip()
            else:
                celular = ''

            # ── Medidas físicas ──────────────────────────────────────────────
            peso_raw   = _a_decimal(row[5])
            altura_raw = _a_decimal(row[6])

            # La estatura puede venir en cm (ej. 179) → convertir a metros
            if altura_raw and altura_raw > 10:
                altura_raw = (altura_raw / 100).quantize(Decimal('0.01'))

            # ── Otros datos ──────────────────────────────────────────────────
            genero    = _normalizar_genero(row[7])
            fecha_nac = _a_fecha(row[10])     # col K
            fecha_pago = _a_fecha(row[22])    # col W
            gestion   = str(row[24]).strip() if row[24] else ''  # col Y

            # ── Detectar plan y pago ─────────────────────────────────────────
            info_pago = _detectar_plan_y_pago(row)

            try:
                with transaction.atomic():
                    usuario, creado = UsuarioGym.objects.update_or_create(
                        cedula=cedula,
                        defaults={
                            'nombre':           nombre,
                            'celular':          celular,
                            'fecha_nacimiento': fecha_nac,
                            'peso':             peso_raw or Decimal('70.00'),
                            'altura':           altura_raw or Decimal('1.70'),
                            'genero':           genero,
                        }
                    )

                    # Crear membresía solo si hay plan y fecha de pago
                    if info_pago and fecha_pago:
                        tipo_plan, valor, metodo, val_ef, val_co = info_pago
                        fecha_venc = _calcular_fecha_vencimiento(fecha_pago, tipo_plan)
                        visitas    = 15 if tipo_plan == 'VALERA_15' else None

                        # Desactivar membresías activas previas
                        usuario.membresias.filter(activa=True).update(activa=False)

                        mem = Membresia.objects.create(
                            usuario           = usuario,
                            tipo_plan         = tipo_plan,
                            fecha_inicio      = fecha_pago,
                            fecha_vencimiento = fecha_venc,
                            visitas_restantes = visitas,
                            observacion       = gestion,
                            activa            = True,
                        )

                        Renovacion.objects.create(
                            usuario            = usuario,
                            membresia          = mem,
                            tipo_plan          = tipo_plan,
                            valor_pagado       = valor,
                            metodo_pago        = metodo,
                            valor_efectivo     = val_ef if val_ef > 0 else None,
                            valor_consignacion = val_co if val_co > 0 else None,
                            observacion        = gestion,
                        )

                creados += 1
                accion = 'creado' if creado else 'actualizado'
                if options['verbosity'] >= 2:
                    self.stdout.write(f'  [+] {accion}: {nombre} ({cedula})')

            except Exception as e:
                errores.append(f'Fila {i} ({nombre}): {e}')

        # ── 4. Resumen ────────────────────────────────────────────────────────
        self.stdout.write('\n' + '=' * 55)
        self.stdout.write(self.style.SUCCESS(
            f'[OK] Usuarios importados/actualizados : {creados}'
        ))
        self.stdout.write(f'[ ] Omitidos (ya existian)            : {omitidos}')
        self.stdout.write(f'[ ] Filas sin nombre (vacias)         : {sin_nombre}')
        if errores:
            self.stdout.write(self.style.ERROR(
                f'[X] Filas con error                   : {len(errores)}'
            ))
            for err in errores:
                self.stderr.write(f'   - {err}')
        self.stdout.write('=' * 55)
        self.stdout.write(f'Total usuarios en BD ahora : {UsuarioGym.objects.count()}')
        self.stdout.write(f'Total membresias en BD     : {Membresia.objects.count()}')
        self.stdout.write('')
