"""
Comando: python manage.py seed_gym
Pobla la base de datos con usuarios y membresías de prueba realistas.
"""
import random
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from gym.models import UsuarioGym, Membresia, Renovacion, PLAN_CHOICES, PLAN_PRECIOS


NOMBRES = [
    "Carlos Pérez","Laura Gómez","Andrés Martínez","María Rodríguez","Juan López",
    "Valentina Sánchez","Felipe Torres","Camila Hernández","Diego Ramírez","Sofía Castro",
    "Miguel Vargas","Isabella Moreno","Sebastián Jiménez","Daniela Ruiz","Mateo Díaz",
    "Gabriela Reyes","Tomás Álvarez","Mariana Torres","Samuel Cruz","Valeria Mendoza",
    "Julián Herrera","Ana Ortega","Nicolás Molina","Paula Silva","David Ramos",
    "Luciana Fernández","Esteban Rojas","Sara Guerrero","Alejandro Medina","Natalia Suárez",
    "Luis Peña","Catalina Rios","Jorge Morales","Ximena Aguilar","Ricardo Varela",
    "Manuela Cárdenas","Pablo Gutiérrez","Verónica Parra","Cristian Ospina","Diana Mejía",
]

PLANES_PESO = [
    ('MENSUALIDAD', 40), ('QUINCENA', 20), ('ESTUDIANTE', 15),
    ('DIARIO', 10), ('VALERA_15', 10), ('ZUMBA', 5),
]

def weighted_choice(choices):
    total = sum(w for _, w in choices)
    r = random.uniform(0, total)
    acc = 0
    for val, w in choices:
        acc += w
        if r <= acc:
            return val
    return choices[0][0]


class Command(BaseCommand):
    help = 'Seed demo data: usuarios, membresias y renovaciones para los últimos 12 meses'

    def add_arguments(self, parser):
        parser.add_argument('--usuarios', type=int, default=40, help='Número de usuarios a crear')
        parser.add_argument('--clear', action='store_true', help='Limpiar datos previos antes de poblar')

    def handle(self, *args, **options):
        if options['clear']:
            Renovacion.objects.all().delete()
            Membresia.objects.all().delete()
            UsuarioGym.objects.all().delete()
            self.stdout.write(self.style.WARNING('Datos anteriores eliminados.'))

        n = options['usuarios']
        hoy = date.today()
        cedula_base = 100000000

        for i in range(n):
            nombre = NOMBRES[i % len(NOMBRES)]
            # Distribuir registros en los últimos 12 meses
            dias_atras = random.randint(0, 365)
            fecha_registro = hoy - timedelta(days=dias_atras)

            cedula = str(cedula_base + i + UsuarioGym.objects.count())
            while UsuarioGym.objects.filter(cedula=cedula).exists():
                cedula_base += 1
                cedula = str(cedula_base + i)

            usuario = UsuarioGym.objects.create(
                nombre=nombre,
                cedula=cedula,
                celular=f'31{random.randint(1000000,9999999)}',
                edad=random.randint(16, 55),
                peso=round(random.uniform(50, 100), 1),
                altura=round(random.uniform(1.55, 1.90), 2),
                genero=random.choice(['M','F']),
                fecha_registro=fecha_registro,
            )

            # Crear historial de membresías desde la fecha de registro
            cursor = fecha_registro
            while cursor <= hoy:
                plan = weighted_choice(PLANES_PESO)
                precio = PLAN_PRECIOS.get(plan, 70000)
                descuento = random.choice([0, 0, 0, 5000, 10000])
                valor = max(precio - descuento, precio * 0.7)

                if plan == 'VALERA_15':
                    visitas = 15
                    vencimiento = None
                    dias_duracion = random.randint(20, 45)  # duración aproximada hasta próxima
                else:
                    visitas = None
                    dias_map = {'MENSUALIDAD':30,'MES_PERSONALIZADO':30,'ESTUDIANTE':30,'QUINCENA':15,'DIARIO':1,'ZUMBA':1}
                    dias_duracion = dias_map.get(plan, 30)
                    vencimiento = cursor + timedelta(days=dias_duracion)

                # La membresía está activa solo si es la última y cubre hoy
                es_activa = (vencimiento is None and cursor <= hoy) or (vencimiento and vencimiento >= hoy)

                mem = Membresia.objects.create(
                    usuario=usuario,
                    tipo_plan=plan,
                    fecha_inicio=cursor,
                    fecha_vencimiento=vencimiento,
                    visitas_restantes=visitas,
                    activa=es_activa,
                )

                Renovacion.objects.create(
                    usuario=usuario,
                    membresia=mem,
                    fecha_renovacion=cursor,
                    tipo_plan=plan,
                    valor_pagado=int(valor),
                    metodo_pago=random.choice(['EFECTIVO','CONSIGNACION','EFECTIVO','EFECTIVO']),
                )

                cursor += timedelta(days=dias_duracion + random.randint(0, 10))
                if es_activa:
                    break  # No continuar si la membresía actual cubre hoy

        total = UsuarioGym.objects.count()
        total_mem = Membresia.objects.count()
        total_ren = Renovacion.objects.count()
        self.stdout.write(self.style.SUCCESS(
            f'Seed completado: {total} usuarios, {total_mem} membresias, {total_ren} renovaciones'
        ))
