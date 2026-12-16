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

## Editar un socio

`PUT /socios/{socio_id}`

Actualiza la ficha del socio identificado por `socio_id`. La petición debe
incluir únicamente `nombre`, `apellidos`, `email` y `telefono`. Se aplican las
mismas restricciones de formato y longitud que en el registro.

El socio puede conservar su correo actual. Para quitar el teléfono, envía
`null` en el campo `telefono`.

**Petición de ejemplo**

```http
PUT /socios/1
Content-Type: application/json
```

```json
{
  "nombre": "Ana",
  "apellidos": "García",
  "email": "ana@example.com",
  "telefono": "600987654"
}
```

La respuesta `200 OK` devuelve la ficha completa después de guardar.

```json
{
  "id": 1,
  "nombre": "Ana",
  "apellidos": "García",
  "email": "ana@example.com",
  "telefono": "600987654",
  "fecha_alta": "2026-12-01",
  "activo": true
}
```

Puedes consultar `GET /socios/1` para confirmar que el teléfono guardado
es `600987654`.

**Errores**

| Código | Motivo | Ejemplo |
|---|---|---|
| 404 | No existe un socio con ese identificador | `{"detail":"Socio no encontrado"}` |
| 409 | El correo pertenece a otro socio | `{"detail":"Ya existe un socio con ese correo electrónico"}` |
| 422 | El identificador o los datos de edición son inválidos | `{"detail":[{"type":"missing","loc":["body","telefono"],"msg":"Field required","input":{"nombre":"Ana","apellidos":"García","email":"ana@example.com"}}]}` |
| 500 | Error de base de datos al actualizar | `{"detail":"Error al actualizar el socio"}` |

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
{"id":1,"socio_id":1,"fecha_inicio":"2026-12-01","fecha_fin":"2026-12-31","precio":"30.00","cancelada":false,"estado":"vigente","vigente":true}
```

Inicio y fin son inclusivos. El estado se calcula, no se guarda: `futura`,
`vigente`, `vencida` o `cancelada`. El reloj del servicio se puede sustituir
en pruebas. El precio existente se devuelve como cadena decimal exacta.

Errores: `404` con `{"detail":"Socio no encontrado"}` o
`{"detail":"Membresía no encontrada"}`; `422` con `detail` como lista si
el identificador/filtro es inválido; `500` con mensaje genérico de consulta.
Swagger está disponible en `/docs` y el contrato en `/openapi.json`.

## US-05.1 · Crear una membresía

`POST /membresias`

Registra la membresía de un socio con fecha de inicio, fecha de fin y precio.
Inicio y fin son inclusivos. La membresía se crea no cancelada; el estado se
calcula al responder (`futura`, `vigente`, `vencida` o `cancelada`).

Campos del cuerpo (todos obligatorios, no se admiten campos adicionales):

| Campo | Tipo | Regla |
|---|---|---|
| `socio_id` | entero | Mayor que 0; el socio debe existir |
| `fecha_inicio` | fecha `AAAA-MM-DD` | |
| `fecha_fin` | fecha `AAAA-MM-DD` | No puede ser anterior a `fecha_inicio` |
| `precio` | decimal | 0 o más, con 2 decimales como máximo |

Ejemplo de petición:

```json
{"socio_id":2,"fecha_inicio":"2026-12-01","fecha_fin":"2026-12-31","precio":30}
```

Respuesta `201 Created` (ejemplo a 09/12/2026):

```json
{"id":1,"socio_id":2,"fecha_inicio":"2026-12-01","fecha_fin":"2026-12-31","precio":"30.00","cancelada":false,"estado":"vigente","vigente":true}
```

Errores:

| Código | Motivo | Ejemplo |
|---|---|---|
| 404 | No existe un socio con ese identificador | `{"detail":"Socio no encontrado"}` |
| 422 | Datos inválidos: precio negativo, fechas al revés, campo extra o campo ausente | `{"detail":[{"type":"greater_than_equal","loc":["body","precio"],"msg":"Input should be greater than or equal to 0","input":-1,"ctx":{"ge":0}}]}` |
| 500 | Error de base de datos al crear | `{"detail":"Error al crear la membresía"}` |

## US-07.1 · Registrar un entrenador

`POST /entrenadores`

Crea una ficha activa. `nombre`, `apellidos` y `email` son obligatorios.
`especialidad` es opcional y queda como `null` cuando se omite.
El sistema asigna el `id` y establece `activo` en `true`.

### Petición sin especialidad

```json
{
  "nombre": "Lucía",
  "apellidos": "Ramos",
  "email": "lucia@example.com"
}
```

### Respuesta `201 Created`

```json
{
  "id": 1,
  "nombre": "Lucía",
  "apellidos": "Ramos",
  "email": "lucia@example.com",
  "especialidad": null,
  "activo": true
}
```

| Código | Motivo |
| --- | --- |
| `409 Conflict` | El correo ya pertenece a un entrenador activo o inactivo. |
| `422 Unprocessable Entity` | Falta un campo obligatorio, hay un valor inválido o el cuerpo incluye un campo adicional. |

## US-07.2 · Listar entrenadores

`GET /entrenadores` devuelve `200 OK` con las fichas ordenadas por `id`
ascendente. `activo` es un parámetro de consulta booleano opcional.

| Petición | Resultado |
| --- | --- |
| `GET /entrenadores` | Entrenadores activos e inactivos. |
| `GET /entrenadores?activo=true` | Entrenadores activos. |
| `GET /entrenadores?activo=false` | Entrenadores inactivos. |
| `GET /entrenadores?activo=invalido` | `422` por un valor inválido del filtro. |

### Ejemplo de respuesta `200 OK`

```json
[
  {
    "id": 1,
    "nombre": "Lucía",
    "apellidos": "Ramos",
    "email": "lucia@example.com",
    "especialidad": "Pilates",
    "activo": true
  },
  {
    "id": 2,
    "nombre": "Mario",
    "apellidos": "López",
    "email": "mario@example.com",
    "especialidad": null,
    "activo": false
  }
]
```

Si la tabla está vacía o el filtro no encuentra coincidencias, la API devuelve
`200 OK` con `[]`. La ruta y el filtro aparecen en Swagger (`/docs`).

## US-07.3 · Consultar un entrenador

`GET /entrenadores/{id}` devuelve la ficha completa de un entrenador activo
o dado de baja. El parámetro `id` de la URL debe ser un entero positivo.
La ruta y sus respuestas están documentadas en Swagger (`/docs`).

### Ejemplo de respuesta `200 OK` para `GET /entrenadores/2`

```json
{
  "id": 2,
  "nombre": "Mario",
  "apellidos": "López",
  "email": "mario@example.com",
  "especialidad": null,
  "activo": false
}
```

| Código | Motivo |
| --- | --- |
| `404 Not Found` | El ID es válido y no existe un entrenador con ese ID. |
| `422 Unprocessable Entity` | El ID no es un entero positivo. |

## US-07.4 · Editar un entrenador

`PUT /entrenadores/{id}` actualiza la ficha de un entrenador activo o dado de baja.
El `id` de la URL debe ser un entero positivo. El cuerpo requiere `nombre`,
`apellidos` y `email` con las mismas reglas que en el alta.

Si se omite `especialidad` o se envía `null`, se borra la especialidad anterior.
El `id` y el estado `activo` se conservan y se rechazan si se incluyen en el cuerpo.
La ruta está disponible en Swagger (`/docs`).

### Ejemplo de petición `PUT /entrenadores/2`

```json
{
  "nombre": "Mario",
  "apellidos": "López",
  "email": "mario.lopez@example.com"
}
```

### Ejemplo de respuesta `200 OK`

```json
{
  "id": 2,
  "nombre": "Mario",
  "apellidos": "López",
  "email": "mario.lopez@example.com",
  "especialidad": null,
  "activo": false
}
```

| Código | Motivo |
| --- | --- |
| `200 OK` | La ficha se actualizó y se devuelve completa. |
| `404 Not Found` | El ID es válido y no existe un entrenador con ese ID. |
| `409 Conflict` | El correo pertenece a otro entrenador activo o inactivo. La ficha conserva sus datos previos. |
| `422 Unprocessable Entity` | El ID o el cuerpo son inválidos. |

## US-07.5 · Dar de baja un entrenador

`DELETE /entrenadores/{id}` marca al entrenador como inactivo mediante
`activo=false` y conserva su ficha.

El `id` debe ser un entero positivo. La petición no recibe cuerpo.

La baja se puede realizar aunque el entrenador tenga clases activas.
El sistema intenta cubrirlas automáticamente antes de cancelar aquellas
que queden sin sustituto.

Repetir la baja de un entrenador inactivo devuelve `204 No Content`
y mantiene el estado existente.

### Selección automática de sustitutos

Las clases activas del entrenador se procesan por ID ascendente.

Para cada clase, el sistema realiza las siguientes operaciones.

1. Obtiene los demás entrenadores activos.
2. Excluye a quienes tengan clases activas que se solapen con el horario.
3. Calcula los minutos de clase asignados a cada candidato ese día.
4. Ordena los candidatos por minutos de trabajo ascendentes.
5. En caso de empate, da prioridad al menor ID.
6. Comprueba la disponibilidad del candidato según las reglas de US-08.3,
   incluidas las fechas futuras con reservas.
7. Si existe un conflicto, continúa con el siguiente candidato disponible.

Las clases consecutivas son compatibles. Una clase puede comenzar
exactamente cuando termina otra.

Los entrenadores sin clases ese día tienen una carga de cero minutos.
Las clases inactivas y las de otros días quedan fuera del cálculo.

La carga de trabajo se recalcula después de cada reasignación.

### Clases con sustituto

Cuando se encuentra un entrenador disponible, se actualiza
`entrenador_id` y la clase permanece activa.

Se mantienen el horario, la duración, el aforo y las inscripciones
existentes con sus identificadores y fechas.

### Clases sin sustituto

Si ningún candidato puede hacerse cargo de la clase, se aplica
la cancelación definida en US-08.6.

- La clase pasa a `activa=false`.
- Se conserva el identificador de su entrenador original.
- Se eliminan las inscripciones de fechas futuras.
- Se conservan las inscripciones de clases ya iniciadas.

Para las inscripciones del día actual se utiliza la hora de inicio
de la clase en la zona horaria del gimnasio (`Europe/Madrid`).

Una misma baja puede provocar tanto reasignaciones como cancelaciones.

### Integridad de la operación

La baja del entrenador, las reasignaciones, las cancelaciones y la
eliminación de reservas futuras se confirman en una única transacción.

Si se produce un error de base de datos, se revierte la operación
completa.

### Ejemplo de reasignación

Se debe cubrir una clase de Pilates del lunes de 10:00 a 11:00.

| Entrenador | Horario del lunes | Carga diaria | Disponible |
| --- | --- | --- | --- |
| Bruno | 09:30 - 10:30 | 60 minutos | No |
| Carla | 11:00 - 13:30 | 150 minutos | Sí |
| Diego | 08:00 - 10:00 | 120 minutos | Sí |

Bruno queda excluido por solapamiento. Diego recibe la clase
porque tiene menos minutos asignados que Carla.

### Ejemplo de petición

`DELETE /entrenadores/2`

La petición no lleva cuerpo.

### Ejemplo de respuesta

`204 No Content`

La respuesta no lleva cuerpo.

Para comprobar el resultado, `GET /entrenadores/2` devuelve la ficha
con `"activo": false`.

Las clases canceladas se pueden consultar mediante
`GET /clases?entrenador_id=2&estado=inactiva`.

### Respuestas

| Código | Motivo |
| --- | --- |
| `204 No Content` | El entrenador queda inactivo o ya lo estaba. |
| `404 Not Found` | No existe un entrenador con el ID indicado. |
| `422 Unprocessable Entity` | El ID no es un entero positivo. |


## US-08.1 · Programar una clase

`POST /clases` programa una clase semanal con un entrenador activo. El día
va de `1` (lunes) a `7` (domingo). La hora corresponde al horario local del
gimnasio y se indica sin zona horaria.

<!-- ### NUEVO -->
La clase debe empezar a las `08:00` o más tarde y terminar como máximo a las
`22:00`. Su duración debe estar entre 1 y 240 minutos y su aforo debe ser mayor
que cero.
<!-- ### NUEVO -->

`descripcion` es opcional y acepta `null`. Si se omite `duracion_minutos`,
la clase dura 60 minutos. El sistema asigna el `id` y registra `activa=true`.

### Ejemplo de petición

```json
{
  "nombre": "Pilates",
  "entrenador_id": 2,
  "dia_semana": 1,
  "hora": "18:00",
  "aforo_maximo": 12
}
```

### Ejemplo de respuesta `201 Created`

```json
{
  "id": 15,
  "nombre": "Pilates",
  "entrenador_id": 2,
  "dia_semana": 1,
  "hora": "18:00:00",
  "duracion_minutos": 60,
  "aforo_maximo": 12,
  "descripcion": null,
  "activa": true
}
```

<!-- ### NUEVO -->
| Código | Motivo |
| --- | --- |
| `404 Not Found` | El entrenador indicado no existe. |
| `409 Conflict` | El entrenador está inactivo o ya tiene una clase activa que se solapa ese día. |
| `422 Unprocessable Entity` | Datos inválidos, duración fuera de 1 a 240 minutos o clase fuera del horario del gimnasio. |
<!-- ### NUEVO -->

Dos clases del mismo entrenador pueden ser contiguas. Entrenadores distintos
pueden impartir clases simultáneas. La ruta aparece en Swagger (`/docs`).

## US-08.2 · Consultar el horario y la ficha de clase

### Consultar el horario

`GET /clases` devuelve `200 OK` y ordena las clases por día, hora e ID, en
orden ascendente. Los tres filtros son opcionales y se pueden combinar.

| Parámetro | Valores |
| --- | --- |
| `estado` | `activa` (por defecto), `inactiva` o `todas`. |
| `dia_semana` | Entero de `1` (lunes) a `7` (domingo). |
| `entrenador_id` | ID entero positivo del entrenador. |

Por ejemplo, `GET /clases?dia_semana=1&entrenador_id=2&estado=todas` devuelve
las clases del lunes del entrenador 2, tanto activas como inactivas. Si no
hay coincidencias, devuelve `200 OK` con `[]`. Un filtro inválido devuelve
`422 Unprocessable Entity`.

### Consultar la ficha

`GET /clases/{id}` devuelve `200 OK` con la ficha de una clase activa o
inactiva. Incluye el ID, nombre y apellidos de su entrenador.

Ejemplo de respuesta de `GET /clases/15`.

```json
{
  "id": 15,
  "nombre": "Pilates",
  "entrenador_id": 2,
  "dia_semana": 1,
  "hora": "18:00:00",
  "duracion_minutos": 60,
  "aforo_maximo": 12,
  "descripcion": null,
  "activa": true,
  "entrenador": {
    "id": 2,
    "nombre": "Ana",
    "apellidos": "García"
  }
}
```

| Código | Motivo |
| --- | --- |
| `404 Not Found` | No existe una clase con el ID indicado. |
| `422 Unprocessable Entity` | El ID de la URL es inválido. |

Las dos rutas aparecen en Swagger (`/docs`).

## US-08.3 · Reasignar el entrenador de una clase

`PATCH /clases/{id}` recibe `{"entrenador_id": 3}`. Devuelve `200 OK`
con la ficha actualizada en `clase` y `reservas_canceladas: 0`.

Se comprueba que la clase y el entrenador estén activos, que el horario
semanal sea compatible y que el sustituto esté disponible en las fechas
futuras con reservas. Las inscripciones conservan sus IDs y fechas.

| Código | Motivo |
| --- | --- |
| `404 Not Found` | La clase o el entrenador no existen. |
| `409 Conflict` | La clase o el entrenador están inactivos, o hay un solapamiento. |
| `422 Unprocessable Entity` | El ID o el cuerpo de la petición son inválidos. |

La ficha muestra el entrenador actual de la serie. Con el esquema actual
queda pendiente registrar qué entrenador impartió cada fecha pasada.

La US-07.5 puede reutilizar la validación y la reasignación dentro de
su propia transacción. La ruta aparece en Swagger (`/docs`).

## US-08.4 · Modificar el aforo de una clase

`PATCH /clases/{id}` acepta una operación por petición. Envía `aforo_maximo`
para cambiar el aforo o `entrenador_id` para reasignar al entrenador.

Ejemplo de cambio de aforo.

```json
{
  "aforo_maximo": 8
}
```

Devuelve `200 OK` con la ficha actualizada en `clase` y
`reservas_canceladas: 0`. Se cuentan las inscripciones de cada
`fecha_clase` por separado. La fecha de hoy cuenta si todavía no ha llegado
la hora de inicio en la zona del gimnasio (`Europe/Madrid`). Si una fecha
tiene exactamente tantas reservas como el nuevo aforo, queda completa.

| Código | Motivo |
| --- | --- |
| `404 Not Found` | La clase indicada no existe. |
| `409 Conflict` | La clase está inactiva o alguna fecha futura supera el nuevo aforo. Se conserva el aforo anterior. |
| `422 Unprocessable Entity` | El ID o el aforo son inválidos, o el cuerpo incluye ambos cambios. |

El cambio bloquea la fila de la clase durante el recuento y la escritura.
La US-10 debe adquirir ese mismo bloqueo antes de comprobar plazas e
insertar la inscripción. El cuerpo y las respuestas aparecen en Swagger
(`/docs`).

## US-08.5 · Reprogramar una clase

`PATCH /clases/{id}` permite modificar el horario semanal de una clase activa.

Los campos `dia_semana`, `hora` y `duracion_minutos` deben enviarse juntos.
La reprogramación constituye una operación independiente del cambio de
entrenador y de la modificación del aforo.

Ejemplo de petición.

```json
{
  "dia_semana": 2,
  "hora": "18:00",
  "duracion_minutos": 90
}
```

### Reglas de programación

- `dia_semana` admite valores del 1 (lunes) al 7 (domingo).
- El horario debe quedar comprendido entre las 08:00 y las 22:00.
- La duración debe estar comprendida entre 1 y 240 minutos.
- El entrenador debe estar activo y disponible.
- Se permiten clases consecutivas.
- Se comprueban los solapamientos con las demás clases activas del entrenador.

### Gestión de reservas

Las reservas futuras se determinan utilizando el horario anterior de la
clase y la hora local del gimnasio (`Europe/Madrid`).

Un cambio de día conserva las reservas futuras compatibles con el nuevo
día semanal cuando se mantienen la hora y la duración.

Un cambio de hora o duración cancela las reservas futuras afectadas.

Las inscripciones correspondientes a fechas pasadas y a clases que ya
han comenzado se conservan.

Repetir el mismo horario devuelve `200 OK` con `reservas_canceladas: 0`.

### Ejemplo de respuesta

```json
{
  "clase": {
    "id": 15,
    "nombre": "Pilates",
    "entrenador_id": 2,
    "dia_semana": 2,
    "hora": "18:00:00",
    "duracion_minutos": 90,
    "aforo_maximo": 12,
    "descripcion": null,
    "activa": true,
    "entrenador": {
      "id": 2,
      "nombre": "Ana",
      "apellidos": "García"
    }
  },
  "reservas_canceladas": 3
}
```

| Código | Motivo |
| --- | --- |
| `200 OK` | Reprogramación realizada correctamente. |
| `404 Not Found` | La clase indicada no existe. |
| `409 Conflict` | Clase inactiva, entrenador no disponible o solapamiento. |
| `422 Unprocessable Entity` | ID inválido, horario incorrecto o campos incompletos. |

La actualización del horario y la cancelación de reservas se realizan
dentro de una única transacción. Si falla la operación, se recuperan
los datos anteriores.

La ruta está documentada en Swagger (`/docs`).

## US-08.6 · Cancelar una clase

`DELETE /clases/{id}` permite cancelar una clase semanal mediante
su identificador.

La operación establece `activa=false`, conserva la ficha de la clase
y elimina las inscripciones correspondientes a fechas futuras.

### Ejemplo de petición

`DELETE /clases/15`

La operación devuelve `204 No Content` sin cuerpo de respuesta.

### Gestión de reservas

- Se conservan las inscripciones de fechas pasadas.
- Se conservan las inscripciones del día actual cuando la clase
  ya ha comenzado.
- Se eliminan las inscripciones del día actual cuando la clase
  todavía no ha comenzado.
- Se eliminan las inscripciones de fechas posteriores.
- Se conservan las inscripciones pertenecientes a otras clases.

La determinación de las reservas futuras utiliza la hora local
del gimnasio (`Europe/Madrid`).

### Consulta posterior

La clase cancelada permanece disponible mediante `GET /clases/{id}`.

También puede consultarse utilizando los siguientes filtros:

- `GET /clases?estado=inactiva`
- `GET /clases?estado=todas`

La consulta predeterminada `GET /clases` devuelve únicamente
las clases activas.

### Respuestas

| Código | Motivo |
| --- | --- |
| `204 No Content` | Clase cancelada correctamente o previamente inactiva. |
| `404 Not Found` | La clase indicada no existe. |
| `422 Unprocessable Entity` | El identificador es inválido. |

### Integridad de los datos

La cancelación es idempotente. Repetir la petición sobre una clase
ya cancelada devuelve `204 No Content`.

La desactivación de la clase y la retirada de sus inscripciones
futuras se realizan dentro de una única transacción.

Si falla la operación, se recuperan el estado anterior de la clase
y sus inscripciones.

El servicio de cancelación puede reutilizarse durante la baja de
un entrenador cuando no se encuentre un sustituto disponible.

La ruta está documentada en Swagger (`/docs`).

