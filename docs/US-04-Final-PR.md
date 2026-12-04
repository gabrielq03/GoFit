## Historia de usuario

US-04 — Consultar, editar y cancelar membresías. Refs #46.

## Resultado

Permite consultar el historial y vigencia, corregir fechas y precio y registrar
una cancelación con fecha efectiva inclusiva. Los cambios cancelan lógicamente
solo las reservas futuras que pierden cobertura; historial y aforo se conservan.
Membresía y reservas comparten una transacción con rollback ante errores.

## Subtareas

- US-04.1: #56, Refs #51.
- US-04.2: #57, Refs #52.
- US-04.3: #58, Refs #53.
- US-04.4: #59, Refs #54.
- US-04.5: #60, Refs #55.

## Validación

La rama final de la cadena tiene 105 pruebas superadas con PostgreSQL 16.16
aislado, sin fallos ni omisiones. Incluyen persistencia, migraciones con datos
antiguos, restricciones SQL, solapes, cancelación programada, plazas y rollback.
CI verificada en la rama final con Python 3.12 y PostgreSQL 16.

Repetir la suite y comprobar Actions sobre la rama de integración después de
fusionar manualmente las cinco subtareas. No aceptar esta PR solo con la
validación de una rama anterior.

## Base de datos y dependencias

Las migraciones 03 y 04 son aditivas y se han probado únicamente en bases aisladas.
Requieren aprobación del equipo antes de aplicarlas en Supabase y deben preceder
al despliegue del modelo nuevo. US-05 #7, US-10 #10 y US-11 #11 siguen pendientes.
Su integración debe respetar cobertura efectiva, cancelación lógica, cálculo de
plazas y bloqueo del socio; ver `docs/US-04-Implementation-Report.md`.

La dependencia transitiva `opentelemetry-api` se fija a 1.45.2 para evitar una
incompatibilidad con FastAPI, reproducida incluso en el commit base de develop.

## Checklist de aceptación final

- [ ] Cinco PR revisados, aprobados e integrados manualmente.
- [ ] Dependencias y contratos de US-05/10/11 resueltos.
- [ ] Migraciones revisadas y despliegue coordinado.
- [ ] Suite completa y CI de la integración en verde.
- [ ] Swagger revisado por el Product Owner.
- [ ] Revisión y aprobación humana de esta PR final.

No activar auto-merge ni cerrar automáticamente la historia.
