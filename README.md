# The Brother's Gym — Sistema ERP de Membresías, Caja y Auditoría

**Autor:** Ing. Johan Snayder Rozo Peña (COPNIA `151122-0825179 STD`)  
**Stack Técnico:** Python · Django · Tailwind CSS · ApexCharts · Flatpickr · jsPDF · OpenPyXL

---

## Descripción General

Sistema de administración integral para centros de acondicionamiento físico. Controla membresías por vigencia de calendario y valeras por visitas, cuadre diario de caja (efectivo, consignación y mixto), analítica financiera protegida por sesión, alertas de vencimiento y cumpleaños, tarifas dinámicas y comando ETL de migración desde Excel.

---

## Seguridad y Configuración

Este repositorio ha sido sanitizado para su publicación:
- Las bases de datos locales (`*.sqlite3`), respaldos de operación y credenciales privadas (`.env`) están excluidas mediante `.gitignore`.
- Para ejecutar en entorno de desarrollo, cree un entorno virtual (`python -m venv venv`), instale dependencias y ejecute las migraciones estándar.
