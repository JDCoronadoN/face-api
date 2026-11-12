# 🧠 Face-API - Backend de Autenticación y Reconocimiento Facial

Este repositorio contiene el microservicio principal del sistema **Home Access**. Desarrollado en Python con FastAPI, es el encargado de gestionar la lógica de negocio: autenticación de usuarios, generación de tokens JWT, validación de PINes, y la ejecución de tareas asíncronas (como el envío de notificaciones a WhatsApp y la apertura de la chapa física vía Arduino).

## 🏗️ Arquitectura del Proyecto

Este servicio se comunica con:
1.  **PostgreSQL/PostgREST** (repositorio `Home_Access`): Para leer y escribir datos, y validar los JWT.
2.  **WAHA (WhatsApp HTTP API)**: Para enviar notificaciones de acceso en tiempo real a un grupo de WhatsApp.
3.  **Arduino (IoT)**: Para enviar la señal física de apertura de la puerta.

## 🛠️ Tecnologías Utilizadas

*   **Python 3.11**: Lenguaje base.
*   **FastAPI**: Framework web para la creación de la API REST.
*   **Uvicorn**: Servidor ASGI de alto rendimiento.
*   **psycopg2**: Conector de PostgreSQL para Python.
*   **httpx**: Cliente HTTP para comunicarse con WAHA.
*   **passlib & python-jose**: Para hashing de contraseñas/PINes y generación/validación de JWT.
*   **Docker**: Para el despliegue del servicio.

## 📂 Estructura del Código

*   `app/main.py`: Punto de entrada de FastAPI, define los endpoints (`/login`, `/register`, `/login_pin`, etc.) y el evento de arranque (startup).
*   `app/auth.py`: Utilidades de seguridad (hashing y creación de tokens).
*   `app/database.py`: Conexión a PostgreSQL.
*   `app/notifier.py`: Worker asíncrono (hilo) que se ejecuta en segundo plano. Vigila la tabla `notificaciones_pendientes` en la base de datos, envía mensajes a WAHA y llama al Arduino para abrir la puerta.
*   `app/face_service.py`: Lógica para la extracción de embeddings faciales (aunque en el flujo actual, la app Android hace el trabajo pesado).

## 🚀 Cómo levantar el proyecto (Desarrollo)

### Prerrequisitos
*   Docker y Docker Compose.
*   La red externa `red-servidor` debe existir.

### Variables de Entorno
Crea un archivo `.env` en la raíz de este repositorio:

```env
POSTGRES_USER=tu_usuario
POSTGRES_PASSWORD=tu_contraseña_segura
POSTGRES_DB=access_control_db
JWT_SECRET=tu_clave_secreta_para_firmar_tokens
SIMILARITY_THRESHOLD=0.75
WAHA_URL=http://waha:3000
WAHA_API_KEY=tu_api_key_de_waha
WAHA_SESSION=nombre_de_tu_sesion_waha
NOTIF_INTERVALO=5
NOTIF_MAX_INTENTOS=5
```
Pasos para iniciar
```bash
# 1. Clonar el repositorio
git clone <url-del-repo>
cd face-api

# 2. Asegurarse de tener el archivo .env

# 3. Construir y levantar el contenedor
docker compose up -d --build
```
⚠️ Importante: El Worker de Notificaciones
Al iniciar, el archivo main.py lanza automáticamente el worker de notifier.py en un hilo separado. Si modificas el código de notifier.py, debes reiniciar el contenedor (docker restart face-api) para que los cambios surtan efecto.

🧪 Endpoints Principales
POST /login: Autenticación con correo/contraseña. Devuelve un JWT.

POST /register: Registro de nuevos usuarios (hashea la contraseña).

POST /login_pin: Autenticación utilizando un PIN de 4 dígitos.

POST /register_pin: Asigna un PIN hasheado a un usuario existente.

Desarrollado por Jorge Daniel Coronado Nova para el proyecto Home Access.