# GoFit

**GoFit: Entrenar fácil, cerca y a tu ritmo.** Tu punto de partida para mantenerte activo cada día.

API REST para la gestión de un gimnasio de barrio: socios, membresías, entrenadores, clases e inscripciones.

**Entrega y presentación:** 17 de diciembre de 2026.

## Índice

1. [Qué es el proyecto](#1-qué-es-el-proyecto)
2. [Estado actual](#2-estado-actual)
3. [Puesta en marcha paso a paso](#3-puesta-en-marcha-paso-a-paso)
4. [Problemas frecuentes](#4-problemas-frecuentes)
5. [Estructura del proyecto](#5-estructura-del-proyecto)
6. [Base de datos](#6-base-de-datos)
7. [Cómo hacer una historia](#7-cómo-hacer-una-historia)
8. [Ejemplo completo de una funcionalidad](#8-ejemplo-completo-de-una-funcionalidad)
9. [Trabajo con Git](#9-trabajo-con-git)
10. [Reglas del equipo](#10-reglas-del-equipo)
11. [Historias de usuario](#11-historias-de-usuario)
12. [Tablero, terminado y entregables](#12-tablero-terminado-y-entregables)
13. [Glosario](#13-glosario)

---

## 1. Qué es el proyecto

Una **API** es un programa sin pantalla que guarda y devuelve datos cuando se le piden. Por ejemplo: "dame la lista de socios" o "apunta a este socio a la clase del lunes".

La usa el personal del gimnasio. No hay página web: se prueba desde **Swagger**, una página que se genera sola en `/docs` y permite ejecutar cada operación con un botón.

Enunciado oficial: <https://github.com/Factoria-F5-madrid/IA-Project-CRUD>. Objetivo del equipo: **nivel Medio**.

| Tecnología | Para qué se usa |
|---|---|
| Python | Lenguaje del proyecto |
| FastAPI | Crear la API y la página Swagger |
| PostgreSQL en Supabase | Base de datos, compartida por todo el equipo |
| SQLAlchemy 2.0 | Usar las tablas desde Python |
| Pydantic 2 | Validar los datos que entran y salen |
| pytest | Tests |

No se usa Docker ni hay que instalar PostgreSQL en el ordenador: la base de datos está en internet.

## 2. Estado actual

| Parte | Estado |
|---|---|
| Proyecto base, `GET /health` | Hecho |
| Conexión con la base de datos | Hecho |
| Cinco tablas y sus modelos de Python | Hecho |
| Routers de cada funcionalidad registrados (aún sin endpoints) | Hecho |
| Endpoints de las historias US-01 a US-12 | Pendiente |
| Tests y base de datos de pruebas | Pendiente |
| Tests automáticos en GitHub, diagrama de la base de datos, `docs/` | Pendiente |

## 3. Puesta en marcha paso a paso

Se hace **una sola vez** en cada ordenador. Los comandos están pensados para Windows con **Git Bash**.

### 3.1. Instalar los programas

| Programa | Cómo comprobar que ya está instalado |
|---|---|
| Python 3.12 o superior | `python --version` |
| Git | `git --version` |
| Visual Studio Code, con la extensión **Python** | Abrirlo |

Hace falta además una cuenta de GitHub con acceso al repositorio.

### 3.2. Descargar el proyecto

```bash
git clone https://github.com/gabrielq03/GoFit.git
cd GoFit
git checkout develop
```

Abre la carpeta `GoFit` en Visual Studio Code (**Archivo → Abrir carpeta**) y abre una terminal (**Terminal → Nuevo terminal**), eligiendo **Git Bash**.

### 3.3. Crear y activar el entorno virtual

El entorno virtual guarda las librerías solo para este proyecto.

```bash
python -m venv venv
source venv/Scripts/activate
```

Cuando está activado aparece `(venv)` en la terminal. Hay que activarlo **cada vez** que se abre una terminal nueva. En PowerShell se activa con `venv\Scripts\Activate.ps1`.

### 3.4. Instalar las librerías

```bash
python -m pip install -r requirements.txt
```

### 3.5. Crear el archivo `.env`

El archivo `.env` contiene los datos de conexión. Cada persona crea el suyo:

```bash
cp .env.example .env
```

Abre `.env` y sustituye la línea `DATABASE_URL` por la que te facilite el equipo. Tiene esta forma:

```
DATABASE_URL=postgresql+psycopg2://USUARIO:CONTRASEÑA@HOST:5432/postgres
```

- Pide la línea **por privado**.
- Debe empezar por `postgresql+psycopg2://`.
- Las demás líneas del archivo no se usan por ahora.

> **Importante:** `.env` tiene la contraseña. No se sube a GitHub ni se copia en documentos, chats de grupo o capturas.

### 3.6. Arrancar la API

```bash
python -m uvicorn app.main:app --reload
```

Debe aparecer `Application startup complete`. Con la API en marcha:

- <http://localhost:8000/health> responde `{"status":"ok"}`.
- <http://localhost:8000/docs> muestra Swagger.

Para detenerla: `Ctrl + C`.

### 3.7. Comprobar la base de datos

`/health` no consulta la base de datos. Para comprobar la conexión, con la API detenida:

```bash
python -c "from sqlalchemy import text; from app.core.database import engine; print(engine.connect().execute(text('select count(*) from gofit.socios')).scalar())"
```

Si imprime un número (puede ser `0`), la conexión funciona.

### Cada día

```bash
git checkout develop
git pull
source venv/Scripts/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

## 4. Problemas frecuentes

| Mensaje | Causa y solución |
|---|---|
| `ModuleNotFoundError: No module named 'fastapi'` | El entorno virtual no está activado o faltan las librerías (pasos 3.3 y 3.4) |
| `ModuleNotFoundError: No module named 'app'` | La terminal no está en la carpeta `GoFit` |
| `KeyError: 'DATABASE_URL'` | Falta el archivo `.env` o la línea `DATABASE_URL` (paso 3.5) |
| `password authentication failed` | La contraseña de `.env` no es la actual |
| `tenant/user not found` | El usuario o el host de `DATABASE_URL` están mal copiados |
| `could not translate host name` | Host mal escrito o sin conexión a internet. Si la contraseña tiene `@`, `#` o `/`, hay que codificarla |
| `Control de aplicaciones inteligentes ha bloqueado...` | Windows ha bloqueado una librería. Avisa al equipo antes de cambiar ajustes de seguridad |

Si algo falla más de 20 minutos, pregunta y adjunta el mensaje de error completo, **sin la contraseña**.

## 5. Estructura del proyecto

```
GoFit/
├── app/
│   ├── main.py              arranca la API y registra los routers
│   ├── core/
│   │   ├── config.py        lee DATABASE_URL del archivo .env
│   │   └── database.py      conexión con la base de datos
│   ├── socios/              US-01, US-02, US-03
│   ├── membresias/          US-04, US-05, US-06
│   ├── clases/              US-07, US-08, US-09 (clases y entrenadores)
│   └── inscripciones/       US-10, US-11, US-12
├── sql/                     copia de la definición de las tablas
├── .env.example             ejemplo de configuración
├── requirements.txt         librerías del proyecto
└── README.md
```

Cada funcionalidad tiene sus capas en archivos separados:

| Archivo | Qué contiene | Estado |
|---|---|---|
| `models.py` | La tabla vista desde Python | Hecho |
| `router.py` | Las direcciones de la API. Sin reglas de negocio | Creado, sin endpoints |
| `schemas.py` | Los datos que entran y salen | Se crea en cada historia |
| `service.py` | Las reglas de negocio. Sin nada de FastAPI | Se crea en cada historia |

El recorrido de una petición es siempre el mismo:

```
petición → router.py → service.py → models.py → base de datos
```

## 6. Base de datos

Las tablas **ya están creadas** en Supabase, en el esquema `gofit`.

| Tabla | Qué guarda | Columnas |
|---|---|---|
| `socios` | Personas inscritas en el gimnasio | id, nombre, apellidos, email, telefono, fecha_alta, activo |
| `membresias` | Periodo contratado por un socio | id, socio_id, fecha_inicio, fecha_fin, precio, cancelada |
| `entrenadores` | Quién imparte las clases | id, nombre, apellidos, email, especialidad, activo |
| `clases` | Horario semanal | id, entrenador_id, nombre, descripcion, dia_semana, hora, duracion_minutos, aforo_maximo, activa |
| `inscripciones` | Reserva de un socio para una clase en una fecha | id, socio_id, clase_id, fecha_clase, fecha_inscripcion |

```
socios ──< membresias
  │
  └──< inscripciones >── clases >── entrenadores
```

Reglas que la propia base de datos obliga a cumplir:

- El email no se repite entre socios ni entre entrenadores.
- `fecha_fin` no puede ser anterior a `fecha_inicio` y el precio no puede ser negativo.
- `dia_semana` va de 1 a 7. La duración y el aforo son mayores que 0.
- Un socio no puede reservar dos veces la misma clase en la misma fecha.
- No se puede borrar un registro que otro está usando.

**Normas sobre las tablas**

- **No ejecutes** los archivos de `sql/` en Supabase: las tablas ya existen. Están en el repositorio como referencia.
- La base de datos es compartida: lo que creas o borras lo ve todo el equipo. Usa datos inventados.
- Un cambio de tabla se acuerda con el equipo, se añade en un script nuevo (`sql/03_...sql`) y se actualiza su `models.py` en la misma pull request.

## 7. Cómo hacer una historia

1. Elige tu tarjeta en el tablero, asígnatela y muévela a **En progreso**.
2. Crea tu rama desde `develop` (ver [sección 9](#9-trabajo-con-git)).
3. Abre el `models.py` de tu carpeta para ver qué datos tiene la tabla.
4. Crea `schemas.py`: qué datos recibe y devuelve la API.
5. Crea `service.py`: las reglas y el acceso a la base de datos.
6. Añade los endpoints en `router.py`, con `summary` y `description`.
7. Arranca la API y prueba en `/docs` cada criterio de aceptación, también los casos de error.
8. Escribe los tests.
9. Sube la rama y abre la pull request.

No hace falta tocar `app/main.py`: los routers ya están registrados.

| Código | Cuándo se devuelve |
|---|---|
| 200 | Consulta o modificación correcta |
| 201 | Registro creado |
| 204 | Borrado o baja correcta, sin contenido |
| 400 | La petición no cumple una regla de negocio |
| 404 | El registro no existe |
| 409 | Conflicto: duplicado o sin plazas |
| 422 | Datos mal enviados (lo devuelve Pydantic automáticamente) |

## 8. Ejemplo completo de una funcionalidad

Este ejemplo usa unas **salas** que **no existen en el proyecto**. Sirve para copiar el patrón cambiando los nombres. La carpeta tendría además un `models.py` con la clase `Sala`.

`app/salas/schemas.py`

```python
from pydantic import BaseModel, ConfigDict, Field


class SalaCrear(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)


class SalaRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
```

`app/salas/service.py`

```python
from sqlalchemy.orm import Session

from app.salas.models import Sala
from app.salas.schemas import SalaCrear


def crear_sala(db: Session, datos: SalaCrear) -> Sala:
    sala = Sala(**datos.model_dump())
    db.add(sala)
    db.commit()
    db.refresh(sala)
    return sala


def obtener_sala(db: Session, sala_id: int) -> Sala | None:
    return db.get(Sala, sala_id)
```

`app/salas/router.py`

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.salas import service
from app.salas.schemas import SalaCrear, SalaRespuesta

router = APIRouter(prefix="/salas", tags=["Salas"])


@router.post(
    "",
    response_model=SalaRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear sala",
    description="Registra una sala nueva.",
)
def crear_sala(datos: SalaCrear, db: Session = Depends(get_db)):
    return service.crear_sala(db, datos)


@router.get(
    "/{sala_id}",
    response_model=SalaRespuesta,
    summary="Consultar sala",
    description="Devuelve una sala por su identificador.",
)
def obtener_sala(sala_id: int, db: Session = Depends(get_db)):
    sala = service.obtener_sala(db, sala_id)
    if sala is None:
        raise HTTPException(status_code=404, detail="La sala no existe")
    return sala
```

Qué hace cada parte:

- `schemas.py` rechaza con un 422 los datos que no cumplen las condiciones.
- `service.py` habla con la base de datos y no sabe nada de HTTP.
- `router.py` llama al service y decide el código de respuesta.
- `Depends(get_db)` entrega una sesión de base de datos y la cierra al terminar.

En tu carpeta, `router.py` **ya tiene** la línea `router = APIRouter(...)`: no la dupliques. El router de `clases` no tiene `prefix`, porque sirve `/clases` y `/entrenadores`; allí se escribe la dirección completa, por ejemplo `@router.get("/entrenadores")`.

## 9. Trabajo con Git

| Rama | Uso |
|---|---|
| `main` | Versión que se entrega |
| `develop` | Donde se une el trabajo de todo el equipo |
| `feature/US07` | Una rama por historia, con su número |

**Nadie trabaja directamente en `main` ni en `develop`.**

Empezar una historia (cambia `US07` por tu número):

```bash
git checkout develop
git pull
git checkout -b feature/US07
```

Guardar y subir el trabajo:

```bash
git status
git add app/clases
git status
git commit -m "feat: añade el registro de entrenadores"
git push -u origin feature/US07
```

Revisa siempre `git status` antes del commit: no debe aparecer `.env` ni archivos de otra funcionalidad.

Pedir que se una a `develop`:

1. Trae lo último con `git pull origin develop` y resuelve los conflictos si aparecen.
2. En GitHub, abre una **pull request** con destino `develop`.
3. En la descripción escribe `Closes #N`, donde `N` es el número de tu tarjeta.
4. Asigna a otra persona como revisora y mueve la tarjeta según corresponda.
5. Cuando esté aprobada, fusiónala con **Create a merge commit**.

| Prefijo del commit | Cuándo |
|---|---|
| `feat:` | Funcionalidad nueva |
| `fix:` | Corrección de un error |
| `test:` | Tests |
| `docs:` | Documentación |
| `chore:` | Configuración |
| `refactor:` | Reorganizar código sin cambiar lo que hace |

## 10. Reglas del equipo

1. Cada persona edita solo la carpeta de su historia.
2. `app/main.py` y `app/core/` no se cambian sin avisar al equipo.
3. Toda pull request la revisa otra persona.
4. Una librería nueva se añade a `requirements.txt` y se avisa al equipo.
5. Ninguna contraseña ni clave se escribe en el código, en GitHub o en documentos.
6. Las dudas se preguntan pronto.

## 11. Historias de usuario

El reparto y los criterios definitivos están en el tablero. **Si algo no coincide, manda la tarjeta.**

Primero las **esenciales** (US-01, 02, 04, 05, 07, 08, 10, 11) y después las **mejoras** (US-03, 06, 09, 12). US-00, el proyecto base, es el punto de partida de todas.

### Socios

**US-01: Registrar socio**
- `POST /socios` con nombre, apellidos y email devuelve 201 y el socio creado.
- Si el email ya existe, devuelve 409.
- Si faltan datos obligatorios o el email no es válido, devuelve 422.

**US-02: Consultar, editar y dar de baja un socio**
- `GET /socios/{id}` devuelve el socio, o 404 si no existe.
- `PUT /socios/{id}` modifica sus datos.
- `DELETE /socios/{id}` lo marca como inactivo, sin borrarlo.

**US-03: Listar socios con filtros y páginas**
- `GET /socios` devuelve la lista.
- `?activo=true` muestra solo los activos y `?nombre=ana` busca por nombre.
- `?pagina=2&tamano=10` devuelve la página pedida.

### Membresías

**US-04: Consultar, editar y cancelar membresías** (pendiente de confirmar en equipo)
- Se puede consultar y modificar una membresía.
- Cancelar la marca como cancelada, sin borrarla.
- Si la membresía no existe, devuelve 404.

**US-05: Asignar membresía a un socio**
- `POST /membresias` con socio, fecha de inicio, fecha de fin y precio devuelve 201.
- Si el socio no existe, devuelve 404.
- Si coincide en fechas con otra membresía activa del socio, devuelve 409.
- Si la fecha de fin es anterior a la de inicio o el precio es negativo, devuelve 422.

**US-06: Membresías vencidas o a punto de vencer**
- `GET /membresias?estado=vencida` lista las vencidas.
- `GET /membresias?vence_en_dias=7` lista las que vencen en los próximos 7 días.

### Entrenadores

**US-07: Gestionar entrenadores**
- Se puede crear, listar, consultar, editar y dar de baja entrenadores.
- Si el email ya existe, devuelve 409.
- Si el entrenador no existe, devuelve 404.

### Clases

**US-08: Crear clases**
- `POST /clases` con nombre, entrenador, día de la semana, hora y aforo devuelve 201.
- Si el entrenador no existe, devuelve 404.
- Si el aforo es 0 o menos, devuelve 422.

**US-09: Consultar el horario**
- `GET /clases?dia_semana=1` muestra las clases de ese día (1 es lunes).
- `GET /clases?entrenador_id=2` muestra las clases de ese entrenador.

### Inscripciones

Las clases se repiten cada semana y cada reserva es para una **fecha concreta**.

**US-10: Inscribir un socio en una clase**
- `POST /inscripciones` con socio, clase y fecha devuelve 201.
- Si el socio o la clase no existen, devuelve 404.
- Si no quedan plazas en esa fecha, devuelve 409.
- Si el socio ya tiene reserva para esa clase y fecha, devuelve 409.
- Si el socio no tiene membresía activa el día de la reserva y el día de la clase, devuelve 400.

US-10 usa socios, membresías y clases: conviene hacerla cuando esas partes existan.

**US-11: Cancelar una inscripción**
- `DELETE /inscripciones/{id}` devuelve 204 y la plaza queda libre.
- Si la inscripción no existe, devuelve 404.

**US-12: Ver y exportar los inscritos de una clase**
- `GET /clases/{id}/inscritos` devuelve los socios apuntados.
- `GET /clases/{id}/inscritos/csv` descarga la lista en un archivo CSV.

## 12. Tablero, terminado y entregables

Cada historia es una tarjeta (**issue**) del tablero de GitHub, que pasa por **Todo → En progreso → Hecho**.

**Una historia está terminada cuando:**

- [ ] Cumple todos sus criterios de aceptación.
- [ ] Tiene tests de los casos correctos y de los errores.
- [ ] Los endpoints aparecen en Swagger con su descripción.
- [ ] Otra persona ha revisado la pull request.
- [ ] Está unida a `develop`.

**Tests**

Hay dos tipos: unitarios (`test_service_*.py`, las reglas) e integración (`test_api_*.py`, los endpoints), dentro de `tests/<funcionalidad>/`. La configuración común y la base de datos de pruebas están **pendientes de decidir**. Los tests **nunca** usan la base de datos compartida.

**Entregables del proyecto**

- [ ] Repositorio en GitHub con el código.
- [ ] Diagrama entidad-relación de la base de datos.
- [ ] Documentación de la API: Swagger y `docs/api.md`.
- [ ] Tests unitarios y de integración pasando.
- [ ] Tablero Kanban con las historias.
- [ ] Retrospectiva.

## 13. Glosario

| Palabra | Qué significa |
|---|---|
| API | Programa que recibe peticiones y devuelve datos |
| Endpoint | Cada operación de la API, por ejemplo `GET /socios` |
| GET, POST, PUT, DELETE | Consultar, crear, modificar y borrar |
| CRUD | Crear, leer, actualizar y borrar |
| Swagger | Página en `/docs` para probar la API |
| Historia de usuario | Una cosa que la API debe saber hacer |
| Criterios de aceptación | Comprobaciones que dicen cuándo una historia está terminada |
| Issue | Tarjeta de GitHub |
| Rama | Línea de trabajo separada, para no afectar a los demás |
| Commit | Cambio guardado con un mensaje |
| Pull request | Petición para unir una rama con otra, con revisión |
| Conflicto | Dos cambios en las mismas líneas que hay que resolver a mano |
| Test | Código que comprueba que otro código funciona |
