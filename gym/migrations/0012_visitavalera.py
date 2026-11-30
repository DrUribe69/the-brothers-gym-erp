from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('gym', '0011_remove_usuariogym_edad'),
    ]

    operations = [
        migrations.CreateModel(
            name='VisitaValera',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha', models.DateField(auto_now_add=True, verbose_name='Fecha')),
                ('hora', models.TimeField(auto_now_add=True, verbose_name='Hora')),
                ('es_ajuste', models.BooleanField(default=False, verbose_name='Visita extra (ajuste)')),
                ('justificacion', models.TextField(blank=True, verbose_name='Justificación del ajuste')),
                ('membresia', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='visitas',
                    to='gym.membresia',
                    verbose_name='Membresía',
                )),
            ],
            options={
                'verbose_name': 'Visita Valera',
                'verbose_name_plural': 'Visitas Valera',
                'ordering': ['-fecha', '-hora'],
            },
        ),
    ]
