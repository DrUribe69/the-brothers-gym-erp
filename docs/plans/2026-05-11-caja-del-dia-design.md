# Diseño: Gestión de Caja del Día
**Fecha:** 2026-05-11

## Objetivo
Implementar un sistema de control de caja ("Caja del Día") que permita llevar un registro estricto de los ingresos diarios (renovaciones) y egresos (gastos), garantizando que todos los pagos se relacionen con una caja abierta.

## Arquitectura (Opción 1: Tabla Unificada)
Se crearán dos nuevos modelos para centralizar la información y facilitar los cálculos en tiempo real.

### Modelos de Datos
1. **CajaDiaria**
   - `fecha_apertura` (DateTimeField)
   - `fecha_cierre` (DateTimeField, nullable)
   - `monto_base` (DecimalField)
   - `estado` (choices: ABIERTA, CERRADA)

2. **MovimientoCaja**
   - FK → `CajaDiaria`
   - `tipo` (choices: BASE, INGRESO, GASTO)
   - `descripcion` (CharField)
   - `valor` (DecimalField)
   - `metodo_pago` (choices: EFECTIVO, CONSIGNACION, MIXTO, N/A para base)
   - `hora` (DateTimeField, auto_now_add)
   - FK → `UsuarioGym` (nullable, para saber a quién se le renovó)

## Reglas de Negocio
- **Validación de Cobros:** Al intentar procesar una `Renovacion`, el sistema comprobará si existe una `CajaDiaria` con estado `ABIERTA`. Si no existe, se lanzará un error bloqueante impidiendo el guardado.
- **Automatización:** Se usará lógica directa en la vista de cobro (o un signal) para generar automáticamente un `MovimientoCaja` tipo INGRESO cada vez que se renueve una mensualidad.
- **Gastos Autocontables:** Los movimientos tipo GASTO restan del total general y se visualizarán siempre restando sobre el cálculo de cierre.

## Interfaz de Usuario (UI Premium)
Se rediseñará la referencia enviada para llevarla a un nivel profesional y "premium" utilizando Tailwind CSS:
- **Barra Lateral:** Nuevo ítem "Caja".
- **Dashboard Principal:**
  - Tarjetas (Cards) con métricas rápidas (Total en Caja, Total Gastos, Base).
  - Tabla de movimientos con diseño moderno (sombras suaves, tipografía clara). Los gastos se renderizarán destacándose en **rojo** para fácil visualización.
  - Bloque flotante/fijo con el "Total Acumulado".
- **Modales/Formularios:** Interfaz rápida para "Abrir Caja" y "Agregar Gasto" sin salir de la página principal (o vistas sencillas pero muy pulidas).
