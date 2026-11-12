from fastapi import FastAPI, HTTPException, status, UploadFile, File, Form, Depends, Header
from pydantic import BaseModel
from .auth import verify_password, get_password_hash, create_access_token
from .database import get_db_connection
import psycopg2
import numpy as np

app = FastAPI(title="Face API - Corosolution")

class UserRegister(BaseModel):
    nombre: str
    apellido: str
    correo: str
    password: str
    rol: str = "user"

class UserLogin(BaseModel):
    correo: str
    password: str

class PinRegisterRequest(BaseModel):
    usuario_id: str
    pin: str

class PinLoginRequest(BaseModel):
    correo: str
    pin: str
    
@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/register")
def register(user: UserRegister):
    conn = get_db_connection()
    cur = conn.cursor()
    hashed = get_password_hash(user.password)
    try:
        cur.execute("""
            INSERT INTO usuarios (nombre, apellido, correo, password_hash, rol)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, correo, rol, activo, creado_en;
        """, (user.nombre, user.apellido, user.correo, hashed, user.rol))
        new_user = cur.fetchone()
        conn.commit()
        return {
            "usuario_id": new_user[0],
            "correo": new_user[1],
            "rol": new_user[2],
            "activo": new_user[3],
            "creado_en": new_user[4].isoformat()
        }
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El correo ya está registrado"
        )
    finally:
        cur.close()
        conn.close()

@app.post("/login")
def login(credentials: UserLogin):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, correo, password_hash, rol, activo FROM usuarios WHERE correo ILIKE %s",
        (credentials.correo,)
    )
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user or not verify_password(credentials.password, user[2]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas"
        )
    if not user[4]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo"
        )

    token_data = {
        "sub": str(user[0]),
        "correo": user[1],
        "rol": user[3],
        "role": user[3]     # PostgREST lee este campo (crearemos los roles después)
    }
    access_token = create_access_token(data=token_data)
    return {"access_token": access_token, "token_type": "bearer"}
class ChangePasswordRequest(BaseModel):
    correo: str
    old_password: str
    new_password: str

@app.post("/change_password")
def change_password(data: ChangePasswordRequest):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # Verificar usuario y contraseña anterior
        cur.execute("SELECT id, password_hash FROM usuarios WHERE correo = %s", (data.correo,))
        user = cur.fetchone()
        
        if not user or not verify_password(data.old_password, user[1]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Contraseña actual incorrecta o correo no encontrado"
            )
        
        # Generar nuevo hash y actualizar
        new_hash = get_password_hash(data.new_password)
        cur.execute("UPDATE usuarios SET password_hash = %s WHERE id = %s", (new_hash, user[0]))
        conn.commit()
        return {"status": "success", "message": "Contraseña actualizada correctamente"}
    finally:
        cur.close()
        conn.close()

@app.post("/register_face")
def register_face(
    usuario_id: str = Form(...),
    file: UploadFile = File(...)
):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # 1. Leer la imagen subida en memoria
        image_bytes = file.file.read()
        
        # TODO: Aquí integras tu lógica de DeepFace / face-api para extraer el vector de 128 dimensiones.
        # Ejemplo simulado del embedding (debe ser una lista o array de 128 floats para pgvector):
        # vector_embedding = [0.1] * 128 
        
        # 2. Guardar en la tabla rostros_facial
        # cur.execute(
        #     "INSERT INTO rostros_facial (usuario_id, vector_embedding) VALUES (%s, %s)",
        #     (usuario_id, vector_embedding)
        # )
        # conn.commit()
        
        return {
            "status": "success", 
            "message": f"Rostro registrado correctamente para el usuario {usuario_id}"
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al procesar el rostro: {str(e)}"
        )
    finally:
        cur.close()
        conn.close()
from .notifier import start_worker

@app.post("/register_pin")
def register_pin(data: PinRegisterRequest):
    conn = get_db_connection()
    cur = conn.cursor()
    hashed_pin = get_password_hash(data.pin)
    try:
        cur.execute("""
            INSERT INTO usuario_pin (usuario_id, pin_hash)
            VALUES (%s, %s)
            ON CONFLICT (usuario_id) DO UPDATE SET pin_hash = EXCLUDED.pin_hash;
        """, (data.usuario_id, hashed_pin))
        conn.commit()
        return {"status": "success", "message": "PIN asignado correctamente"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()

@app.post("/login_pin")
def login_pin(credentials: PinLoginRequest):
    conn = get_db_connection()
    cur = conn.cursor()
    # Buscamos al usuario y su PIN
    cur.execute("""
        SELECT u.id, u.nombre, u.apellido, u.rol, u.activo, p.pin_hash
        FROM usuarios u
        JOIN usuario_pin p ON u.id = p.usuario_id
        WHERE u.correo = %s
    """, (credentials.correo,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user or not verify_password(credentials.pin, user[5]):
        raise HTTPException(status_code=401, detail="PIN incorrecto")
    if not user[4]:  # activo
        raise HTTPException(status_code=403, detail="Usuario inactivo")

    token_data = {
        "sub": str(user[0]),
        "correo": credentials.correo,
        "rol": user[3],
        "role": user[3]
    }
    access_token = create_access_token(data=token_data)
    return {"access_token": access_token, "token_type": "bearer"}

@app.on_event("startup")
def _startup():
    start_worker()
