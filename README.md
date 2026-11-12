# 🏠 Home Access - Core Backend (Database & API)

Este repositorio contiene la infraestructura central y la base de datos del sistema **Home Access**, un proyecto de control de acceso biométrico e IoT. 

Aquí se orquestan los servicios de base de datos (PostgreSQL con pgvector) y la API RESTful generada automáticamente con PostgREST, que sirve como puente entre la base de datos y las aplicaciones cliente (App Android y Face-API).

## 🏗️ Arquitectura del Proyecto

Este repositorio está diseñado para funcionar en conjunto con el repositorio `face-api` (backend en Python/FastAPI). La comunicación entre ambos se realiza a través de una red Docker externa compartida llamada `red-servidor`.

*   **Base de Datos (`postgres_db`)**: PostgreSQL 15 extendido con `pgvector` para búsquedas de similitud biométrica y `pgcrypto` para hashing de contraseñas.
*   **API REST (`postgrest_api`)**: PostgREST expone las tablas y funciones SQL de manera automática, validando los JWT emitidos por Face-API.

## 🛠️ Tecnologías Utilizadas

*   **Docker & Docker Compose**: Orquestación de contenedores.
*   **PostgreSQL 15**: Motor de base de datos relacional.
*   **pgvector**: Extensión para almacenamiento y búsqueda de vectores faciales.
*   **PostgREST**: API RESTful de alto rendimiento sobre PostgreSQL.

## 📂 Estructura de la Base de Datos

El esquema inicial se carga automáticamente al levantar el contenedor por primera vez (gracias al archivo `init.sql` montado en `/docker-entrypoint-initdb.d/`). Las tablas principales son:

*   `usuarios`: Datos personales y credenciales (hash de contraseña).
*   `rostros_facial`: Embeddings faciales (vectores de 512 dimensiones) asociados a un usuario.
*   `usuario_pin`: PINes de seguridad de 4 dígitos (hasheados) para autenticación secundaria.
*   `logs_acceso`: Registro de auditoría de todos los intentos de acceso (facial, PIN, etc.).
*   `notificaciones_pendientes`: Cola de mensajes para el worker de WhatsApp.
*   `configuracion_sistema`: Variables de configuración dinámica (ej. el chat_id de destino de WhatsApp).

## 🚀 Cómo levantar el proyecto (Desarrollo)

### Prerrequisitos
*   Tener Docker y Docker Compose instalados.
*   La red externa `red-servidor` debe existir (`docker network create red-servidor`).
*   La carpeta del repositorio `face-api` debe estar clonada en `/media/nextcloud_data/face-api/` (según la configuración del `docker-compose.yml`).

### Variables de Entorno
Crea un archivo `.env` en la raíz de este repositorio (basado en el siguiente ejemplo) para inyectar las credenciales de forma segura:

```env
POSTGRES_USER=tu_usuario
POSTGRES_PASSWORD=tu_contraseña_segura
POSTGRES_DB=access_control_db
JWT_SECRET=tu_clave_secreta_para_firmar_tokens
WAHA_URL=http://waha:3000
WAHA_API_KEY=tu_api_key_de_waha
WAHA_SESSION=nombre_de_tu_sesion_waha