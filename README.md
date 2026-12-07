# Sport Club · Aplicación móvil (Flet)

**Estudiante:** Brandon Ospina
**Guía:** Fundamentos de Aplicaciones Móviles (CEFIT)

Aplicación móvil en [Flet](https://flet.dev) para el proyecto **Sport Club**, el mismo de la actividad web en Laravel ([aplicacion-web-sport-club](https://github.com/sazorypk/aplicacion-web-sport-club)). La app **no tiene base de datos propia**: todos los datos se leen y se guardan con la **API v1 en producción** (`https://sportclub.elnexusdigital.com/api/v1`). Por eso, lo que se registra en el móvil se ve en la web, y lo que se registra en la web se ve en el móvil.

## Funcionalidades

| Módulo | Qué hace | Endpoints |
| --- | --- | --- |
| Inicio de sesión | Login con nombre de usuario (como en la web) o correo y contraseña, token guardado en el dispositivo, cierre de sesión que revoca el token, menú según el rol | `POST /login`, `GET /me`, `POST /logout` |
| Membresías (entidad principal) | Crear, editar, registrar pago y cancelar o eliminar, con formulario validado. Totales acumulados (vigentes, pendientes, valor vigente) | `/memberships`, `POST /payments` |
| Planes (clasificación) | El administrador crea, edita y elimina planes. PieChart y BarChart de membresías por plan. Búsqueda y filtro por estado | `/plans` |
| Historial | DataTable con paginación, columnas ordenables y filtros por fecha (DatePicker), plan, sede, estado y descripción. Editar o eliminar | `GET /memberships?status=&plan_id=&sede_id=&from=&to=&search=` |
| Dashboard | Indicadores clave, comparativo del mes actual contra el anterior, BarChart por mes, LineChart de ingresos y últimos registros | `GET /dashboard`, `/memberships`, `/payments` |
| Alertas (regla de negocio) | Estados automáticos **Por vencer** y **Vencida**, alerta de **Pago pendiente**, notificación al iniciar sesión e historial de eventos | `/memberships` |
| Pagos (solo administrador) | Listado paginado con filtros por estado y fechas, y anulación de pagos | `/payments` |
| Clima de sedes (API pública) | Clima actual de Open-Meteo **a través del backend del proyecto**, nunca directo | `GET /sedes/{id}/clima` |

### Regla de negocio especial

- Una membresía activa que vence en 7 días o menos queda **Por vencer** (`DIAS_ALERTA_VENCIMIENTO` en `config.py`).
- Si su fecha de fin ya pasó, el estado automático es **Vencida**.
- Una membresía pendiente con más de 3 días sin pago genera **Pago pendiente** (`DIAS_MAX_PENDIENTE`).
- Al iniciar sesión aparece un aviso si hay alertas. La pantalla *Alertas* muestra las activas y el historial de eventos (alertas, activaciones por pago y cancelaciones), calculados con los datos de la API.

### Roles

- **master (administrador):** ve todas las membresías, administra planes, cambia el estado de las membresías y tiene la opción *Pagos*.
- **member (miembro):** ve solo sus membresías y consulta el catálogo de planes. Las acciones que la API rechazaría (403) no se le ofrecen.

## Arquitectura (MVC adaptado a Flet)

```
app-movil-sport-club/
├── main.py                 # Punto de entrada y controlador (sesión, navegación, tema)
├── config.py               # URL base de la API y configuración general (única fuente de la URL)
├── models.py               # Clases de datos: User, Plan, Sede, Membership, Payment, Clima...
├── validators.py           # Validaciones de texto, números, fechas y selecciones
├── services/
│   ├── api_client.py       # Cliente HTTP central: URL base, encabezados, token Bearer y errores
│   ├── auth_service.py     # Login, sesión persistente y logout
│   ├── planes_service.py   # Un servicio por entidad...
│   ├── sedes_service.py
│   ├── membresias_service.py
│   ├── pagos_service.py
│   ├── dashboard_service.py
│   ├── clima_service.py    # API pública a través del backend
│   └── alertas_service.py  # Regla de negocio
├── ui/
│   ├── theme.py            # Tema claro/oscuro y paleta de estados
│   ├── components.py       # Custom controls (herencia y composición)
│   └── screens/            # Pantallas: login, dashboard, membresías, planes, historial, pagos, alertas, clima
└── tests/                  # Pruebas de validaciones, cliente HTTP y regla de negocio
```

Flujo: **pantalla → servicio de la entidad → `ApiClient` → API Laravel**. Las pantallas nunca arman URLs ni encabezados.

### Manejo de respuestas de la API

| Respuesta | Comportamiento |
| --- | --- |
| 401 | Se borra el token y se vuelve al inicio de sesión con un aviso |
| 403 | Aviso "Tu rol no tiene permiso..." y la acción no se ofrece a ese rol |
| 422 | El mensaje de cada campo se muestra debajo del campo del formulario |
| 429 | Aviso para esperar antes de reintentar el login |
| Sin conexión, timeout o 5xx | Pantalla de error con botón **Reintentar**, sin cerrar la app |

### Controles Flet usados

`DataTable` (historial y pagos, columnas ordenables), `AlertDialog` (confirmaciones y formularios), `DatePicker` (filtros de fecha), `Dropdown` (planes y sedes cargados desde la API), `NavigationDrawer` (menú según rol), `BarChart`, `PieChart` y `LineChart` (paquete `flet-charts`), `SharedPreferences` (token y tema), `Theme` y `ThemeMode` (tema claro y oscuro).

## Instalación

Requisitos: Python 3.10 o superior.

```bash
git clone https://github.com/sazorypk/app-movil-sport-club.git
cd app-movil-sport-club
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuración de la URL de la API

La URL está solo en `config.py` (`API_BASE_URL`). Por defecto apunta a producción. Para usar otra, por ejemplo la API local de Laravel, define la variable de entorno antes de ejecutar:

```bash
# Windows (PowerShell)
$env:SPORTCLUB_API_URL="http://127.0.0.1:8000/api/v1"
# Linux / macOS
export SPORTCLUB_API_URL="http://127.0.0.1:8000/api/v1"
```

## Ejecución

```bash
flet run            # ventana de escritorio
flet run --web      # en el navegador
flet run --android  # en el celular con la app Flet (misma red Wi-Fi)
```

También funciona con `python main.py`. Para generar el APK:

```bash
flet build apk --product "Sport Club"
```

### Logo e íconos

El logo es el mismo de la aplicación web (`public/assets/img/logo.png`) y está en `assets/`:

| Archivo | Uso |
| --- | --- |
| `assets/logo.png` | Logo de la pantalla de inicio de sesión |
| `assets/icon.png` | Ícono de la APK (Flet lo toma al ejecutar `flet build apk`) |
| `assets/favicon.png` y `assets/icons/` | Favicon e íconos de la versión web (`flet run --web`) |
| `assets/icon.ico` | Ícono de la ventana en Windows |
| `assets/manifest.json` | Nombre e íconos de la app instalable desde el navegador |

Usa una cuenta creada en la web de Sport Club. No hay usuarios ni contraseñas en el repositorio.

## Pruebas

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

## Seguridad

- El repositorio no contiene tokens ni credenciales.
- El token se guarda solo en el almacenamiento local del dispositivo y se revoca en el servidor al cerrar sesión.
