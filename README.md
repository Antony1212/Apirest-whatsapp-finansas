# WhatsApp Bot — Gastos y Préstamos

Bot de WhatsApp con lenguaje natural para registrar gastos, préstamos y presupuestos personales.  
Stack: **FastAPI · PostgreSQL · OpenWA · Groq (llama-3.1-8b-instant)**

---

## Requisitos previos

| Herramienta | Versión mínima | Notas |
|---|---|---|
| Python | 3.14+ | Usar el instalador oficial de python.org |
| PostgreSQL | 15+ | O Docker (ver paso 2) |
| Node.js | 18+ | Para levantar OpenWA |
| npm | 9+ | Incluido con Node.js |

---

## Arquitectura del sistema

```
WhatsApp ──► OpenWA (puerto 2785) ──► POST /webhook ──► FastAPI (puerto 8000) ──► PostgreSQL (puerto 5433)
                                             │
                                         X-API-Key
                                       (seguridad)
```

Se necesitan levantar **3 servicios** en orden:
1. PostgreSQL
2. FastAPI (la API del bot)
3. OpenWA (gateway de WhatsApp)

---

## Paso 1 — Clonar y preparar el proyecto

```bash
cd "ruta/donde/quieras/el/proyecto"
# El proyecto ya debería estar en: apirestwhatsapp/
# Carpetas relevantes:
#   apirestwhatsapp/api/     ← FastAPI (este README)
#   apirestwhatsapp/OpenWA/  ← Gateway de WhatsApp
```

---

## Paso 2 — Base de datos PostgreSQL

### Opción A — Docker (recomendado)

```powershell
docker run -d `
  --name whatsapp-db `
  -e POSTGRES_USER=postgres `
  -e POSTGRES_PASSWORD=postgres123 `
  -e POSTGRES_DB=whatsapp `
  -p 5433:5432 `
  postgres:15
```

### Opción B — PostgreSQL instalado localmente

1. Abrir pgAdmin o psql
2. Crear base de datos: `whatsapp`
3. Usuario: `postgres` / Contraseña: `postgres123`
4. Ajustar el puerto en `.env` si es diferente (por defecto usa 5433)

> Las tablas se crean automáticamente al iniciar la API por primera vez.

---

## Paso 3 — Configurar variables de entorno

Crear el archivo `api/.env` (en la misma carpeta que este README):

```env
# Gateway de WhatsApp
OPENWA_URL=http://localhost:2785
OPENWA_API_KEY=dev-admin-key          # Clave compartida con OpenWA (ver Paso 7)
OPENWA_SESSION_ID=prueba-2            # Nombre de la sesión creada en OpenWA

# API
PORT=8000
LOG_LEVEL=INFO

# Base de datos
DATABASE_URL=postgresql+psycopg://postgres:postgres123@localhost:5433/whatsapp

# IA — Groq (gratuito en groq.com)
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx

# Seguridad — PIN de acceso para usuarios nuevos (dejar vacío para deshabilitar)
ACCESS_PIN=151211

# Zona horaria para cálculo de gastos "hoy / esta semana / este mes"
TIMEZONE=America/Lima
```

> **GROQ_API_KEY**: crear cuenta gratuita en https://console.groq.com y generar una API key.

---

## Paso 4 — Instalar dependencias Python y levantar la API

```powershell
# Desde la carpeta api/
cd api

# Crear entorno virtual (una sola vez)
python -m venv .venv

# Activar entorno virtual
.venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -e .

# Levantar la API
uvicorn src.infrastructure.http.server:create_app --factory --host 0.0.0.0 --port 8000 --reload
```

Verificar que esté funcionando abriendo en el navegador: **http://localhost:8000/docs**

---

## Paso 5 — Levantar OpenWA

```powershell
# Desde la carpeta OpenWA/
cd OpenWA

# Instalar dependencias (primera vez)
npm install

# Levantar
npm run start:dev
```

Esperar hasta ver en consola:
```
Application is running on: http://localhost:2785
```

Luego abrir el dashboard en el navegador: **http://localhost:2785**

---

## Paso 6 — Conectar WhatsApp (escanear QR)

1. En el dashboard de OpenWA, ir a **Sessions**
2. Crear una nueva sesión con el nombre `prueba-2` (debe coincidir con `OPENWA_SESSION_ID` en `.env`)
3. Escanear el código QR con WhatsApp del teléfono del bot
4. Esperar a que el estado cambie a `CONNECTED`

---

## Paso 7 — Registrar el Webhook

Ejecutar este comando **una sola vez** para que OpenWA notifique a la API en cada mensaje recibido:

```powershell
Invoke-RestMethod `
  -Uri "http://localhost:2785/api/sessions/prueba-2/webhooks" `
  -Method POST `
  -Headers @{ "x-api-key" = "dev-admin-key" } `
  -ContentType "application/json" `
  -Body '{"url":"http://localhost:8000/webhook","events":["message.received"],"headers":{"X-API-Key":"dev-admin-key"}}'
```

Verificar que quedó registrado:
```powershell
Invoke-RestMethod `
  -Uri "http://localhost:2785/api/sessions/prueba-2/webhooks" `
  -Method GET `
  -Headers @{ "x-api-key" = "dev-admin-key" }
```

---

## Verificación final

Enviar un mensaje desde cualquier teléfono al número del bot. Si todo está correcto:
- El primer mensaje solicitará el PIN de acceso
- Tras ingresar el PIN correcto, se mostrará el mensaje de bienvenida
- Escribir `ayuda` para ver todos los comandos disponibles

---

## Comandos del bot

| Comando de ejemplo | Descripción |
|---|---|
| `gasté 50 en almuerzo` | Registra un gasto |
| `gastos` / `historial` | Lista los gastos del mes |
| `gastos hoy` / `gastos semana` | Gastos filtrados por período |
| `resumen` | Total gastado por categoría |
| `borrar último` | Elimina el último gasto registrado |
| `borrar 2` | Elimina el gasto número 2 de la lista |
| `presupuesto comida 300` | Establece límite mensual por categoría |
| `presupuestos` | Ver todos los presupuestos y uso actual |
| `presté 100 a Juan` | Registra un préstamo otorgado |
| `me prestaron 200 Carlos` | Registra un préstamo recibido |
| `préstamos` | Lista todos los préstamos |
| `Juan me pagó` | Marca como cobrado un préstamo |
| `le pagué a Carlos` | Marca como pagado un préstamo |
| `ayuda` | Muestra todos los comandos |

---

## Estructura del proyecto

```
api/
├── src/
│   ├── domain/              # Entidades y puertos (interfaces)
│   │   ├── expense/
│   │   ├── loan/
│   │   └── message/
│   ├── application/         # Casos de uso y lógica del bot
│   │   ├── bot/
│   │   │   ├── bot_handler.py       # Orquestador principal
│   │   │   ├── nlp_parser.py        # Interpretación con Groq
│   │   │   ├── command_parser.py    # Comandos tipados
│   │   │   └── response_formatter.py
│   │   ├── expense/
│   │   └── loan/
│   ├── infrastructure/      # Implementaciones concretas
│   │   ├── database/
│   │   │   ├── engine.py
│   │   │   └── models.py            # Tablas SQLAlchemy
│   │   ├── repositories/            # Acceso a PostgreSQL
│   │   ├── scheduler/               # Tareas programadas
│   │   │   ├── monthly_summary.py   # Resumen el día 1 a las 08:00
│   │   │   └── cleanup_states.py    # Limpia estados expirados cada 6h
│   │   ├── openwa/
│   │   │   └── client.py            # Envío de mensajes vía OpenWA
│   │   └── http/
│   │       ├── routes/webhook.py    # Endpoint POST /webhook
│   │       └── server.py            # App FastAPI + lifespan
│   └── shared/
│       └── config.py                # Variables de entorno (.env)
├── pyproject.toml
├── .env                             # NO subir a git
└── README.md
```

---

## Tablas en PostgreSQL

| Tabla | Descripción |
|---|---|
| `users` | Usuarios registrados (chat_id, phone, first_seen) |
| `messages` | Historial de todos los mensajes recibidos |
| `expenses` | Gastos registrados por usuario |
| `loans` | Préstamos otorgados y recibidos |
| `budgets` | Límites de presupuesto por categoría |
| `bot_states` | Estados temporales del bot (PIN pendiente, confirmaciones) |

---

## Tareas programadas (automáticas)

| Tarea | Frecuencia | Descripción |
|---|---|---|
| Resumen mensual | Día 1 de cada mes a las 08:00 | Envía resumen de gastos por WhatsApp a cada usuario |
| Limpieza de estados | Cada 6 horas | Elimina estados de bot expirados de la DB |

---

## Seguridad

- **X-API-Key**: OpenWA envía la clave configurada en `OPENWA_API_KEY` con cada webhook. La API la valida antes de procesar.
- **PIN de acceso**: Los usuarios nuevos deben ingresar el PIN antes de poder usar el bot.
- **Rate limiting**: Máximo 10 mensajes por minuto por usuario (drop silencioso si se supera).
- **Anti-prompt injection**: Mensajes con patrones sospechosos son bloqueados antes de llegar a Groq.

---

## Solución de problemas

**La API no conecta a PostgreSQL**
- Verificar que el contenedor Docker esté corriendo: `docker ps`
- Verificar que el puerto en `DATABASE_URL` coincida con el `-p` del `docker run`

**OpenWA no envía webhooks**
- Verificar que el webhook esté registrado (Paso 7)
- Si OpenWA y la API están en máquinas distintas, usar la IP real en vez de `localhost`

**El bot no responde a los mensajes**
- Revisar logs de la API para ver si llegan los webhooks
- Verificar que la sesión de WhatsApp en OpenWA esté en estado `CONNECTED`

**Error "Invalid API key" en los logs**
- El `X-API-Key` enviado por OpenWA no coincide con `OPENWA_API_KEY` en `.env`
- Verificar que al registrar el webhook (Paso 7) el header `X-API-Key` tenga el mismo valor que `OPENWA_API_KEY`
