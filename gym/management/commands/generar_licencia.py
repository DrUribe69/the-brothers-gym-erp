from django.core.management.base import BaseCommand
from django.core import signing
from datetime import datetime

class Command(BaseCommand):
    help = 'Genera un código de licencia válido hasta la fecha indicada.'

    def add_arguments(self, parser):
        parser.add_argument('fecha', type=str, help='Fecha de vencimiento (YYYY-MM-DD)')

    def handle(self, *args, **options):
        fecha_str = options['fecha']
        try:
            # Validar formato
            datetime.strptime(fecha_str, '%Y-%m-%d')
        except ValueError:
            self.stdout.write(self.style.ERROR('Formato de fecha inválido. Usa YYYY-MM-DD.'))
            return

        payload = {'vencimiento': fecha_str}
        codigo = signing.dumps(payload, salt='gym_licencia')
        
        self.stdout.write(self.style.SUCCESS(f'\n--- CÓDIGO DE LICENCIA GENERADO ---'))
        self.stdout.write(f'Fecha límite: {fecha_str}')
        self.stdout.write(f'Código a enviar al cliente:\n\n{codigo}\n')
        self.stdout.write(self.style.SUCCESS('-----------------------------------'))
