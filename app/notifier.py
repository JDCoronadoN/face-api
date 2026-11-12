import os
import time
import logging
import threading
import requests
import httpx
import psycopg2

logger = logging.getLogger("notifier")
logging.basicConfig(level=logging.INFO)

WAHA_URL = os.getenv("WAHA_URL", "http://waha:3000")
WAHA_API_KEY = os.getenv("WAHA_API_KEY", "")
WAHA_SESSION = os.getenv("WAHA_SESSION", "Uptime-kuma")
DATABASE_URL = os.getenv("DATABASE_URL")
INTERVALO = int(os.getenv("NOTIF_INTERVALO", "5"))
MAX_INTENTOS = int(os.getenv("NOTIF_MAX_INTENTOS", "5"))

def enviar_orden_arduino():
    """Función separada para el Arduino (evita bloquear el worker)"""
    try:
        respuesta = requests.get("http://192.168.0.253/abrir", timeout=5)
        logger.info(f"Arduino respondió con estado: {respuesta.status_code}")
    except Exception as e:
        logger.warning(f"Arduino falló (se ignora): {e}")

def _procesar_lote():
    conn = psycopg2.connect(DATABASE_URL)
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id, mensaje, chat_id, intentos
            FROM notificaciones_pendientes
            WHERE estado = 'pendiente' AND intentos < %s
            ORDER BY creado_en
            LIMIT 10
            FOR UPDATE SKIP LOCKED
        """, (MAX_INTENTOS,))
        filas = cur.fetchall()

        for notif_id, mensaje, chat_id, intentos in filas:
            try:
                # 🔌 1. LANZAR ARDUINO EN SEGUNDO PLANO (NO BLOQUEA)
                if "ACCESO EXITOSO" in mensaje:
                    threading.Thread(target=enviar_orden_arduino, daemon=True).start()

                # 📱 2. ENVIAR WHATSAPP (flujo normal)
                with httpx.Client(timeout=15.0) as client:
                    r = client.post(
                        f"{WAHA_URL}/api/sendText",
                        headers={"X-Api-Key": WAHA_API_KEY, "Content-Type": "application/json"},
                        json={"session": WAHA_SESSION, "chatId": chat_id, "text": mensaje},
                    )
                    r.raise_for_status()

                # ✅ 3. MARCAR COMO ENVIADO
                cur.execute("""
                    UPDATE notificaciones_pendientes
                    SET estado='enviado', enviado_en=now(), error_detalle=NULL
                    WHERE id=%s
                """, (notif_id,))
                logger.info("Notificación %s enviada", notif_id)

            except Exception as e:
                detalle = str(e)
                cur.execute("""
                    UPDATE notificaciones_pendientes
                    SET intentos = intentos + 1,
                        estado = CASE WHEN intentos + 1 >= %s THEN 'error' ELSE 'pendiente' END,
                        error_detalle = %s
                    WHERE id=%s
                """, (MAX_INTENTOS, detalle, notif_id))
                logger.error("Fallo notificación %s: %s", notif_id, detalle)
        conn.commit()
        cur.close()
    finally:
        conn.close()

def _loop():
    logger.info("Worker de notificaciones iniciado (intervalo=%ss)", INTERVALO)
    while True:
        try:
            _procesar_lote()
        except Exception as e:
            logger.exception("Error en worker: %s", e)
        time.sleep(INTERVALO)

def start_worker():
    t = threading.Thread(target=_loop, daemon=True)
    t.start()
    return t
