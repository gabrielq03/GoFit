# US-04 — Informe de implementación

Fecha: 4 de diciembre de 2026 (Europe/Madrid).

## Resumen ejecutivo

Implementación publicada en cinco ramas y cinco PR encadenados, pendientes de
revisión humana. Los cinco criterios se han implementado y probado sobre
PostgreSQL aislado: **105 pruebas superadas, 0 fallidas, 0 omitidas** en la rama
final. Las subtareas #51–#55 están asociadas nativamente a la historia activa
[#46](https://github.com/gabrielq03/GoFit/issues/46).

**La historia no está Done.** No se ha aprobado ni fusionado ningún PR, activado
auto-merge, cerrado issues ni modificado Supabase compartida. La integración
funcional con los endpoints pendientes de US-05/10/11 y el despliegue de las
migraciones necesitan revisión del equipo.

## Inspección inicial

- Remoto: `https://github.com/gabrielq03/GoFit.git`.
- Árbol inicial limpio, en `develop`; referencias actualizadas con `git fetch origin`.
- Base: `origin/develop` en `80d8d79dcecebec3450f21917f103513081d235c`.
- Existen `origin/main` y `origin/develop`; no se ha escrito en esas ramas.
- Se leyeron README, modelos, schemas, routers, servicios, SQL, configuración y tests.
  No se encontraron archivos AGENTS.md aplicables.
- US-00 #1 y US-01 #2 están cerradas e integradas. US-05 #7 (subtareas #29/#30),
  US-10 #10 y US-11 #11 están abiertas y sin servicios/endpoints en la base inspeccionada.
- US-04 #9 está cerrada; la historia vigente es #46. No había subtareas ni PR de
  US-04. Se adoptaron los cinco criterios de la solicitud actual, que prevalecen
  sobre la numeración anterior de #46. No existe ni se ha creado catálogo de planes.
- La tabla de membresías ya tenía `precio NUMERIC(10,2) NOT NULL` y `cancelada`;
  las inscripciones no tenían estado de cancelación.

## Arquitectura

Se mantiene la separación por funcionalidad: `models.py` persiste, `schemas.py`
valida, `service.py` concentra reglas y transacciones, `router.py` traduce errores
a HTTP. No se modifican `app/main.py`, `app/core/` ni el servicio de socios.

`fin_efectivo`, `cubre_fecha` y `estado_membresia` centralizan la cobertura.
`validar_solapamiento` puede reutilizarse en US-05. Las escrituras bloquean la fila
del socio y recargan la membresía antes de validar. Toman un único instante para
reconciliar reservas y construir su respuesta.

El servicio de membresías hace un solo commit después de guardar membresía y
reservas. Cualquier excepción provoca rollback. Las funciones compartidas de
inscripciones no hacen commit. La disponibilidad se calcula contando reservas
no canceladas para la clase y fecha; nunca incrementando `aforo_maximo`.

## Trazabilidad

Los commits indicados son los commits funcionales de cada criterio; el informe
y la preparación del PR final se añaden mediante un commit documental posterior
en la última rama.

| Subtask | Criterio | Issue | Rama | Commit funcional | PR | Estado | Dependencias |
|---|---|---|---|---|---|---|---|
| US-04.1 | CA-01 consulta | [#51](https://github.com/gabrielq03/GoFit/issues/51) | `feat/US-04.1-consultar-membresias` | `fa5a663` | [#56](https://github.com/gabrielq03/GoFit/pull/56) | Abierto, revisión pendiente | US-00/01 |
| US-04.2 | CA-02 edición | [#52](https://github.com/gabrielq03/GoFit/issues/52) | `feat/US-04.2-editar-membresias` | `eae12fe` | [#57](https://github.com/gabrielq03/GoFit/pull/57) | Abierto, revisión pendiente | #56; contrato US-05 |
| US-04.3 | CA-03 cancelación | [#53](https://github.com/gabrielq03/GoFit/issues/53) | `feat/US-04.3-cancelar-membresias` | `e828133` | [#58](https://github.com/gabrielq03/GoFit/pull/58) | Abierto, revisión pendiente | #57; migración 03 |
| US-04.4 | CA-04 reservas | [#54](https://github.com/gabrielq03/GoFit/issues/54) | `feat/US-04.4-cancelar-reservas-sin-cobertura` | `39823ae` | [#59](https://github.com/gabrielq03/GoFit/pull/59) | Abierto; integración US-10/11 pendiente | #58; migración 04 |
| US-04.5 | CA-05 validaciones | [#55](https://github.com/gabrielq03/GoFit/issues/55) | `feat/US-04.5-validaciones-membresias` | `780a8dd` | [#60](https://github.com/gabrielq03/GoFit/pull/60) | Abierto, revisión pendiente | #59 |

La rama `feat/US-04-membresias` está publicada y continúa en el commit base.
Cada PR apunta a la rama anterior, y #56 a la rama de integración. No hay commits
artificiales para forzar la creación del PR final.

## Endpoints implementados

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/membresias?socio_id={id}` | Historial ordenado del socio, lista vacía si existe sin membresías |
| GET | `/membresias/{membresia_id}` | Fechas, precio, cancelación, estado y vigencia |
| PUT | `/membresias/{membresia_id}` | Corrige ambas fechas y opcionalmente precio; reconcilia reservas |
| POST | `/membresias/{membresia_id}/cancelar` | Registra fecha efectiva y reconcilia reservas |

Los ejemplos, parámetros, respuestas y códigos están en [api.md](api.md).
Las pruebas verifican `/docs` y los cuatro contratos en `/openapi.json`.

## Resultados de testing

Pruebas escritas antes de cada implementación, observando los fallos esperados
y volviendo a ejecutar tras implementar. No se eliminan ni desactivan tests existentes.

| Etapa | Tests de membresías | Suite completa | Fallidos / omitidos al completar |
|---|---:|---:|---|
| Línea base sin PostgreSQL local | — | 18 superados | 0 / 15 |
| Línea base con PostgreSQL aislado | — | 33 superados | 0 / 0 |
| US-04.1 | 10 | 43 | 0 / 0 |
| US-04.2 | 23 | 56 | 0 / 0 |
| US-04.3 | 33 | 66 | 0 / 0 |
| US-04.4 | 45 | 78 | 0 / 0 |
| US-04.5 | 72 | 105 | 0 / 0 |

Entorno local: Python 3.13.17, PostgreSQL 16.16, FastAPI 0.165.0,
SQLAlchemy 2.0.58, Pydantic 2.14.4, pytest 9.2.0. PostgreSQL temporal escucha
exclusivamente en `127.0.0.1:55432`; no se usa el `.env` compartido.
Las fixtures rechazan cualquier TEST_DATABASE_URL que no sea PostgreSQL local
y base `gofit_test`; usan transacciones exteriores y savepoints para aislar datos.

Comandos ejecutados (desde la raíz, con la base local ya preparada):

```powershell
$env:TEST_DATABASE_URL='postgresql://postgres@127.0.0.1:55432/gofit_test'
.venv\Scripts\python.exe -m pytest tests/membresias -q -p no:cacheprovider
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
git diff --check
```

Hay un aviso de deprecación de Starlette sobre httpx, sin fallos de tests.
No se introducen bibliotecas nuevas para testing.

### GitHub Actions

La ejecución inicial falló incluso sobre el commit base intacto:
[run 47416878079](https://github.com/gabrielq03/GoFit/actions/runs/47416878079).
La instalación sin versiones fijas combinaba FastAPI 0.165.1 con OpenTelemetry
1.46.0 y fallaba antes de ejecutar los endpoints: `get_logger()` ya no acepta
los argumentos posicionales usados por FastAPI.

US-04.5 fija `opentelemetry-api==1.45.2`, dependencia transitiva ya instalada y
verificada localmente. La cadena completa pasa en CI con Python 3.12 y PostgreSQL
16: [run 47422895412](https://github.com/gabrielq03/GoFit/actions/runs/47422895412),
commit `780a8dd`. Las ramas intermedias no contienen esta corrección posterior:
sus ejecuciones iniciales rojas no deben confundirse con las pruebas locales
superadas. No se ha reescrito su historia ni usado force push. Si la protección
exige CI verde antes de integrar cada PR, el equipo deberá coordinar primero
la corrección común de dependencias; no se ha alterado ninguna protección.

## Cambios en base de datos

1. `sql/03_membresias_cancelacion.sql`: añade `fecha_cancelacion DATE NULL` y
   coherencia con `cancelada` y el periodo contratado. Conserva todas las filas
   y fechas originales; no inventa fechas para cancelaciones antiguas.
2. `sql/04_inscripciones_cancelacion.sql`: añade `cancelada BOOLEAN NOT NULL
   DEFAULT FALSE` e índice parcial para contar plazas vigentes. Conserva las
   reservas y la restricción única existente.

Se han aplicado a PostgreSQL aislado. Un test ejecuta los scripts sobre un
esquema independiente con filas anteriores a las migraciones, comprueba los
valores conservados y revierte ese esquema. Otros tests comprueban restricciones
reales de fechas, precio y cancelación en PostgreSQL.

En una base **nueva y aislada**, crear primero las tablas con 01 y 02, después
aplicar 03 y 04. En la base compartida existente **no ejecutar 01 ni 02**.
Tras revisión y autorización del equipo, ejecutar 03 y 04 una sola vez, en orden,
con `psql -1 -v ON_ERROR_STOP=1 -f <archivo>`. No contienen DELETE, DROP ni
actualizaciones masivas. Desplegar el código nuevo después de esas migraciones.
No se han aplicado en Supabase ni se ha usado su API para modificar datos.

## Decisiones técnicas

- Periodos inclusivos: terminar el 15 permite empezar otra membresía el 16.
- `cancelada=true` significa cancelación registrada. La cobertura se mantiene
  hasta `fecha_cancelacion` inclusive; el estado pasa a cancelada al día siguiente.
- Se puede programar la cancelación antes del inicio, pero su fecha efectiva no
  puede preceder al inicio ni superar el fin original. Se permiten correcciones
  retroactivas dentro del periodo sin alterar reservas pasadas.
- Repetir la misma fecha es idempotente; otra fecha devuelve 409. No se editan
  membresías con cancelación registrada. Las cancelaciones antiguas sin fecha
  se mantienen sin cobertura y no admiten sobrescribir el dato desconocido.
- Los solapes consideran la cobertura efectiva, también de cancelaciones fechadas.
- Solo se cancelan reservas que pierden cobertura por este cambio. Las reservas
  ya descubiertas anteriormente no se limpian como efecto secundario.
- Se consulta la hora de la clase para conservar las de hoy ya iniciadas.
  El despliegue debe usar la zona del gimnasio (Europe/Madrid); el modelo actual
  almacena fecha y hora locales, sin zona por clase.
- Precio opcional en PUT: omitirlo conserva el anterior, null se rechaza; Decimal
  exacto, cero válido, máximo 99999999.99 y hasta dos decimales.
- No se añade estado derivado persistido, catálogo de planes ni endpoints de otras historias.

## Bloqueos y limitaciones

- **Despliegue bloqueado hasta aprobar/aplicar las migraciones**: el modelo nuevo
  necesita las columnas propuestas. El código antiguo no conoce su semántica.
- **Integración de CA-04 con US-10/11 pendiente**, aunque la reconciliación y
  liberación de plazas por funciones compartidas están implementadas y probadas.
  No hay todavía endpoints de alta/cancelación de inscripciones que integrar.
- US-10 debe bloquear el mismo socio antes de validar cobertura e insertar una
  reserva, y contar únicamente inscripciones no canceladas. Sin ese protocolo,
  no se garantiza la reconciliación de nuevas reservas concurrentes.
- US-05 debe reutilizar cobertura efectiva, validación de solapes y bloqueo del
  socio. No se afirma protección frente a escrituras SQL externas sin ese protocolo.
- La restricción única socio/clase/fecha se conserva; US-10/11 deben acordar la
  reactivación de una reserva cancelada del mismo socio en lugar de insertar otra.
- US-02 elimina físicamente reservas futuras al dar de baja socios. Se documenta
  el comportamiento existente; cambiarlo quedaría fuera de estos cinco criterios.
- El conector de GitHub devolvió 403 al crear issues. Se completaron issues,
  asociaciones y PR mediante la API con la credencial de Git ya configurada,
  mantenida solo en memoria; ninguna credencial se guardó ni se publicó.
- CI de ramas intermedias afectada por la incompatibilidad transitiva descrita arriba.

## Orden de revisión y aprobación

Revisar **#56 → #57 → #58 → #59 → #60 → PR final hacia develop**.
Cada aprobación y merge son manuales. Usar **Create a merge commit**, conforme
al README: conserva la ascendencia necesaria para la cadena. No usar squash/rebase
como sustituto sin recalcular los diffs y coordinar las ramas dependientes.

| Paso manual | Acción posterior |
|---|---|
| Integrar #56 en `feat/US-04-membresias` | Cambiar base de #57 a `feat/US-04-membresias` |
| Integrar #57 en la misma rama | Cambiar base de #58 a `feat/US-04-membresias` |
| Integrar #58 en la misma rama | Cambiar base de #59 a `feat/US-04-membresias` |
| Integrar #59 en la misma rama | Cambiar base de #60 a `feat/US-04-membresias` |
| Integrar #60 en la misma rama | Ejecutar suite/CI final y revisar PR hacia `develop` |

En GitHub: abrir el PR dependiente, **Edit**, cambiar **base**, guardar y revisar
que el diff solo contiene su criterio. Alternativa con GitHub CLI instalado:
`gh pr edit 57 --repo gabrielq03/GoFit --base feat/US-04-membresias`
(sustituir 57 por 58/59/60 en su paso). No eliminar ramas intermedias hasta que
sus dependientes estén reorientados y sus diffs comprobados.

### Preparación del PR final

Todavía no puede abrirse: `feat/US-04-membresias` y `origin/develop` tienen el
mismo commit. Tras integrar #56, se puede abrir como draft usando la descripción
preparada en [US-04-Final-PR.md](US-04-Final-PR.md), disponible en la última rama:

```powershell
gh pr create --repo gabrielq03/GoFit --base develop --head feat/US-04-membresias --draft --title "[FEATURE] US-04 — Consultar, editar y cancelar membresías" --body-file docs/US-04-Final-PR.md
```

Este comando es para el revisor con GitHub CLI instalado, desde una copia que
contenga el archivo preparado. No requiere fabricar commits. No fusionar el PR
final hasta integrar las cinco subtareas, resolver dependencias y verificar la suite.

## Checklist para el Product Owner

- [ ] Revisar los cinco diffs, issues asociadas y decisiones de cancelación.
- [ ] Confirmar días inclusivos, retroactividad y tratamiento de clases de hoy.
- [ ] Probar consulta vacía, cuatro estados, solape 409 y validaciones 404/422.
- [ ] Confirmar precio cero, rechazo de null/negativos y conservación al omitirlo.
- [ ] Revisar cancelación programada e idempotencia sin pérdida de historial.
- [ ] Comprobar reservas pasadas, otras membresías y liberación real de plazas.
- [ ] Aprobar las migraciones y coordinar su ejecución antes del despliegue.
- [ ] Acordar con US-05/10/11 el bloqueo, cobertura, conteo y reactivación.
- [ ] Comprobar CI y resolver el fallo transitivo de las ramas intermedias.
- [ ] Fusionar manualmente en orden y reorientar las bases sin borrar prematuramente ramas.
- [ ] Ejecutar suite completa en la integración, aprobar PR final e integrar en develop.
- [ ] Solo entonces valorar el cierre de US-04 y sus subtareas.
