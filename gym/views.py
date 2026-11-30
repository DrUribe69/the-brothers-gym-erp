import json
from django.http import JsonResponse
from decimal import Decimal
from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.models import ADDITION, CHANGE, DELETION
from .utils import registrar_accion_admin

from .models import (
    UsuarioGym, Membresia, Renovacion, VisitaValera,
    CajaDiaria, MovimientoCaja,
    PLAN_PRECIOS, PLAN_DURACION_DIAS, PLAN_CHOICES,
    get_plan_choices, get_plan_precios, get_plan_duracion, get_plantillas_wa,
)
from .forms import UsuarioForm, RenovacionForm, AbrirCajaForm, GastoForm


# ─── Helpers ────────────────────────────────────────────────────────────────

def _get_stats():
    hoy = date.today()
    membresias_activas = Membresia.objects.filter(activa=True).select_related('usuario')

    activos_count = 0
    vencidos_count = 0
    por_vencer_list = []

    for m in membresias_activas:
        estado = m.estado
        if estado in ('ACTIVO', 'POR_VENCER', 'VALERA_ACTIVA'):
            activos_count += 1
        elif estado in ('VENCIDO', 'VALERA_AGOTADA'):
            vencidos_count += 1

        if estado == 'POR_VENCER':
            por_vencer_list.append(m)

    return {
        'total':          UsuarioGym.objects.count(),
        'activos':        activos_count,
        'vencidos':       vencidos_count,
        'por_vencer':     por_vencer_list,
        'por_vencer_count': len(por_vencer_list),
    }


def _get_estado_badge(estado):
    """Return CSS class for estado badge."""
    return {
        'ACTIVO':         'badge-activo',
        'VENCIDO':        'badge-vencido',
        'POR_VENCER':     'badge-por-vencer',
        'VALERA_ACTIVA':  'badge-valera',
        'VALERA_AGOTADA': 'badge-vencido',
        'SIN_MEMBRESIA':  'badge-sin',
    }.get(estado, 'badge-sin')


# ─── Dashboard ───────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    stats = _get_stats()
    hoy = date.today()

    # Últimos 5 vencidos para tabla de alertas urgentes
    vencidos_recientes = Membresia.objects.filter(
        activa=True, fecha_vencimiento__lt=hoy
    ).exclude(tipo_plan='VALERA_15').select_related('usuario').order_by('-fecha_vencimiento')[:5]

    # Renovaciones del mes
    primer_dia_mes = hoy.replace(day=1)
    renovaciones_mes = Renovacion.objects.filter(fecha_renovacion__gte=primer_dia_mes).count()

    from .models import NotaRecordatorio
    from django.utils import timezone
    from django.db.models import F
    notas_activas = NotaRecordatorio.objects.all().order_by(F('fecha_accion').asc(nulls_last=True))

    return render(request, 'gym/dashboard.html', {
        **stats,
        'vencidos_recientes': vencidos_recientes,
        'renovaciones_mes':   renovaciones_mes,
        'hoy': hoy,
        'notas': notas_activas,
        'hoy_date': timezone.now().date(),
    })


@login_required
def api_stats(request):
    """Endpoint JSON para polling de KPIs del dashboard en tiempo real."""
    stats = _get_stats()
    hoy = date.today()
    primer_dia_mes = hoy.replace(day=1)
    renovaciones_mes = Renovacion.objects.filter(fecha_renovacion__gte=primer_dia_mes).count()
    return JsonResponse({
        'total':             stats['total'],
        'activos':           stats['activos'],
        'vencidos':          stats['vencidos'],
        'por_vencer_count':  stats['por_vencer_count'],
        'renovaciones_mes':  renovaciones_mes,
    })


# ─── Usuarios ────────────────────────────────────────────────────────────────

@login_required
def lista_usuarios(request):
    qs = UsuarioGym.objects.prefetch_related('membresias').all()

    q       = request.GET.get('q', '').strip()
    estado  = request.GET.get('estado', '')
    genero  = request.GET.get('genero', '')
    orden   = request.GET.get('orden', 'reciente')

    if q:
        from django.db.models import Q
        qs = qs.filter(Q(nombre__icontains=q) | Q(cedula__icontains=q))
    if genero:
        qs = qs.filter(genero=genero)

    if orden == 'alfabeto':
        qs = qs.order_by('nombre')
    else:
        qs = qs.order_by('-id')

    # Filtro por estado requiere evaluación en Python (property calculada)
    usuarios = list(qs)
    if estado:
        usuarios = [u for u in usuarios if u.estado_membresia == estado]

    if orden != 'alfabeto':
        from datetime import date
        def get_vencimiento(u):
            m = u.membresia_activa
            if m and m.fecha_vencimiento:
                return m.fecha_vencimiento
            return date.max
        usuarios.sort(key=get_vencimiento)

    # Añadir badge class a cada usuario
    for u in usuarios:
        u.badge_class = _get_estado_badge(u.estado_membresia)

    return render(request, 'gym/usuarios/lista.html', {
        'usuarios': usuarios,
        'q': q,
        'estado': estado,
        'genero': genero,
        'orden': orden,
        'total': len(usuarios),
    })


@login_required
def crear_usuario(request):
    es_admin = request.user.is_staff

    if request.method == 'POST':
        caja_abierta = CajaDiaria.objects.filter(estado='ABIERTA').first()
        if not caja_abierta:
            messages.error(request, 'Debe abrir una caja del día antes de registrar usuarios y pagos.')
            return redirect('lista_usuarios')

        form = UsuarioForm(request.POST)
        form_renovacion = RenovacionForm(request.POST, es_admin=es_admin)
        if form.is_valid() and form_renovacion.is_valid():
            usuario = form.save()
            registrar_accion_admin(request.user, usuario, ADDITION, "Usuario registrado desde la app.")
            
            # Crear la membresía
            plan = form_renovacion.cleaned_data['tipo_plan']
            hoy  = date.today()
            duraciones_dinamicas = get_plan_duracion()
            duracion = duraciones_dinamicas.get(plan)
            
            if duracion is None:
                from .models import Tarifa
                t = Tarifa.objects.filter(codigo=plan).first()
                visitas = t.visitas_incluidas if t and t.visitas_incluidas else 15
                nueva = Membresia.objects.create(
                    usuario=usuario, tipo_plan=plan,
                    fecha_inicio=hoy, visitas_restantes=visitas, activa=True,
                    observacion=form_renovacion.cleaned_data.get('observacion', ''),
                )
            else:
                nueva = Membresia.objects.create(
                    usuario=usuario, tipo_plan=plan,
                    fecha_inicio=hoy,
                    fecha_vencimiento=hoy + timedelta(days=duracion),
                    activa=True,
                    observacion=form_renovacion.cleaned_data.get('observacion', ''),
                )

            # Crear la renovación
            renovacion = Renovacion.objects.create(
                usuario=usuario,
                membresia=nueva,
                tipo_plan=plan,
                valor_pagado=form_renovacion.cleaned_data['valor_pagado'],
                metodo_pago=form_renovacion.cleaned_data['metodo_pago'],
                valor_efectivo=form_renovacion.cleaned_data.get('valor_efectivo'),
                valor_consignacion=form_renovacion.cleaned_data.get('valor_consignacion'),
                referencia_consignacion=form_renovacion.cleaned_data.get('referencia_consignacion', ''),
                observacion=form_renovacion.cleaned_data.get('observacion', ''),
            )
            registrar_accion_admin(request.user, renovacion, ADDITION, f"Plan asignado: {plan}. Valor: ${renovacion.valor_pagado:,.0f}")

            precios_dinamicos = get_plan_precios()
            is_ajustado = renovacion.valor_pagado != precios_dinamicos.get(plan)
            MovimientoCaja.objects.create(
                caja=caja_abierta,
                tipo='INGRESO',
                descripcion=f'Nuevo usuario y plan: {usuario.nombre}',
                valor=renovacion.valor_pagado,
                metodo_pago=renovacion.metodo_pago,
                usuario=usuario,
                es_ajustado=is_ajustado,
                observacion=renovacion.observacion if is_ajustado else ''
            )

            messages.success(request, f'Usuario {usuario.nombre} creado y membresía asignada.')
            return redirect('detalle_usuario', pk=usuario.pk)
    else:
        form = UsuarioForm()
        form_renovacion = RenovacionForm(es_admin=es_admin)
        
    return render(request, 'gym/usuarios/form.html', {
        'form': form,
        'form_renovacion': form_renovacion,
        'precios_dict': get_plan_precios(),
        'titulo': 'Nuevo Usuario',
        'accion': 'Registrar y Asignar',
        'es_admin': es_admin,
    })


@login_required
def editar_usuario(request, pk):
    usuario = get_object_or_404(UsuarioGym, pk=pk)
    if request.method == 'POST':
        form = UsuarioForm(request.POST, instance=usuario)
        if form.is_valid():
            form.save()
            registrar_accion_admin(request.user, usuario, CHANGE, "Datos del usuario editados desde la app.")
            messages.success(request, 'Usuario actualizado correctamente.')
            return redirect('detalle_usuario', pk=pk)
    else:
        form = UsuarioForm(instance=usuario)
    return render(request, 'gym/usuarios/form.html', {
        'form': form,
        'titulo': f'Editar: {usuario.nombre}',
        'accion': 'Guardar cambios',
        'usuario': usuario,
    })


@login_required
def eliminar_usuario(request, pk):
    from django.http import JsonResponse
    from django.urls import reverse

    if not request.user.is_staff:
        return JsonResponse({'success': False, 'error': 'No tienes permisos para eliminar usuarios.'}, status=403)

    usuario = get_object_or_404(UsuarioGym, pk=pk)
    if request.method == 'POST':
        clave_ingresada = request.POST.get('password_confirm', '').strip()
        from .models import get_clave_eliminacion
        if clave_ingresada != get_clave_eliminacion():
            return JsonResponse({'success': False, 'error': 'La clave de seguridad es incorrecta.'})

        nombre = usuario.nombre
        # Registrar acción en el historial de Django admin antes de eliminar
        from django.contrib.admin.models import DELETION
        from .utils import registrar_accion_admin
        registrar_accion_admin(request.user, usuario, DELETION, f"Usuario eliminado desde la app. Nombre: {nombre}, Cédula: {usuario.cedula}")

        usuario.delete()
        messages.success(request, f'Usuario {nombre} eliminado.')
        return JsonResponse({'success': True, 'redirect_url': reverse('lista_usuarios')})
    return redirect('detalle_usuario', pk=pk)


@login_required
def desactivar_usuario(request, pk):
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para ocultar usuarios.')
        return redirect('detalle_usuario', pk=pk)
    
    usuario = get_object_or_404(UsuarioGym, pk=pk)
    usuario.is_active = False
    usuario.save()
    messages.success(request, f'Usuario {usuario.nombre} ocultado correctamente.')
    return redirect('detalle_usuario', pk=pk)

@login_required
def reactivar_usuario(request, pk):
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para reactivar usuarios.')
        return redirect('detalle_usuario', pk=pk)
    
    usuario = get_object_or_404(UsuarioGym, pk=pk)
    usuario.is_active = True
    usuario.save()
    messages.success(request, f'Usuario {usuario.nombre} reactivado correctamente.')
    return redirect('detalle_usuario', pk=pk)

@login_required
def detalle_usuario(request, pk):
    usuario    = get_object_or_404(UsuarioGym, pk=pk)
    membresia  = usuario.membresia_activa
    renovaciones = usuario.renovaciones.all().order_by('-fecha_renovacion')
    badge = _get_estado_badge(usuario.estado_membresia)

    ya_registrada_hoy = False
    if membresia and membresia.visitas_restantes is not None:
        ya_registrada_hoy = membresia.visitas.filter(fecha=date.today()).exists()

    return render(request, 'gym/usuarios/detalle.html', {
        'usuario':     usuario,
        'membresia':   membresia,
        'renovaciones': renovaciones,
        'badge':       badge,
        'ya_registrada_hoy': ya_registrada_hoy,
    })


# ─── Membresías ──────────────────────────────────────────────────────────────

@login_required
def renovar_membresia(request, pk):
    usuario = get_object_or_404(UsuarioGym, pk=pk)
    es_admin = request.user.is_staff

    if request.method == 'POST':
        caja_abierta = CajaDiaria.objects.filter(estado='ABIERTA').first()
        if not caja_abierta:
            messages.error(request, 'Debe abrir una caja del día antes de registrar pagos.')
            return redirect('detalle_usuario', pk=pk)

        form = RenovacionForm(request.POST, es_admin=es_admin)
        if form.is_valid():
            plan = form.cleaned_data['tipo_plan']
            hoy  = date.today()

            # Desactivar membresía anterior
            Membresia.objects.filter(usuario=usuario, activa=True).update(activa=False)
            
            # Asegurar que el usuario esté activo
            if not usuario.is_active:
                usuario.is_active = True
                usuario.save()

            # Crear nueva membresía
            duraciones_dinamicas = get_plan_duracion()
            duracion = duraciones_dinamicas.get(plan)
            if duracion is None:
                from .models import Tarifa
                t = Tarifa.objects.filter(codigo=plan).first()
                visitas = t.visitas_incluidas if t and t.visitas_incluidas else 15
                nueva = Membresia.objects.create(
                    usuario=usuario, tipo_plan=plan,
                    fecha_inicio=hoy, visitas_restantes=visitas, activa=True,
                    observacion=form.cleaned_data.get('observacion', ''),
                )
            else:
                nueva = Membresia.objects.create(
                    usuario=usuario, tipo_plan=plan,
                    fecha_inicio=hoy,
                    fecha_vencimiento=hoy + timedelta(days=duracion),
                    activa=True,
                    observacion=form.cleaned_data.get('observacion', ''),
                )

            # Crear renovación
            renovacion = Renovacion.objects.create(
                usuario=usuario,
                membresia=nueva,
                tipo_plan=plan,
                valor_pagado=form.cleaned_data['valor_pagado'],
                metodo_pago=form.cleaned_data['metodo_pago'],
                valor_efectivo=form.cleaned_data.get('valor_efectivo'),
                valor_consignacion=form.cleaned_data.get('valor_consignacion'),
                referencia_consignacion=form.cleaned_data.get('referencia_consignacion', ''),
                observacion=form.cleaned_data.get('observacion', ''),
            )

            precios_dinamicos = get_plan_precios()
            is_ajustado = renovacion.valor_pagado != precios_dinamicos.get(plan)
            MovimientoCaja.objects.create(
                caja=caja_abierta,
                tipo='INGRESO',
                descripcion=f'Renovación: {usuario.nombre}',
                valor=renovacion.valor_pagado,
                metodo_pago=renovacion.metodo_pago,
                usuario=usuario,
                es_ajustado=is_ajustado,
                observacion=renovacion.observacion if is_ajustado else ''
            )
            registrar_accion_admin(request.user, renovacion, ADDITION, f"Renovación de membresía. Plan: {plan}. Valor: ${renovacion.valor_pagado:,.0f}")

            messages.success(request, f'Membresía renovada correctamente para {usuario.nombre}.')
            return redirect('detalle_usuario', pk=pk)
    else:
        form = RenovacionForm(es_admin=es_admin)

    return render(request, 'gym/usuarios/renovar.html', {
        'form':        form,
        'usuario':     usuario,
        'precios_dict': get_plan_precios(),
        'es_admin':    es_admin,
    })


@login_required
def registrar_visita(request, pk):
    usuario = get_object_or_404(UsuarioGym, pk=pk)
    if request.method == 'POST':
        membresia = usuario.membresias.filter(
            activa=True, visitas_restantes__gt=0
        ).first()
        if membresia:
            hoy = date.today()
            ya_registrada = membresia.visitas.filter(fecha=hoy).exists()
            es_ajuste = request.POST.get('es_ajuste') == '1'
            justificacion = request.POST.get('justificacion', '').strip()

            if ya_registrada and not (es_ajuste and justificacion):
                messages.error(request, 'Ya se registró una visita hoy. Debes justificar si deseas registrar otra.')
                return redirect('detalle_usuario', pk=pk)

            membresia.visitas_restantes -= 1
            membresia.save()
            
            VisitaValera.objects.create(
                membresia=membresia,
                es_ajuste=ya_registrada,
                justificacion=justificacion if ya_registrada else ''
            )
            
            registrar_accion_admin(request.user, membresia, CHANGE, f"Visita registrada. Visitas restantes: {membresia.visitas_restantes}")
            messages.success(request, f'Visita registrada. Quedan {membresia.visitas_restantes} visita(s).')
        else:
            messages.error(request, 'No hay valera activa con visitas disponibles.')
    return redirect('detalle_usuario', pk=pk)


# ─── Alertas ─────────────────────────────────────────────────────────────────

@login_required
def alertas(request):
    hoy       = date.today()
    en_5_dias = hoy + timedelta(days=5)

    vencidos = Membresia.objects.filter(
        activa=True, fecha_vencimiento__lt=hoy
    ).select_related('usuario').order_by('fecha_vencimiento')

    por_vencer = Membresia.objects.filter(
        activa=True, fecha_vencimiento__range=(hoy, en_5_dias)
    ).select_related('usuario').order_by('fecha_vencimiento')

    valeras_agotadas = Membresia.objects.filter(
        activa=True, visitas_restantes=0, fecha_vencimiento__isnull=True
    ).select_related('usuario')
    
    usuarios_cumple = UsuarioGym.objects.filter(fecha_nacimiento__isnull=False)
    cumpleanos_hoy = []
    proximos_cumpleanos = []
    
    for u in usuarios_cumple:
        try:
            cumple_este_ano = date(hoy.year, u.fecha_nacimiento.month, u.fecha_nacimiento.day)
        except ValueError:
            # Para los nacidos el 29 de febrero en años no bisiestos
            cumple_este_ano = date(hoy.year, 3, 1)
        
        if cumple_este_ano < hoy:
            try:
                cumple_este_ano = date(hoy.year + 1, u.fecha_nacimiento.month, u.fecha_nacimiento.day)
            except ValueError:
                cumple_este_ano = date(hoy.year + 1, 3, 1)
                
        dias_faltantes = (cumple_este_ano - hoy).days
        if dias_faltantes == 0:
            cumpleanos_hoy.append(u)
        elif 1 <= dias_faltantes <= 7:
            u.dias_faltantes = dias_faltantes
            u.fecha_cumple = cumple_este_ano
            proximos_cumpleanos.append(u)

    cumpleanos_hoy.sort(key=lambda x: x.nombre)
    proximos_cumpleanos.sort(key=lambda x: x.dias_faltantes)

    # Nuevos usuarios hoy
    nuevos_usuarios_hoy = UsuarioGym.objects.filter(is_active=True, fecha_registro=hoy)

    # Aniversarios hoy y Sugeridos desactivar
    usuarios_activos = UsuarioGym.objects.filter(is_active=True).prefetch_related('membresias', 'renovaciones', 'membresias__visitas')
    aniversarios_hoy = []
    sugeridos_desactivar = []
    limite_inactividad = hoy - timedelta(days=90)
    
    for u in usuarios_activos:
        # Aniversarios
        anios = hoy.year - u.fecha_registro.year
        if anios > 0 and u.fecha_registro.month == hoy.month and u.fecha_registro.day == hoy.day:
            u.tiempo_texto = f"{anios} año" if anios == 1 else f"{anios} años"
            aniversarios_hoy.append(u)
            
        # Inactividad
        has_valid_membresia = False
        fechas_actividad = [u.fecha_registro]
        for m in u.membresias.all():
            fechas_actividad.append(m.fecha_inicio)
            if m.fecha_vencimiento:
                fechas_actividad.append(m.fecha_vencimiento)
                if m.activa and m.fecha_vencimiento >= hoy:
                    has_valid_membresia = True
            else:
                if m.activa and m.visitas_restantes and m.visitas_restantes > 0:
                    has_valid_membresia = True
            for v in m.visitas.all():
                fechas_actividad.append(v.fecha)
        for r in u.renovaciones.all():
            fechas_actividad.append(r.fecha_renovacion)
            
        u.fecha_ultima_vez = max(fechas_actividad) if fechas_actividad else u.fecha_registro
        if not has_valid_membresia and u.fecha_ultima_vez < limite_inactividad:
            sugeridos_desactivar.append(u)

    plantillas = get_plantillas_wa()
    
    cumpleanos_count = len(cumpleanos_hoy) + len(proximos_cumpleanos)
    nuevos_y_aniversarios_count = nuevos_usuarios_hoy.count() + len(aniversarios_hoy)
    sugeridos_count = len(sugeridos_desactivar)
    
    total_alertas = (
        vencidos.count() + por_vencer.count() + valeras_agotadas.count() + 
        cumpleanos_count + nuevos_y_aniversarios_count + sugeridos_count
    )

    return render(request, 'gym/alertas.html', {
        'vencidos':         vencidos,
        'por_vencer':       por_vencer,
        'valeras_agotadas': valeras_agotadas,
        'cumpleanos_hoy':   cumpleanos_hoy,
        'proximos_cumpleanos': proximos_cumpleanos,
        'nuevos_usuarios_hoy': nuevos_usuarios_hoy,
        'aniversarios_hoy': aniversarios_hoy,
        'sugeridos_desactivar': sugeridos_desactivar,
        'cumpleanos_count': cumpleanos_count,
        'nuevos_y_aniversarios_count': nuevos_y_aniversarios_count,
        'sugeridos_count': sugeridos_count,
        'total_alertas':    total_alertas,
        'plantillas':       plantillas,
    })


# ─── Tarifas ─────────────────────────────────────────────────────────────────

@login_required
def tarifas(request):
    from .models import Tarifa, get_plan_choices
    get_plan_choices()
    tarifas_info = []
    for t in Tarifa.objects.filter(activo=True).order_by('precio'):
        duracion_str = f"{t.duracion_dias} días" if t.duracion_dias else f"{t.visitas_incluidas or 15} visitas"
        if t.duracion_dias == 1:
            duracion_str = "1 día"
            
        tarifas_info.append({
            'nombre': t.nombre,
            'precio': int(t.precio),
            'duracion': duracion_str,
            'codigo': t.codigo
        })
        
    return render(request, 'gym/tarifas.html', {
        'tarifas': tarifas_info
    })


# ─── Caja Diaria ─────────────────────────────────────────────────────────────

from django.utils import timezone

@login_required
def gestion_caja(request):
    caja_abierta = CajaDiaria.objects.filter(estado='ABIERTA').first()
    
    # Procesar Formularios
    if request.method == 'POST':
        if 'abrir_caja' in request.POST:
            form_abrir = AbrirCajaForm(request.POST)
            if form_abrir.is_valid() and not caja_abierta:
                base = form_abrir.cleaned_data['monto_base']
                caja_abierta = CajaDiaria.objects.create(monto_base=base, estado='ABIERTA')
                registrar_accion_admin(request.user, caja_abierta, ADDITION, f"Caja abierta con base: ${base:,.0f}")
                MovimientoCaja.objects.create(
                    caja=caja_abierta, tipo='BASE', descripcion='Monto base de apertura',
                    valor=base, metodo_pago='EFECTIVO',
                    usuario=request.user.usuariogym if hasattr(request.user, 'usuariogym') else None
                )
                messages.success(request, 'Caja abierta correctamente.')
                return redirect('gestion_caja')
        
        elif 'registrar_gasto' in request.POST:
            form_gasto = GastoForm(request.POST)
            if form_gasto.is_valid() and caja_abierta:
                desc = form_gasto.cleaned_data['descripcion']
                val = form_gasto.cleaned_data['valor']
                mov = MovimientoCaja.objects.create(
                    caja=caja_abierta, tipo='GASTO',
                    descripcion=desc,
                    valor=val,
                    metodo_pago='EFECTIVO'
                )
                registrar_accion_admin(request.user, mov, ADDITION, f"Gasto registrado: {desc} por ${val:,.0f}")
                messages.success(request, 'Gasto registrado.')
                return redirect('gestion_caja')

    form_abrir = AbrirCajaForm()
    form_gasto = GastoForm()
    
    movimientos = []
    totales = {'efectivo': 0, 'consignacion': 0, 'gastos': 0, 'acumulado': 0}
    
    if caja_abierta:
        movimientos = caja_abierta.movimientos.all().select_related('usuario')
        totales = caja_abierta.get_totales()

    # Historial de Cajas
    fecha_filtro = request.GET.get('fecha')
    historial_query = CajaDiaria.objects.filter(estado='CERRADA').prefetch_related('movimientos')
    if fecha_filtro:
        historial_query = historial_query.filter(fecha_apertura__date=fecha_filtro)
    
    historial_cajas = historial_query.order_by('-fecha_apertura')[:5]
    for c in historial_cajas:
        c.totales_calc = c.get_totales()

    from django.utils import timezone
    from .models import NotaRecordatorio
    from django.db.models import F
    notas_activas = NotaRecordatorio.objects.all().order_by(F('fecha_accion').asc(nulls_last=True))

    return render(request, 'gym/caja/dashboard.html', {
        'notas': notas_activas,
        'hoy_date': timezone.now().date(),
        'caja': caja_abierta,
        'movimientos': movimientos,
        'totales': totales,
        'form_abrir': form_abrir,
        'form_gasto': form_gasto,
        'historial_cajas': historial_cajas,
        'fecha_filtro': fecha_filtro or '',
    })


@login_required
def reporte_caja(request):
    """Vista de reporte imprimible (PDF) para día, semana o mes."""
    from django.db.models import Sum, Count
    from datetime import datetime

    hoy = date.today()
    periodo = request.GET.get('periodo', 'dia')  # dia | semana | mes
    desde_str = request.GET.get('desde')
    hasta_str = request.GET.get('hasta')
    rango_texto = ''

    if desde_str and hasta_str:
        try:
            inicio = datetime.strptime(desde_str, '%Y-%m-%d').date()
            fin = datetime.strptime(hasta_str, '%Y-%m-%d').date()
            if inicio == fin:
                titulo = f"Reporte del Día — {inicio.strftime('%d/%m/%Y')}"
                periodo = 'dia'
                rango_texto = inicio.strftime('%d/%m/%Y')
            else:
                titulo = f"Reporte Personalizado — {inicio.strftime('%d/%m/%Y')} al {fin.strftime('%d/%m/%Y')}"
                periodo = 'personalizado'
                rango_texto = f"{inicio.strftime('%d/%m/%Y')} - {fin.strftime('%d/%m/%Y')}"
        except ValueError:
            inicio = hoy
            fin = hoy
            titulo = f"Reporte del Día — {hoy.strftime('%d/%m/%Y')}"
            periodo = 'dia'
    elif periodo == 'semana':
        # Lunes de la semana actual
        inicio = hoy - timedelta(days=hoy.weekday())
        fin = inicio + timedelta(days=6)
        titulo = f"Reporte Semanal — {inicio.strftime('%d/%m/%Y')} al {fin.strftime('%d/%m/%Y')}"
    elif periodo == 'mes':
        inicio = hoy.replace(day=1)
        # Último día del mes
        if hoy.month == 12:
            fin = hoy.replace(day=31)
        else:
            fin = hoy.replace(month=hoy.month + 1, day=1) - timedelta(days=1)
        titulo = f"Reporte Mensual — {hoy.strftime('%B %Y').capitalize()}"
    else:
        inicio = hoy
        fin = hoy
        titulo = f"Reporte del Día — {hoy.strftime('%d/%m/%Y')}"

    # Cajas del período
    cajas = CajaDiaria.objects.filter(
        fecha_apertura__date__gte=inicio,
        fecha_apertura__date__lte=fin,
    ).prefetch_related('movimientos__usuario').order_by('fecha_apertura')

    # Enriquecer cada caja con sus totales
    cajas_data = []
    totales_periodo = {'efectivo': 0, 'consignacion': 0, 'gastos': 0, 'acumulado': 0, 'base': 0}
    for c in cajas:
        t = c.get_totales()
        ventas = c.movimientos.exclude(tipo__in=['GASTO', 'BASE']).select_related('usuario')
        gastos = c.movimientos.filter(tipo='GASTO').select_related('usuario')
        cajas_data.append({
            'caja': c,
            'totales': t,
            'ventas': ventas,
            'gastos': gastos,
        })
        totales_periodo['efectivo'] += t.get('efectivo', 0)
        totales_periodo['consignacion'] += t.get('consignacion', 0)
        totales_periodo['gastos'] += t.get('gastos', 0)
        totales_periodo['base'] += c.monto_base

    totales_periodo['acumulado'] = (
        totales_periodo['base'] +
        totales_periodo['efectivo'] +
        totales_periodo['consignacion'] -
        totales_periodo['gastos']
    )

    # Membresías vencidas hoy o en el periodo
    vencidas = Membresia.objects.filter(
        activa=True,
        fecha_vencimiento__gte=inicio,
        fecha_vencimiento__lte=fin,
    ).select_related('usuario').order_by('fecha_vencimiento')

    # Membresías próximas a vencer (próximos 7 días desde hoy)
    proximas = Membresia.objects.filter(
        activa=True,
        fecha_vencimiento__gt=hoy,
        fecha_vencimiento__lte=hoy + timedelta(days=7),
    ).select_related('usuario').order_by('fecha_vencimiento')

    return render(request, 'gym/caja/reporte.html', {
        'titulo': titulo,
        'periodo': periodo,
        'inicio': inicio,
        'fin': fin,
        'hoy': hoy,
        'desde': desde_str if (desde_str and hasta_str) else '',
        'hasta': hasta_str if (desde_str and hasta_str) else '',
        'rango_texto': rango_texto,
        'cajas_data': cajas_data,
        'totales_periodo': totales_periodo,
        'vencidas': vencidas,
        'proximas': proximas,
    })


@login_required
def detalle_caja(request, pk):
    caja = get_object_or_404(CajaDiaria, pk=pk)
    movimientos = caja.movimientos.all().select_related('usuario')
    totales = caja.get_totales()
    
    return render(request, 'gym/caja/detalle.html', {
        'caja': caja,
        'movimientos': movimientos,
        'totales': totales,
    })


@login_required
def cerrar_caja(request):
    if request.method == 'POST':
        caja_abierta = CajaDiaria.objects.filter(estado='ABIERTA').first()
        if caja_abierta:
            # 1. Cerrar caja actual
            caja_abierta.estado = 'CERRADA'
            caja_abierta.fecha_cierre = timezone.now()
            caja_abierta.save()
            totales = caja_abierta.get_totales()
            registrar_accion_admin(request.user, caja_abierta, CHANGE, f"Caja cerrada. Total acumulado: ${totales['acumulado']:,.0f}")
            
            # 2. Abrir nueva caja obligatoriamente
            monto_nuevo = request.POST.get('monto_base_nueva', 0)
            try:
                monto_nuevo = Decimal(monto_nuevo)
            except:
                monto_nuevo = Decimal('0')
                
            nueva_caja = CajaDiaria.objects.create(monto_base=monto_nuevo, estado='ABIERTA')
            registrar_accion_admin(request.user, nueva_caja, ADDITION, f"Nueva caja abierta tras cierre con base: ${monto_nuevo:,.0f}")
            
            # Registrar movimiento base de la nueva caja
            MovimientoCaja.objects.create(
                caja=nueva_caja,
                tipo='BASE',
                descripcion='Monto base (Apertura tras cierre)',
                valor=monto_nuevo,
                metodo_pago='EFECTIVO',
                usuario=request.user.usuariogym if hasattr(request.user, 'usuariogym') else None
            )
            
            messages.success(request, f'Caja #{caja_abierta.id} cerrada correctamente. Se ha abierto la Caja #{nueva_caja.id} con una base de ${monto_nuevo:,.0f}.')
            
    return redirect('gestion_caja')


# ─── Estadísticas ─────────────────────────────────────────────────────────────

@login_required
def estadisticas_dashboard(request):
    # Verificar si está autorizado en sesión
    if not request.session.get('estadisticas_autorizado'):
        if request.method == 'POST':
            password_ingresado = request.POST.get('password', '').strip()
            from .models import get_clave_estadisticas
            if password_ingresado == get_clave_estadisticas():
                request.session['estadisticas_autorizado'] = True
                from django.shortcuts import redirect
                return redirect('estadisticas_dashboard')
            else:
                return render(request, 'gym/estadisticas_acceso.html', {
                    'error': 'Contraseña incorrecta. Inténtalo de nuevo.'
                })
        else:
            return render(request, 'gym/estadisticas_acceso.html')

    from django.db.models import Sum, Count, Max

    hoy = date.today()
    inicio_mes = hoy.replace(day=1)

    # ── KPIs básicos ─────────────────────────────────────────────────────────
    total_usuarios = UsuarioGym.objects.count()

    usuarios_con_membresia = UsuarioGym.objects.prefetch_related('membresias').all()
    activos = 0
    vencidos = 0
    por_vencer = 0
    sin_membresia = 0
    en_riesgo_lista = []
    for u in usuarios_con_membresia:
        estado = u.estado_membresia
        if estado in ('ACTIVO', 'POR_VENCER', 'VALERA_ACTIVA'):
            activos += 1
        if estado == 'VENCIDO':
            vencidos += 1
        if estado == 'POR_VENCER':
            por_vencer += 1
        if estado == 'SIN_MEMBRESIA':
            sin_membresia += 1
        m = u.membresia_activa
        if estado in ('VENCIDO', 'POR_VENCER') and m and m.fecha_vencimiento:
            dias = (hoy - m.fecha_vencimiento).days if estado == 'VENCIDO' else 0
            if dias > 30:
                riesgo = 'Alto'
            elif dias > 7:
                riesgo = 'Medio'
            else:
                riesgo = 'Bajo'
            en_riesgo_lista.append({
                'nombre': u.nombre,
                'estado': estado,
                'dias': dias,
                'riesgo': riesgo,
                'pk': u.pk,
            })

    en_riesgo_lista = sorted(en_riesgo_lista, key=lambda x: x['dias'], reverse=True)[:10]

    nuevos_mes = UsuarioGym.objects.filter(fecha_registro__gte=inicio_mes).count()

    ingresos_mes = Renovacion.objects.filter(
        fecha_renovacion__gte=inicio_mes
    ).aggregate(total=Sum('valor_pagado'))['total'] or 0

    hace_90 = hoy - timedelta(days=90)
    renovados_90 = Renovacion.objects.filter(
        fecha_renovacion__gte=hace_90
    ).values('usuario').distinct().count()
    tasa_renovacion = round((renovados_90 / total_usuarios * 100), 1) if total_usuarios > 0 else 0

    # ── Evolución mensual (últimos 12 meses) ──────────────────────────────────
    meses_labels = []
    meses_ingresos = []
    meses_nuevos = []
    meses_renovaciones = []
    meses_abandonos = []

    for i in range(11, -1, -1):
        mes_offset = hoy.month - i
        if mes_offset <= 0:
            mes = mes_offset + 12
            anio = hoy.year - 1
        else:
            mes = mes_offset
            anio = hoy.year
        inicio = date(anio, mes, 1)
        fin_mes = mes + 1 if mes < 12 else 1
        fin_anio = anio if mes < 12 else anio + 1
        fin = date(fin_anio, fin_mes, 1)

        meses_labels.append(inicio.strftime('%b %y'))
        ingreso = Renovacion.objects.filter(
            fecha_renovacion__gte=inicio, fecha_renovacion__lt=fin
        ).aggregate(total=Sum('valor_pagado'))['total'] or 0
        meses_ingresos.append(float(ingreso))
        meses_nuevos.append(
            UsuarioGym.objects.filter(fecha_registro__gte=inicio, fecha_registro__lt=fin).count()
        )
        meses_renovaciones.append(
            Renovacion.objects.filter(fecha_renovacion__gte=inicio, fecha_renovacion__lt=fin).count()
        )
        meses_abandonos.append(
            UsuarioGym.objects.annotate(ultima_fecha=Max('membresias__fecha_vencimiento'))
            .filter(ultima_fecha__gte=inicio, ultima_fecha__lt=fin).count()
        )

    # ── Planes más usados ─────────────────────────────────────────────────────
    planes_raw = (
        Membresia.objects.values('tipo_plan')
        .annotate(total=Count('id'))
        .order_by('-total')[:6]
    )
    plan_nombres = dict(PLAN_CHOICES)
    planes_labels = [plan_nombres.get(p['tipo_plan'], p['tipo_plan']) for p in planes_raw]
    planes_valores = [p['total'] for p in planes_raw]

    # ── Insight mes más fuerte ────────────────────────────────────────────────
    if meses_ingresos and max(meses_ingresos) > 0:
        idx_mejor = meses_ingresos.index(max(meses_ingresos))
        mes_estrella = meses_labels[idx_mejor]
        ingreso_estrella = int(meses_ingresos[idx_mejor])
    else:
        mes_estrella = '—'
        ingreso_estrella = 0

    # ── Usuarios Antiguos y Recientes ─────────────────────────────────────────
    usuarios_antiguos = list(UsuarioGym.objects.all().order_by('fecha_registro')[:5])
    usuarios_recientes = list(UsuarioGym.objects.all().order_by('-fecha_registro')[:5])
    
    # ── Métodos de Pago ───────────────────────────────────────────────────────
    from .models import METODO_PAGO_CHOICES
    metodos_raw = Renovacion.objects.values('metodo_pago').annotate(total=Count('id')).order_by('-total')
    metodo_nombres = dict(METODO_PAGO_CHOICES)
    metodos_labels = [metodo_nombres.get(m['metodo_pago'], m['metodo_pago']) for m in metodos_raw]
    metodos_valores = [m['total'] for m in metodos_raw]

    context = {
        'kpis': {
            'total': total_usuarios,
            'activos': activos,
            'vencidos': vencidos,
            'por_vencer': por_vencer,
            'sin_membresia': sin_membresia,
            'nuevos_mes': nuevos_mes,
            'ingresos_mes': int(ingresos_mes),
            'tasa_renovacion': tasa_renovacion,
        },
        'chart_meses_labels': json.dumps(meses_labels),
        'chart_ingresos': json.dumps(meses_ingresos),
        'chart_nuevos': json.dumps(meses_nuevos),
        'chart_renovaciones': json.dumps(meses_renovaciones),
        'chart_abandonos': json.dumps(meses_abandonos),
        'chart_planes_labels': json.dumps(planes_labels),
        'chart_planes_valores': json.dumps(planes_valores),
        'chart_metodos_labels': json.dumps(metodos_labels),
        'chart_metodos_valores': json.dumps(metodos_valores),
        'en_riesgo': en_riesgo_lista,
        'mes_estrella': mes_estrella,
        'ingreso_estrella': ingreso_estrella,
        'usuarios_antiguos': usuarios_antiguos,
        'usuarios_recientes': usuarios_recientes,
    }
    return render(request, 'gym/estadisticas.html', context)

from django.http import JsonResponse
from django.views.decorators.http import require_POST
import json
from .models import NotaRecordatorio

@login_required
@require_POST
def crear_nota(request):
    try:
        data = json.loads(request.body)
        nota = NotaRecordatorio.objects.create(
            texto=data.get('texto', ''),
            fecha_accion=data.get('fecha_accion') or None
        )
        return JsonResponse({'status': 'ok', 'id': nota.id})
    except Exception as e:
        return JsonResponse({'status': 'error', 'msg': str(e)}, status=400)

@login_required
@require_POST
def eliminar_nota(request, nota_id):
    try:
        nota = NotaRecordatorio.objects.get(id=nota_id)
        nota.delete()
        return JsonResponse({'status': 'ok'})
    except NotaRecordatorio.DoesNotExist:
        return JsonResponse({'status': 'error', 'msg': 'No existe'}, status=404)

@login_required
@require_POST
def editar_nota(request, nota_id):
    try:
        nota = NotaRecordatorio.objects.get(id=nota_id)
        data = json.loads(request.body)
        nota.texto = data.get('texto', nota.texto)
        nota.fecha_accion = data.get('fecha_accion') or None
        nota.save()
        return JsonResponse({'status': 'ok'})
    except NotaRecordatorio.DoesNotExist:
        return JsonResponse({'status': 'error', 'msg': 'No existe'}, status=404)

@login_required
@require_POST
def editar_nota(request, nota_id):
    try:
        nota = NotaRecordatorio.objects.get(id=nota_id)
        data = json.loads(request.body)
        nota.texto = data.get('texto', nota.texto)
        nota.fecha_accion = data.get('fecha_accion') or None
        nota.save()
        return JsonResponse({'status': 'ok'})
    except NotaRecordatorio.DoesNotExist:
        return JsonResponse({'status': 'error', 'msg': 'No existe'}, status=404)

from django.core import signing
from django.shortcuts import render, redirect
from datetime import datetime
from gym.models import ConfiguracionGym

def ingresar_licencia(request):
    error = None
    if request.method == 'POST':
        codigo = request.POST.get('codigo', '').strip()
        try:
            data = signing.loads(codigo, salt='gym_licencia')
            fecha_str = data.get('vencimiento')
            if fecha_str:
                nueva_fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
                config = ConfiguracionGym.objects.first()
                if not config:
                    config = ConfiguracionGym.objects.create()
                config.fecha_vencimiento_licencia = nueva_fecha
                config.save()
                return redirect('dashboard')
            else:
                error = "Código inválido o formato incorrecto."
        except signing.BadSignature:
            error = "El código ingresado es incorrecto o ha sido alterado."
        except Exception as e:
            error = "Ocurrió un error al procesar el código."

    return render(request, 'gym/licencia.html', {'error': error})
