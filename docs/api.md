# API de socios

Los ejemplos usan `/socios` como ruta relativa. Las respuestas de error
documentadas como JSON incluyen la propiedad `detail`; los errores de
validación (422) contienen una lista de errores de Pydantic.

## Registrar un socio

`POST /socios`

Crea un socio activo. `nombre`, `apellidos` y `email` son obligatorios.
`nombre` y `apellidos` deben contener entre 1 y 100 caracteres no vacíos;
`email` debe ser válido y tener como máximo 150 caracteres. `telefono` es
opcional, admite hasta 20 caracteres y, si se omite, queda como `null`.
No se aceptan campos adicionales.

Petición:

```http
POST /socios
Content-Type: application/json
```

```json
{
  "nombre": "Ana",
  "apellidos": "García",
  "email": "ana@example.com",
  "telefono": "600123456"
}
```

Respuesta `201 Created`:

```json
{
  "id": 1,
  "nombre": "Ana",
  "apellidos": "García",
  "email": "ana@example.com",
  "telefono": "600123456",
  "fecha_alta": "2026-12-01",
  "activo": true
}
```

Errores:

| Código | Motivo | Ejemplo |
|---|---|---|
| 409 | El correo ya está registrado | `{"detail":"Ya existe un socio con ese correo electrónico"}` |
| 422 | Falta un campo obligatorio o un valor no es válido | `{"detail":[{"type":"missing","loc":["body","nombre"],"msg":"Field required","input":{"apellidos":"García","email":"ana@example.com"}}]}` |
| 500 | Error de base de datos al registrar | `{"detail":"Error al registrar el socio"}` |

## Listar socios

`GET /socios`

Devuelve todos los socios ordenados por identificador. Si no hay registros,
devuelve una lista vacía.

Respuesta `200 OK`:

```json
[
  {
    "id": 1,
    "nombre": "Ana",
    "apellidos": "García",
    "email": "ana@example.com",
    "telefono": null,
    "fecha_alta": "2026-12-01",
    "activo": true
  }
]
```

Sin resultados:

```json
[]
```

`500 Internal Server Error`: error interno al consultar los socios.

## Consultar un socio

`GET /socios/{socio_id}`

Devuelve un socio por su identificador entero.

Ejemplo: `GET /socios/1`

Respuesta `200 OK`:

```json
{
  "id": 1,
  "nombre": "Ana",
  "apellidos": "García",
  "email": "ana@example.com",
  "telefono": null,
  "fecha_alta": "2026-12-01",
  "activo": true
}
```

Errores:

| Código | Motivo | Ejemplo |
|---|---|---|
| 404 | No existe un socio con ese identificador | `{"detail":"Socio no encontrado"}` |
| 422 | El identificador no es un entero válido | `{"detail":[{"loc":["path","socio_id"],"msg":"Input should be a valid integer","type":"int_parsing"}]}` |
| 500 | Error interno al consultar el socio | Error interno del servidor |

## Dar de baja un socio

`DELETE /socios/{socio_id}`

Marca el socio como inactivo (`activo: false`) sin borrar sus datos.

Ejemplo: `DELETE /socios/1`

Respuesta `204 No Content`, sin cuerpo.

Errores:

| Código | Motivo | Ejemplo |
|---|---|---|
| 404 | No existe un socio con ese identificador | `{"detail":"Socio no encontrado"}` |
| 422 | El identificador no es un entero válido | `{"detail":[{"loc":["path","socio_id"],"msg":"Input should be a valid integer","type":"int_parsing"}]}` |
| 500 | Error de base de datos al dar de baja | `{"detail":"Error al dar de baja el socio"}` |

Además, cancela sus reservas con fecha posterior a hoy y libera esas plazas.
Las reservas de hoy y las anteriores se conservan.

## US-04: consultar membresías

`GET /membresias?socio_id=1` devuelve el historial del socio, ordenado por
inicio e ID; devuelve `[]` si existe sin membresías. El filtro es obligatorio.
`GET /membresias/1` devuelve una membresía individual, también vencida o cancelada.
Ambos identificadores son enteros positivos. No reciben cuerpo.

Respuesta individual `200` (la lista contiene objetos iguales; ejemplo a 10/12/2026):

```json
{"id":1,"socio_id":1,"fecha_inicio":"2026-12-01","fecha_fin":"2026-12-31","precio":"30.00","cancelada":false,"fecha_cancelacion":null,"estado":"vigente","vigente":true}
```

Inicio y fin son inclusivos. El estado se calcula, no se guarda: `futura`,
`vigente`, `vencida` o `cancelada`. El reloj del servicio se puede sustituir
en pruebas. El precio existente se devuelve como cadena decimal exacta.

Errores: `404` con `{"detail":"Socio no encontrado"}` o
`{"detail":"Membresía no encontrada"}`; `422` con `detail` como lista si
el identificador/filtro es inválido; `500` con mensaje genérico de consulta.
Swagger está disponible en `/docs` y el contrato en `/openapi.json`.

## US-04: editar membresía

`PUT /membresias/1`, con ID entero positivo y cuerpo:

```json
{"fecha_inicio":"2026-12-01","fecha_fin":"2026-12-15"}
```

Exige las dos fechas y rechaza campos adicionales. Mantiene el socio; si se omite
`precio`, conserva el precio anterior. Se permite enviarlo como decimal exacto:
`{"fecha_inicio":"2026-12-01","fecha_fin":"2026-12-15","precio":"25.50"}`.
La respuesta contiene `"precio":"25.50"`. Admite cero y como máximo 99999999.99,
con hasta dos decimales (`NUMERIC(10,2)`). Rechaza negativos, null, NaN, infinito
y precisión excesiva con `422`; no redondea silenciosamente ni usa float para operar.
Devuelve `200` con el mismo formato de consulta y las nuevas fechas.
Rechaza el fin anterior al inicio (`422`), una membresía inexistente (`404`),
solapes con otra membresía del socio o edición de una cancelada (`409`).
Ejemplo de conflicto: `{"detail":"El periodo se solapa con otra membresía del socio"}`.
Un error de base de datos devuelve `500` con `{"detail":"Error al editar la membresía"}`.
Los errores inesperados también devuelven un `detail` genérico en los cuatro
endpoints; nunca se incluye el mensaje interno de SQL ni datos de conexión.
Los errores no guardan cambios parciales.

La propia membresía se excluye del solape. Con días inclusivos, acabar el 15
y comenzar el 16 es válido; comenzar el 15 produce conflicto. El bloqueo del
socio serializa las ediciones de US-04; US-05 deberá reutilizar el mismo bloqueo
y `validar_solapamiento` al crear membresías (su endpoint sigue pendiente).

## US-04: cancelar membresía

`POST /membresias/1/cancelar`, con ID positivo y cuerpo:

```json
{"fecha_cancelacion":"2026-12-15"}
```

Respuesta `200` al cancelar el día 10:

```json
{"id":1,"socio_id":1,"fecha_inicio":"2026-12-01","fecha_fin":"2026-12-31","precio":"30.00","cancelada":true,"fecha_cancelacion":"2026-12-15","estado":"vigente","vigente":true}
```

La marca `cancelada` indica que se ha registrado una cancelación. El estado y
`vigente` consideran su fecha efectiva: conserva cobertura durante todo el día
15; desde el 16 el estado será `cancelada`. Las fechas contratadas se conservan.
Se puede programar antes de empezar, pero la fecha efectiva debe estar entre
inicio y fin. Se admiten correcciones retroactivas dentro de ese periodo;
las reservas pasadas nunca se alteran. Repetir la misma fecha devuelve `200`;
una fecha diferente devuelve `409`. No se editan membresías con cancelación registrada.

Errores: `404` inexistente; `422` fecha/formato inválido o fuera del periodo
(`{"detail":"La cancelación debe estar dentro del periodo contratado"}`);
`409` cancelación incompatible; `500` con `{"detail":"Error al cancelar la membresía"}`.

**Migración propuesta:** `sql/03_membresias_cancelacion.sql` añade una fecha
nullable y una restricción de coherencia. Ejecutar una vez con `psql -1 -v
ON_ERROR_STOP=1 -f sql/03_membresias_cancelacion.sql`, usando una conexión
autorizada. Se aplica en PostgreSQL aislado/CI; requiere revisión y autorización
del equipo antes de usarla en Supabase. Desplegar el modelo después de la migración.
Las cancelaciones antiguas quedan con fecha nula y sin cobertura, porque no hay
evidencia para reconstruir su fecha. No se modifican ni se borran esos registros.
Los solapes sí consideran la cobertura hasta el fin efectivo de cancelaciones fechadas.

## US-04: efecto sobre reservas y plazas

PUT y POST de cancelación cancelan lógicamente las reservas futuras que estaban
cubiertas por la membresía anterior y quedan sin cobertura de ninguna membresía
del socio. Las reservas ya descubiertas no se corrigen como efecto secundario.
Las ya canceladas, las de otros socios y las pasadas se conservan. Para hoy,
se compara también `clases.hora`: una clase ya iniciada (o en este instante)
es histórica. El reloj usa la hora local del servidor; configurar el despliegue
en la zona del gimnasio (Europe/Madrid). Cada escritura usa un único instante.

Membresía y reservas comparten sesión y transacción; cualquier fallo revierte
todo. `inscripciones.service.cancelar_inscripcion` no hace commit ni DELETE.
`plazas_disponibles` cuenta solo inscripciones no canceladas para clase y fecha;
el aforo máximo no se incrementa. Son funciones Python disponibles para US-10/11,
cuyos endpoints todavía no están implementados.

**Migración propuesta:** tras la 03, ejecutar una vez
`psql -1 -v ON_ERROR_STOP=1 -f sql/04_inscripciones_cancelacion.sql` en una conexión
autorizada. Añade `cancelada=false` a todas las reservas existentes y un índice
para contar plazas vigentes. Revisión manual obligatoria antes de Supabase.
La restricción única existente se conserva: US-10 deberá decidir cómo reactivar
una reserva cancelada del mismo socio/clase/fecha, en lugar de insertar un duplicado.

**Dependencias pendientes:** US-10 deberá usar el bloqueo del socio antes de
comprobar cobertura/crear reservas, y contar solo reservas vigentes. Sin ese
protocolo común una futura inserción concurrente podría escapar a la reconciliación.
US-11 deberá reutilizar la cancelación lógica. No se afirma integración con sus
endpoints ausentes. La baja de socios de US-02 mantiene su comportamiento previo
(DELETE de reservas futuras); unificarla requiere su propia revisión del equipo.
