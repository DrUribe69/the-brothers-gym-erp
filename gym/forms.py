from django import forms
from django.core.exceptions import ValidationError
from .models import UsuarioGym, PLAN_CHOICES, METODO_PAGO_CHOICES, PLAN_PRECIOS, get_plan_choices, get_plan_precios

INPUT_CLASS  = 'form-input'
SELECT_CLASS = 'form-select'


class UsuarioForm(forms.ModelForm):
    class Meta:
        model  = UsuarioGym
        fields = ['nombre', 'cedula', 'celular', 'fecha_nacimiento', 'peso', 'altura', 'genero']
        widgets = {
            'nombre':  forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Nombre completo'}),
            'cedula':  forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Número de cédula'}),
            'celular': forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Número de celular'}),
            'fecha_nacimiento': forms.DateInput(attrs={'class': INPUT_CLASS, 'type': 'date'}),
            'peso':    forms.NumberInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Peso en kg (ej: 70.5)', 'step': '0.1'}),
            'altura':  forms.NumberInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Altura en metros (ej: 1.75)', 'step': '0.01'}),
            'genero':  forms.Select(attrs={'class': SELECT_CLASS}),
        }
        labels = {
            'nombre':  'Nombre completo',
            'cedula':  'Cédula',
            'celular': 'Celular',
            'fecha_nacimiento': 'Fecha de Nacimiento',
            'peso':    'Peso (kg)',
            'altura':  'Altura (m)',
            'genero':  'Género',
        }

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula', '').strip()
        if not cedula.isdigit():
            raise ValidationError('La cédula debe contener solo números.')
        # Validar unicidad excluyendo el mismo registro al editar
        qs = UsuarioGym.objects.filter(cedula=cedula)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('Ya existe un usuario con esta cédula.')
        return cedula

    def clean_peso(self):
        peso = self.cleaned_data.get('peso')
        if peso and (peso <= 0 or peso > 500):
            raise ValidationError('Ingresa un peso válido entre 1 y 500 kg.')
        return peso

    def clean_altura(self):
        altura = self.cleaned_data.get('altura')
        if altura and (altura <= 0 or altura > 3):
            raise ValidationError('Ingresa una altura válida en metros (ej: 1.75).')
        return altura


class RenovacionForm(forms.Form):
    tipo_plan  = forms.ChoiceField(
        choices=PLAN_CHOICES,
        label='Plan de membresía',
        widget=forms.Select(attrs={'class': SELECT_CLASS, 'id': 'id_tipo_plan'}),
    )
    valor_pagado = forms.DecimalField(
        max_digits=10, decimal_places=0,
        label='Valor pagado ($)',
        widget=forms.NumberInput(attrs={'class': INPUT_CLASS + ' font-bold text-gray-900 bg-gray-50 cursor-not-allowed', 'style': 'padding-left: 2rem;', 'id': 'id_valor_pagado', 'min': '0', 'readonly': True}),
    )
    metodo_pago = forms.ChoiceField(
        choices=METODO_PAGO_CHOICES,
        label='Método de pago',
        widget=forms.Select(attrs={'class': SELECT_CLASS, 'id': 'id_metodo_pago'}),
    )
    valor_efectivo = forms.DecimalField(
        max_digits=10, decimal_places=0,
        required=False,
        label='Valor en efectivo ($)',
        widget=forms.NumberInput(attrs={'class': INPUT_CLASS + ' font-semibold', 'style': 'padding-left: 2rem;', 'min': '0', 'placeholder': '0'}),
    )
    valor_consignacion = forms.DecimalField(
        max_digits=10, decimal_places=0,
        required=False,
        label='Valor en consignación ($)',
        widget=forms.NumberInput(attrs={'class': INPUT_CLASS + ' font-semibold', 'style': 'padding-left: 2rem;', 'min': '0', 'placeholder': '0'}),
    )
    referencia_consignacion = forms.CharField(
        required=False,
        label='Referencia de consignación',
        widget=forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Nro. de referencia (opcional)'}),
    )
    observacion = forms.CharField(
        required=False,
        label='Observaciones',
        widget=forms.Textarea(attrs={'class': INPUT_CLASS, 'rows': 2, 'placeholder': 'Notas adicionales...'}),
    )

    def __init__(self, *args, es_admin=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tipo_plan'].choices = get_plan_choices()

    def clean(self):
        data   = super().clean()
        metodo = data.get('metodo_pago')
        if metodo == 'MIXTO':
            ef  = data.get('valor_efectivo') or 0
            con = data.get('valor_consignacion') or 0
            tot = data.get('valor_pagado') or 0
            if ef + con != tot:
                raise ValidationError(
                    f'Para pago mixto, efectivo (${ef:,.0f}) + consignación (${con:,.0f}) '
                    f'debe ser igual al total (${tot:,.0f}).'
                )
                
        # Validación de ajuste de tarifa
        tipo_plan = data.get('tipo_plan')
        valor_pagado = data.get('valor_pagado')
        observacion = data.get('observacion', '').strip()
        
        if tipo_plan and valor_pagado is not None:
            precios_dinamicos = get_plan_precios()
            precio_oficial = precios_dinamicos.get(tipo_plan)
            if precio_oficial is not None and valor_pagado != precio_oficial:
                if not observacion:
                    self.add_error('observacion', 'Has modificado la tarifa oficial. Debes justificar el motivo en las observaciones.')
                    
        return data


class AbrirCajaForm(forms.Form):
    monto_base = forms.DecimalField(
        max_digits=10, decimal_places=0,
        label='Monto Base Inicial ($)',
        widget=forms.NumberInput(attrs={'class': INPUT_CLASS, 'min': '0', 'placeholder': 'Ej. 50000'}),
        initial=0
    )


class GastoForm(forms.Form):
    descripcion = forms.CharField(
        max_length=200,
        label='Descripción del Gasto',
        widget=forms.TextInput(attrs={'class': INPUT_CLASS, 'placeholder': 'Ej. Botellón de agua'})
    )
    valor = forms.DecimalField(
        max_digits=10, decimal_places=0,
        label='Valor del Gasto ($)',
        widget=forms.NumberInput(attrs={'class': INPUT_CLASS, 'min': '1', 'placeholder': 'Ej. 10000'})
    )
