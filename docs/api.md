| Método | Ruta | Correcto | Errores esperados |
|---|---|---|---|
| POST | /socios | 201 y objeto | 409 duplicado, 422 inválido, 500 inesperado |
| GET | /socios | 200 y lista | 500 inesperado |
| GET | /socios/{socio_id} | 200 y objeto | 404 inexistente, 422 ID inválido, 500 inesperado |