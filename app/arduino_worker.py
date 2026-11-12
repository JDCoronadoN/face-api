import time
import psycopg2
import requests
import os

# Configuración
DB_HOST = os.getenv("DB_HOST", "postgres_db")
DB_NAME = os.getenv("DB_NAME", "access_control_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASSWORD", "mysecretpassword")
ARDUINO_IP = "192.168.1.254" # Cambia esto por la IP real de tu Arduino

def conectar_db():
    return psycopg2.connect(
        host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS
    )

def vigilar_accesos():
    print("🔌 Worker de Arduino iniciado...")
    while True:
        try:
            conn = conectar_db()
            cur = conn.cursor()
            
            # Buscamos el último log exitoso que NO haya sido procesado aún
            # (Asumiendo que tienes una columna 'procesado_arduino' booleana en logs_acceso)
            cur.execute("""
                SELECT id FROM logs_acceso 
                WHERE exitoso = TRUE AND procesado_arduino = FALSE 
                ORDER BY id ASC LIMIT 1;
            """)
            row = cur.fetchone()
            
            if row:
                log_id = row[0]
                print(f"✅ Acceso exitoso detectado (Log ID: {log_id}). Abriendo puerta...")
                
                # Llamar al Arduino
                try:
                    response = requests.get(f"http://{ARDUINO_IP}/abrir", timeout=3)
                    if response.status_code == 200:
                        print("🚪 Arduino respondió: Puerta Abierta.")
                    else:
                        print(f"⚠️ Arduino respondió con código: {response.status_code}")
                except Exception as e:
                    print(f"❌ Error conectando al Arduino: {e}")
                
                # Marcar como procesado para no abrir la puerta en bucle
                cur.execute("UPDATE logs_acceso SET procesado_arduino = TRUE WHERE id = %s", (log_id,))
                conn.commit()
            
            cur.close()
            conn.close()
            
        except Exception as e:
            print(f"Error en base de datos: {e}")
        
        time.sleep(2) # Revisar cada 2 segundos

if __name__ == "__main__":
    vigilar_accesos()
