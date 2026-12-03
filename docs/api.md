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