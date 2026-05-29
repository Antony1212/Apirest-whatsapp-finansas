# WhatsApp Bot — Gastos y Préstamos

Bot de WhatsApp con lenguaje natural para registrar gastos, préstamos y presupuestos personales.  
Stack: **FastAPI · PostgreSQL · OpenWA · Groq (llama-3.1-8b-instant)**

---

## Requisitos previos

| Herramienta | Versión mínima | Notas |
|---|---|---|
| Python | 3.14+ | Usar el instalador oficial de python.org |
| uv | cualquiera | `pip install uv` |
| Docker | cualquiera | Para levantar PostgreSQL |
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
1. PostgreSQL (Docker)
2. FastAPI (la API del bot)
3. OpenWA (gateway de WhatsApp)

---

## Recuperación desde cero

Checklist completo para levantar el sistema en una máquina nueva o tras un fallo:

```
[ ] 1. Clonar el repositorio
[ ] 2. Levantar PostgreSQL con Docker
[ ] 3. Crear el archivo .env
[ ] 4. Instalar dependencias Python (uv sync)
[ ] 5. Levantar la API
[ ] 6. Levantar OpenWA
[ ] 7. Conectar WhatsApp (escanear QR)
[ ] 8. Registrar el webhook en OpenWA
```

---

## Paso 1 — Clonar el repositorio

```bash
git clone https://github.com/Antony1212/Apirest-whatsapp-finansas.git
cd Apirest-whatsapp-finansas
```

---

## Paso 2 — Base de datos PostgreSQL

Desde la carpeta `api/`, levantar con Docker Compose:

```bash
cd api
docker compose up -d
```

Verificar que esté corriendo:
```bash
docker ps
```

Deberías ver el contenedor `whatsapp_postgres` con estado `Up`.

> Las tablas se crean automáticamente al iniciar la API por primera vez.

---

## Paso 3 — Configurar variables de entorno

Copiar el archivo de ejemplo y completar los valores:

```bash
cp .env.example .env
```

Editar `.env` con los valores reales:

```env
# Gateway de WhatsApp
OPENWA_URL=http://localhost:2785
OPENWA_API_KEY=tu-api-key-de-openwa
OPENWA_SESSION_ID=nombre-de-tu-sesion

# Base de datos
DATABASE_URL=postgresql+psycopg://postgres:postgres123@localhost:5433/whatsapp

# IA — Groq (gratuito en groq.com)
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx

# Administrador — número sin + ni espacios (ej: 51999888777)
ADMIN_PHONE=51999888777

# PIN de acceso (legado — dejar vacío, se usa sistema de invite codes)
ACCESS_PIN=

# Servidor
PORT=8000
LOG_LEVEL=INFO
TIMEZONE=America/Lima
```

> **GROQ_API_KEY**: crear cuenta gratuita en https://console.groq.com y generar una API key.  
> **ADMIN_PHONE**: el número del administrador puede generar códigos de invitación para nuevos usuarios.

---

## Paso 4 — Instalar dependencias y levantar la API

```bash
# Desde la carpeta api/
cd api

# Instalar dependencias con uv (crea el .venv automáticamente)
uv sync

# Levantar la API
uv run python main.py
```

Verificar que esté funcionando: **http://localhost:8000/docs**

---

## Paso 5 — Levantar OpenWA

```bash
# Desde la carpeta OpenWA/
cd ../OpenWA

# Instalar dependencias (primera vez)
npm install

# Levantar
npm run start:dev
```

Esperar hasta ver en consola:
```
Application is running on: http://localhost:2785
```

Luego abrir el dashboard: **http://localhost:2785**

---

## Paso 6 — Conectar WhatsApp (escanear QR)

1. En el dashboard de OpenWA ir a **Sessions**
2. Crear una nueva sesión con el nombre que pusiste en `OPENWA_SESSION_ID`
3. Escanear el código QR con el teléfono del bot
4. Esperar a que el estado cambie a `CONNECTED`

---

## Paso 7 — Registrar el Webhook

Ejecutar **una sola vez** para que OpenWA notifique a la API en cada mensaje:

```powershell
# PowerShell
Invoke-RestMethod `
  -Uri "http://localhost:2785/api/sessions/TU_SESSION_ID/webhooks" `
  -Method POST `
  -Headers @{ "x-api-key" = "TU_OPENWA_API_KEY" } `
  -ContentType "application/json" `
  -Body '{"url":"http://localhost:8000/webhook","events":["message.received"],"headers":{"X-API-Key":"TU_OPENWA_API_KEY"}}'
```

```bash
# bash / Linux / VPS
curl -X POST "http://localhost:2785/api/sessions/TU_SESSION_ID/webhooks" \
  -H "x-api-key: TU_OPENWA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"http://localhost:8000/webhook","events":["message.received"],"headers":{"X-API-Key":"TU_OPENWA_API_KEY"}}'
```

Verificar que quedó registrado:
```bash
curl "http://localhost:2785/api/sessions/TU_SESSION_ID/webhooks" \
  -H "x-api-key: TU_OPENWA_API_KEY"
```

---

## Verificación final

Enviar un mensaje desde cualquier teléfono al número del bot:
- **Usuario nuevo**: recibirá una solicitud de código de invitación
- El administrador genera códigos con: `generar invitacion`
- Tras ingresar el código correcto, se mostrará el mensaje de bienvenida
- Escribir `ayuda` para ver todos los comandos disponibles

---

## Comandos del bot

| Comando de ejemplo | Descripción |
|---|---|
| `gasté 50 en almuerzo` | Registra un gasto |
| `gastos` / `historial` | Lista los gastos del mes |
| `gastos hoy` / `gastos semana` | Gastos filtrados por período |
| `resumen` | Total gastado por categoría |
| `borra mi último gasto` | Elimina el último gasto registrado |
| `borra el gasto 2` | Elimina el gasto número 2 de la lista |
| `mi presupuesto para comida es 300` | Establece límite mensual por categoría |
| `presupuestos` | Ver todos los presupuestos y uso actual |
| `le presté 100 a Juan` | Registra un préstamo otorgado |
| `Juan me prestó 200` | Registra un préstamo recibido |
| `prestamos` | Lista todos los préstamos |
| `Juan me pagó` | Marca como cobrado un préstamo |
| `le pagué a Juan` | Marca como pagado un préstamo |
| `ayuda` | Muestra todos los comandos |

**Comandos del administrador:**

| Comando | Descripción |
|---|---|
| `generar invitacion` | Genera un código de invitación de un solo uso |
| `ver invitaciones` | Lista todos los códigos generados y su estado |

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
├── alembic/                         # Migraciones de base de datos
├── docker-compose.yml               # PostgreSQL en Docker
├── pyproject.toml
├── .env                             # NO subir a git (está en .gitignore)
├── .env.example                     # Plantilla de variables de entorno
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
| `bot_states` | Estados temporales del bot (auth pendiente, confirmaciones) |
| `invite_codes` | Códigos de invitación generados por el admin |

---

## Tareas programadas (automáticas)

| Tarea | Frecuencia | Descripción |
|---|---|---|
| Resumen mensual | Día 1 de cada mes a las 08:00 | Envía resumen del mes anterior por WhatsApp a cada usuario |
| Limpieza de estados | Cada 6 horas | Elimina estados de bot expirados de la DB |

---

## Seguridad

- **X-API-Key**: OpenWA envía la clave configurada en `OPENWA_API_KEY` con cada webhook. La API la valida antes de procesar.
- **Invite codes**: Los usuarios nuevos deben ingresar un código de invitación de un solo uso generado por el admin.
- **Rate limiting**: Máximo 10 mensajes por minuto por usuario (drop silencioso si se supera).
- **Anti-prompt injection**: Mensajes con patrones sospechosos son bloqueados antes de llegar a Groq.

---

## Migraciones de base de datos

Las tablas se crean automáticamente al iniciar la API. Para cambios futuros en el esquema:

```bash
# Generar migración
uv run alembic revision --autogenerate -m "descripcion del cambio"

# Aplicar migración
uv run alembic upgrade head
```

---

## Solución de problemas

**La API no conecta a PostgreSQL**
- Verificar que el contenedor Docker esté corriendo: `docker ps`
- Verificar que el puerto en `DATABASE_URL` sea `5433` (el compose mapea 5433→5432)

**OpenWA no envía webhooks**
- Verificar que el webhook esté registrado (Paso 7)
- Si OpenWA y la API están en máquinas distintas, usar la IP real en vez de `localhost`

**El bot no responde a los mensajes**
- Revisar logs de la API para ver si llegan los webhooks
- Verificar que la sesión de WhatsApp en OpenWA esté en estado `CONNECTED`

**Error "Invalid API key" en los logs**
- El `X-API-Key` enviado por OpenWA no coincide con `OPENWA_API_KEY` en `.env`
- Verificar que al registrar el webhook el header `X-API-Key` tenga el mismo valor que `OPENWA_API_KEY`

**Usuario nuevo no recibe solicitud de código de invitación**
- Verificar que `ADMIN_PHONE` esté configurado correctamente en `.env`
- El admin debe enviar `generar invitacion` para obtener un código y compartirlo con el usuario nuevo
