import numpy as np
from deepface import DeepFace
import tempfile
import os

def extract_embedding(image_bytes: bytes):
    """
    Recibe una imagen en bytes, detecta el rostro y devuelve el embedding de 128 dimensiones.
    Devuelve None si no se detecta ningún rostro.
    """
    # Guardar temporalmente la imagen porque DeepFace requiere una ruta de archivo
    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
        tmp.write(image_bytes)
        tmp_path = tmp.name

    try:
        # Usamos Facenet porque produce vectores de 128 dimensiones y es eficiente en CPU
        # enforce_detection=True lanzará excepción si no encuentra rostro
        embeddings = DeepFace.represent(
            img_path=tmp_path,
            model_name="Facenet",
            enforce_detection=True,
            detector_backend="opencv"  # El detector más ligero para CPU
        )
        
        if not embeddings:
            return None
            
        # DeepFace.represent devuelve una lista de diccionarios. Tomamos el primero.
        embedding = embeddings[0]["embedding"]
        
        # Normalizamos el vector a longitud 1 para que la similitud coseno sea óptima
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = (embedding / norm).tolist()
        
        return embedding
    except Exception as e:
        print(f"Error en extracción: {e}")
        return None
    finally:
        # Limpiar el archivo temporal
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
