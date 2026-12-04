#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import csv
import json
import time
import signal
import logging
import getpass
import argparse
import threading
from pathlib import Path
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
import rtde.rtde as rtde

try:
    import psycopg2
except ImportError:
    psycopg2 = None

try:
    import snap7
    from snap7.util import get_int, get_bool
    from snap7.type import Area
except ImportError:
    snap7 = None
    get_int = None
    get_bool = None
    Area = None


# ============================================================
# 1. CONFIGURACION GLOBAL
# ============================================================

UR_IP_DEFAULT = "192.168.0.14"
UR_PORT = 30004
RTDE_HZ = 50.0
TELE_HZ = 2.0                  # Frecuencia para MQTT local y CSV (2 Hz)
AVINT_TELE_INTERVAL = 5.0      # Intervalo en segundos hacia AVINT (evita rate-limit)
BIT_CICLO_DEFAULT = "ro:1"
TIEMPO_CICLO_IDEAL_S = 240.0   # Duración cronometrada de 1 ciclo ideal (segundos)
PIEZAS_POR_CICLO = 4           # 4 cuentas de TotalParts_Counter (DB5) = 1 ciclo

# Detector de falta de movimiento del robot (para alarma)
TIEMPO_SIN_MOVIMIENTO_S = 120.0   # Segundos sin moverse para activar alarma (2 min)
UMBRAL_MOVIMIENTO_RAD = 0.005     # Cambio mínimo en q_0 (rad) para detectar movimiento

# PLC S7-1200 (lectura de DBs, entradas I0.x y salidas Q0.x)
PLC_HABILITADO = True
PLC_IP = "192.168.0.10"
PLC_RACK = 0
PLC_SLOT = 1
DB_CHASIS_NUM = 1
DB_BASE_NUM = 2
DB_TOTAL_PARTS_NUM = 5         # %DB5 "TotalParts_Counter" (CTU Int)

LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 1883
BASE_TOPIC = "itesm/puebla/lab-cps/celda1/ur5e-01"

AVINT_HOST = "mqtt.avint.kaatech.com"
AVINT_PORT = 1883

APP_VERSION = "dauju0h3upnc739fhceg-ekversion1"
ENDPOINT_TOKEN = os.getenv("FACTORY_TOKEN", "").strip()
REQUEST_ID = "1"

AVINT_TOPIC = (
    f"kp1/{APP_VERSION}/dcx/"
    f"{ENDPOINT_TOKEN}/json/{REQUEST_ID}"
)

STATUS_TOPIC = AVINT_TOPIC + "/status"
ERROR_TOPIC = AVINT_TOPIC + "/error"

DB_HOST = "127.0.0.1"
DB_PORT = 5432
DB_NAME = "postgres"
DB_USER = "postgres"

INTERVALO_DB = 60
MAX_EDAD_TELEMETRIA = 15
HEARTBEAT_INTERVAL = 30

# Ruta de almacenamiento CSV y estado persistente dentro del workspace
DIRECTORIO_CSV = (
    Path.home()
    / "Workspaces"
    / "Ciberfisicos_2026_ws"
    / "Monitoreos_Robot_Monitor"
    / "Monitoreos"
)
DIRECTORIO_CSV.mkdir(parents=True, exist_ok=True)

CSV_EVENTOS = DIRECTORIO_CSV / "eventos_mqtt.csv"
CSV_MEDICIONES = DIRECTORIO_CSV / "mediciones_ur5e.csv"
CSV_FACTORY = DIRECTORIO_CSV / "eventos_factory_view.csv"
ARCHIVO_ESTADO_PAROS = DIRECTORIO_CSV / "estado_paros_emergencia.json"

CLIENT_ID = "monitor_ur5e_global_v5"


# ============================================================
# 2. MAPAS Y RECETA RTDE (SOLO LECTURA)
# ============================================================

RUNTIME_MAP = {
    0: "STOPPING",
    1: "STOPPED",
    2: "PLAYING",
    3: "PAUSING",
    4: "PAUSED",
    5: "RESUMING"
}

ROBOT_MODE_MAP = {
    -1: "NO_CONTROLLER",
    0: "DISCONNECTED",
    1: "CONFIRM_SAFETY",
    2: "BOOTING",
    3: "POWER_OFF",
    4: "POWER_ON",
    5: "IDLE",
    6: "BACKDRIVE",
    7: "RUNNING",
    8: "UPDATING_FIRMWARE"
}

SAFETY_MAP = {
    1: "NORMAL",
    2: "REDUCED",
    3: "PROTECTIVE_STOP",
    4: "RECOVERY",
    5: "SAFEGUARD_STOP",
    6: "SYSTEM_EMERGENCY_STOP",
    7: "ROBOT_EMERGENCY_STOP",
    8: "VIOLATION",
    9: "FAULT",
    10: "VALIDATE_JOINT_ID",
    11: "UNDEFINED",
    12: "AUTOMATIC_MODE_SAFEGUARD_STOP",
    13: "SYSTEM_THREE_POSITION_ENABLING_STOP"
}

CAMPOS_RTDE = [
    ("timestamp", "DOUBLE"),
    ("runtime_state", "UINT32"),
    ("robot_mode", "INT32"),
    ("safety_mode", "INT32"),
    ("speed_scaling", "DOUBLE"),
    ("input_bit_registers0_to_31", "UINT32"),
    ("output_bit_registers0_to_31", "UINT32"),
    ("actual_digital_input_bits", "UINT64"),
    ("actual_digital_output_bits", "UINT64"),
    ("actual_q", "VECTOR6D"),
    ("actual_TCP_pose", "VECTOR6D"),
    ("joint_temperatures", "VECTOR6D"),
    ("actual_robot_voltage", "DOUBLE"),
    ("actual_robot_current", "DOUBLE"),
    ("actual_main_voltage", "DOUBLE"),
    ("actual_joint_voltage", "VECTOR6D"),
    ("actual_current", "VECTOR6D"),
    ("target_current", "VECTOR6D"),
]

REG_MAP = {
    "ri": "input_bit_registers0_to_31",
    "ro": "output_bit_registers0_to_31",
    "di": "actual_digital_input_bits",
    "do": "actual_digital_output_bits"
}


# ============================================================
# 3. LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

log = logging.getLogger("MonitorGlobalV5")


# ============================================================
# 4. CSV (CONSERVA HISTORICOS + DATOS DE CELDA PLC + PIEZAS)
# ============================================================

csv_lock = threading.Lock()


def ahora():
    return datetime.now(timezone.utc)


def iso_actual():
    return ahora().isoformat(timespec="milliseconds")


def preparar_csv(ruta, encabezados):
    if not ruta.exists() or ruta.stat().st_size == 0:
        with ruta.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(encabezados)


def guardar_fila(ruta, encabezados, fila):
    with csv_lock:
        preparar_csv(ruta, encabezados)
        with ruta.open("a", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(
                f,
                fieldnames=encabezados,
                extrasaction="ignore"
            )
            escritor.writerow(fila)


EVENTOS_HEADERS = [
    "host_utc", "iso", "fuente", "tipo", "detalle"
]

FACTORY_HEADERS = [
    "host_utc", "iso", "tipo", "detalle"
]

MEDICIONES_HEADERS = [
    "host_utc",
    "iso",
    "timestamp_controlador",
    "potencia_w",
    "speed_scaling",
    "robot_mode",
    "runtime_state",
    "chasis_cv",
    "base_cv",
    "piezas_totales",
    "total_parts_cv",
    "ciclos",
    "motor_cam",
    "motor_almacen",
    "sensor_cam",
    "sensor_alm_1",
    "sensor_alm_2",
    "sensor_alm_3",
    "paro_emergencia_plc",
    "paros_emergencia_total",
    "robot_sin_movimiento"
]

for i in range(1, 7):
    MEDICIONES_HEADERS.extend([
        f"q_j{i}",
        f"tcp_{i}",
        f"temp_j{i}"
    ])


def evento_sistema(tipo, fuente, detalle):
    try:
        guardar_fila(
            CSV_EVENTOS,
            EVENTOS_HEADERS,
            {
                "host_utc": time.time(),
                "iso": iso_actual(),
                "fuente": fuente,
                "tipo": tipo,
                "detalle": str(detalle)
            }
        )
    except Exception:
        log.exception("No se pudo escribir eventos_mqtt.csv")


def evento_factory(tipo, detalle):
    try:
        guardar_fila(
            CSV_FACTORY,
            FACTORY_HEADERS,
            {
                "host_utc": time.time(),
                "iso": iso_actual(),
                "tipo": tipo,
                "detalle": str(detalle)
            }
        )
    except Exception:
        log.exception("No se pudo escribir eventos_factory_view.csv")


def guardar_medicion_csv(payload, robot_mode, runtime_state, datos_plc, metricas_oee, robot_sin_movimiento):
    q = payload.get("q_rad") or []
    tcp = payload.get("tcp") or []
    temp = payload.get("temp_c") or []

    fila = {
        "host_utc": time.time(),
        "iso": iso_actual(),
        "timestamp_controlador": payload.get("ts_controller"),
        "potencia_w": payload.get("potencia_w"),
        "speed_scaling": payload.get("speed_scaling"),
        "robot_mode": robot_mode,
        "runtime_state": runtime_state,
        "chasis_cv": datos_plc.get("chasis_cv"),
        "base_cv": datos_plc.get("base_cv"),
        "piezas_totales": metricas_oee.get("piezas_totales"),
        "total_parts_cv": datos_plc.get("total_parts_cv"),
        "ciclos": datos_plc.get("ciclos"),
        "motor_cam": datos_plc.get("motor_cam"),
        "motor_almacen": datos_plc.get("motor_almacen"),
        "sensor_cam": datos_plc.get("sensor_cam"),
        "sensor_alm_1": datos_plc.get("sensor_alm_1"),
        "sensor_alm_2": datos_plc.get("sensor_alm_2"),
        "sensor_alm_3": datos_plc.get("sensor_alm_3"),
        "paro_emergencia_plc": datos_plc.get("paro_emergencia"),
        "paros_emergencia_total": datos_plc.get("paros_emergencia_total"),
        "robot_sin_movimiento": robot_sin_movimiento
    }

    for i in range(6):
        fila[f"q_j{i+1}"] = q[i] if len(q) > i else None
        fila[f"tcp_{i+1}"] = tcp[i] if len(tcp) > i else None
        fila[f"temp_j{i+1}"] = temp[i] if len(temp) > i else None

    try:
        guardar_fila(CSV_MEDICIONES, MEDICIONES_HEADERS, fila)
    except Exception:
        log.exception("No se pudo escribir mediciones_ur5e.csv")


preparar_csv(CSV_EVENTOS, EVENTOS_HEADERS)
preparar_csv(CSV_MEDICIONES, MEDICIONES_HEADERS)
preparar_csv(CSV_FACTORY, FACTORY_HEADERS)


# ============================================================
# 5. ESTADO COMPARTIDO Y PERSISTENCIA DE PAROS DE EMERGENCIA
# ============================================================

estado_lock = threading.Lock()
plc_lock = threading.Lock()
plc_client = None
plc_conectado = False
paro_previo_plc = None


def guardar_contador_paros(total, motivo="paro_detectado"):
    """Guarda de forma atómica el total acumulado y el historial de paros en disco."""
    try:
        historial = []
        if ARCHIVO_ESTADO_PAROS.exists() and motivo != "inicio_limpio":
            try:
                previo = json.loads(ARCHIVO_ESTADO_PAROS.read_text(encoding="utf-8"))
                historial = previo.get("historial", [])
            except Exception:
                historial = []

        if motivo != "inicio_limpio":
            historial.append({
                "numero": total,
                "fecha_utc": iso_actual(),
                "origen": motivo
            })

        contenido = {
            "paros_emergencia_total": total,
            "ultima_actualizacion_utc": iso_actual(),
            "historial": historial
        }
        tmp = ARCHIVO_ESTADO_PAROS.with_suffix(".tmp")
        tmp.write_text(json.dumps(contenido, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(ARCHIVO_ESTADO_PAROS)
    except Exception:
        log.exception("No se pudo guardar el historial de paros en %s", ARCHIVO_ESTADO_PAROS)


def cargar_contador_paros(reiniciar=False):
    """Carga el total de paros desde disco; si no existe el archivo o reiniciar=True, inicia en 0."""
    if reiniciar or not ARCHIVO_ESTADO_PAROS.exists():
        guardar_contador_paros(0, motivo="inicio_limpio")
        log.info("Contador de paros iniciado en 0 (%s).", ARCHIVO_ESTADO_PAROS.name)
        return 0
    try:
        datos = json.loads(ARCHIVO_ESTADO_PAROS.read_text(encoding="utf-8"))
        total = int(datos.get("paros_emergencia_total", 0))
        log.info("Historial de paros recuperado desde %s: %s paros acumulados.", ARCHIVO_ESTADO_PAROS.name, total)
        return total
    except Exception as err:
        log.warning("No se pudo leer %s (%s). Iniciando contador de paros en 0.", ARCHIVO_ESTADO_PAROS.name, err)
        guardar_contador_paros(0, motivo="inicio_limpio")
        return 0


paros_emergencia_contador = 0

estado = {
    "robot_mode": None,
    "runtime_state": None,
    "safety_mode": None,
    "conector_online": 0,
    "plc_online": 0,
    "robot_sin_movimiento": 0,
    "seg_sin_movimiento": 0.0,
    "telemetria": None,
    "voltaje_robot": None,
    "corriente_robot": None,
    "voltaje_principal": None,
    "voltajes_juntas": [None] * 6,
    "corrientes_juntas": [None] * 6,
    "corrientes_objetivo": [None] * 6,
    "datos_plc": {
        "chasis_cv": None,
        "base_cv": None,
        "total_parts_cv": None,
        "ciclos": 0,
        "sensor_cam": None,
        "sensor_alm_1": None,
        "sensor_alm_2": None,
        "sensor_alm_3": None,
        "paro_emergencia": 0,
        "motor_cam": None,
        "motor_almacen": None,
        "paros_emergencia_total": 0
    },
    "oee": {
        "disponibilidad": 0.0,
        "rendimiento": 0.0,
        "calidad": 100.0,
        "oee": 0.0,
        "piezas_totales": 0,
        "ciclos": 0
    },
    "telemetria_recibida_monotonic": None,
    "telemetria_numero": 0,
    "ultima_muestra_insertada": 0
}


# ============================================================
# 6. TRANSFORMACION PARA AVINT Y CALCULO DE OEE
# ============================================================

def aplanar(datos, prefijo=""):
    resultado = {}

    if isinstance(datos, dict):
        for clave, valor in datos.items():
            nombre = f"{prefijo}_{clave}" if prefijo else str(clave)
            resultado.update(aplanar(valor, nombre))

    elif isinstance(datos, list):
        for i, valor in enumerate(datos):
            resultado.update(aplanar(valor, f"{prefijo}_{i}"))

    elif isinstance(datos, (int, float, str, bool)) or datos is None:
        if prefijo:
            resultado[prefijo] = datos

    return resultado


def transformar_avint(subtopic, payload):
    prefijo = subtopic.replace("/", "_")

    if isinstance(payload, (dict, list)):
        datos = aplanar(payload, prefijo)
    else:
        datos = {prefijo: payload}

    datos["fuente"] = f"{BASE_TOPIC}/{subtopic}"
    datos["ts_gateway"] = iso_actual()
    return datos


def calcular_oee(tiempo_planificado_s, tiempo_operacion_s, datos_plc):
    # Ciclos calculados desde TotalParts_Counter (DB5): cada 4 cuentas = 1 ciclo
    total_parts = datos_plc.get("total_parts_cv") or 0
    ciclos = int(total_parts) // PIEZAS_POR_CICLO

    # 1. Disponibilidad (%)
    if tiempo_planificado_s > 0:
        disponibilidad = min(100.0, (tiempo_operacion_s / tiempo_planificado_s) * 100.0)
    else:
        disponibilidad = 0.0

    # 2. Rendimiento (%) usando ciclos de DB5 (TotalParts_Counter // 4) y ciclo ideal de 318 s
    if tiempo_operacion_s > 0:
        rendimiento = min(100.0, ((ciclos * TIEMPO_CICLO_IDEAL_S) / tiempo_operacion_s) * 100.0)
    else:
        rendimiento = 0.0

    # 3. Calidad (%) fija en 100% + contador de piezas totales (chasis + base)
    chasis = datos_plc.get("chasis_cv") or 0
    base = datos_plc.get("base_cv") or 0
    piezas_totales = int(chasis) + int(base)
    calidad = 100.0

    # 4. OEE Global (%)
    oee = (disponibilidad / 100.0) * (rendimiento / 100.0) * (calidad / 100.0) * 100.0

    return {
        "disponibilidad": round(disponibilidad, 2),
        "rendimiento": round(rendimiento, 2),
        "calidad": round(calidad, 2),
        "oee": round(oee, 2),
        "piezas_totales": piezas_totales,
        "ciclos": ciclos
    }


# ============================================================
# 7. PLC S7-1200 (CONTADORES DB1, DB2, DB5 + SENSORES + BANDAS)
# ============================================================

def leer_estado_plc():
    """Lee contadores DB1, DB2, DB5 (TotalParts_Counter), entradas I0.0..I0.4 y salidas Q0.2..Q0.3."""
    global plc_client, plc_conectado, paro_previo_plc, paros_emergencia_contador

    with estado_lock:
        actual = dict(estado["datos_plc"])

    if not PLC_HABILITADO or snap7 is None:
        return actual, False

    with plc_lock:
        try:
            if plc_client is None:
                plc_client = snap7.client.Client()

            if not plc_conectado:
                plc_client.connect(PLC_IP, PLC_RACK, PLC_SLOT)
                plc_conectado = True
                log.info("PLC S7-1200 conectado (%s).", PLC_IP)

            # 1. Contadores DB1 (chasis), DB2 (base) y DB5 (TotalParts_Counter)
            chasis_cv = get_int(plc_client.db_read(DB_CHASIS_NUM, 0, 6), 4)
            base_cv = get_int(plc_client.db_read(DB_BASE_NUM, 0, 6), 4)
            total_parts_cv = get_int(plc_client.db_read(DB_TOTAL_PARTS_NUM, 0, 6), 4)
            ciclos = int(total_parts_cv) // PIEZAS_POR_CICLO

            # 2. Entradas físicas (I0.0 .. I0.4)
            # I0.4 es contacto NC (1 = Normal, 0 = Paro de emergencia presionado)
            data_inputs = plc_client.read_area(Area.PE, 0, 0, 1)
            sensor_cam = int(get_bool(data_inputs, 0, 0))           # %I0.0
            sensor_alm_1 = int(get_bool(data_inputs, 0, 1))         # %I0.1
            sensor_alm_2 = int(get_bool(data_inputs, 0, 2))         # %I0.2
            sensor_alm_3 = int(get_bool(data_inputs, 0, 3))         # %I0.3
            paro_emergencia = int(not get_bool(data_inputs, 0, 4))  # %I0.4 invertido (1 = Presionado)

            # 3. Salidas físicas de bandas (Q0.2, Q0.3)
            data_outputs = plc_client.read_area(Area.PA, 0, 0, 1)
            motor_cam = int(get_bool(data_outputs, 0, 2))           # %Q0.2
            motor_almacen = int(get_bool(data_outputs, 0, 3))       # %Q0.3

            # Contar cada vez que se presiona el botón de paro de emergencia (flanco 0 -> 1 en lógica invertida)
            nuevo_paro = False
            if paro_previo_plc is not None and paro_emergencia == 1 and paro_previo_plc == 0:
                paros_emergencia_contador += 1
                nuevo_paro = True
                guardar_contador_paros(paros_emergencia_contador, motivo="PLC_I0.4")
                log.warning("¡PARO DE EMERGENCIA DETECTADO EN PLC (I0.4=0)! Total acumulado: %s", paros_emergencia_contador)
            paro_previo_plc = paro_emergencia

            datos_nuevos = {
                "chasis_cv": chasis_cv,
                "base_cv": base_cv,
                "total_parts_cv": total_parts_cv,
                "ciclos": ciclos,
                "sensor_cam": sensor_cam,
                "sensor_alm_1": sensor_alm_1,
                "sensor_alm_2": sensor_alm_2,
                "sensor_alm_3": sensor_alm_3,
                "paro_emergencia": paro_emergencia,
                "motor_cam": motor_cam,
                "motor_almacen": motor_almacen,
                "paros_emergencia_total": paros_emergencia_contador
            }

            with estado_lock:
                estado["plc_online"] = 1
                estado["datos_plc"] = datos_nuevos

            return datos_nuevos, nuevo_paro

        except Exception as err:
            if plc_conectado:
                log.warning("PLC desconectado/error (%s).", err)
            try:
                if plc_client is not None:
                    plc_client.disconnect()
            except Exception:
                pass
            plc_conectado = False
            with estado_lock:
                estado["plc_online"] = 0
            return actual, False


# ============================================================
# 8. POSTGRESQL
# ============================================================

conexion_db = None
password_db = os.getenv("PGPASSWORD")

SQL_INSERT = """
INSERT INTO public.mediciones_ur5e (
    fecha_hora,
    timestamp_controlador,
    voltaje_robot,
    corriente_robot,
    voltaje_principal,
    voltaje_j1, voltaje_j2, voltaje_j3,
    voltaje_j4, voltaje_j5, voltaje_j6,
    corriente_j1, corriente_j2, corriente_j3,
    corriente_j4, corriente_j5, corriente_j6,
    corriente_objetivo_j1, corriente_objetivo_j2,
    corriente_objetivo_j3, corriente_objetivo_j4,
    corriente_objetivo_j5, corriente_objetivo_j6,
    robot_mode,
    runtime_state,
    chasis_cv,
    base_cv,
    cycle_cv,
    total_parts_cv,
    piezas_totales,
    motor_cam,
    motor_almacen,
    sensor_cam,
    sensor_alm_1,
    sensor_alm_2,
    sensor_alm_3,
    paro_emergencia_plc,
    paros_emergencia_total,
    robot_sin_movimiento
)
VALUES (
    %s, %s,
    %s, %s, %s,
    %s, %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s, %s,
    %s, %s,
    %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s, %s, %s, %s, %s
)
"""


def cerrar_db():
    global conexion_db
    if conexion_db is not None:
        try:
            conexion_db.close()
        except Exception:
            pass
        conexion_db = None


def conectar_db():
    global conexion_db, password_db

    if psycopg2 is None:
        log.error("Falta psycopg2. Instálalo en el entorno de Python.")
        return False

    if conexion_db is not None:
        try:
            if conexion_db.closed == 0:
                with conexion_db.cursor() as cursor:
                    cursor.execute("SELECT 1")
                return True
        except Exception:
            log.warning("Conexión PostgreSQL perdida; intentando reconectar...")
        cerrar_db()

    try:
        if not password_db:
            if not os.isatty(0):
                log.error("No se definió PGPASSWORD.")
                return False
            password_db = getpass.getpass("Contraseña PostgreSQL: ")

        conexion_db = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=password_db,
            connect_timeout=5
        )

        conexion_db.autocommit = False

        with conexion_db.cursor() as cursor:
            cursor.execute("SELECT current_database(), current_user")
            db, usuario = cursor.fetchone()

        log.info("PostgreSQL conectado: base=%s usuario=%s", db, usuario)
        evento_sistema("conectado", "postgresql", f"{db} / {usuario}")
        return True

    except Exception as error:
        log.error("No se pudo conectar a PostgreSQL: %s", error)
        evento_sistema("error", "postgresql_conexion", error)
        cerrar_db()
        return False


def guardar_postgres():
    with estado_lock:
        datos = dict(estado["telemetria"]) if estado["telemetria"] else None
        recibido = estado["telemetria_recibida_monotonic"]
        numero_muestra = estado["telemetria_numero"]
        ultima_insertada = estado["ultima_muestra_insertada"]

        voltaje_robot = estado["voltaje_robot"]
        corriente_robot = estado["corriente_robot"]
        voltaje_principal = estado["voltaje_principal"]
        voltajes_juntas = list(estado["voltajes_juntas"])
        corrientes_juntas = list(estado["corrientes_juntas"])
        corrientes_objetivo = list(estado["corrientes_objetivo"])

        robot_mode = estado["robot_mode"]
        runtime_state = estado["runtime_state"]
        sin_mov = estado["robot_sin_movimiento"]

    if datos is None or recibido is None or numero_muestra == 0:
        log.warning("PostgreSQL: todavía no se ha recibido telemetría del UR5e.")
        return

    if numero_muestra == ultima_insertada:
        log.info(
            "PostgreSQL: sin muestras nuevas desde el último registro (muestra #%s). Omitido.",
            numero_muestra
        )
        return

    edad = time.monotonic() - recibido

    if edad > MAX_EDAD_TELEMETRIA:
        log.warning(
            "PostgreSQL: telemetría desactualizada (%.1f s > %s s). No se insertó.",
            edad,
            MAX_EDAD_TELEMETRIA
        )
        return

    if not conectar_db():
        return

    datos_plc, _ = leer_estado_plc()
    chasis_cv = datos_plc.get("chasis_cv")
    base_cv = datos_plc.get("base_cv")
    ciclos_calc = datos_plc.get("ciclos")
    total_parts_cv = datos_plc.get("total_parts_cv")
    piezas_totales = (
        int(chasis_cv) + int(base_cv)
        if chasis_cv is not None and base_cv is not None
        else None
    )

    valores = [
        ahora(),
        datos.get("ts_controller"),

        voltaje_robot,
        corriente_robot,
        voltaje_principal,

        *voltajes_juntas,
        *corrientes_juntas,
        *corrientes_objetivo,

        robot_mode,
        runtime_state,

        chasis_cv,
        base_cv,
        ciclos_calc,
        total_parts_cv,
        piezas_totales,

        datos_plc.get("motor_cam"),
        datos_plc.get("motor_almacen"),
        datos_plc.get("sensor_cam"),
        datos_plc.get("sensor_alm_1"),
        datos_plc.get("sensor_alm_2"),
        datos_plc.get("sensor_alm_3"),
        datos_plc.get("paro_emergencia"),
        datos_plc.get("paros_emergencia_total"),
        sin_mov
    ]

    try:
        with conexion_db.cursor() as cursor:
            cursor.execute(SQL_INSERT, valores)

        conexion_db.commit()

        with estado_lock:
            estado["ultima_muestra_insertada"] = numero_muestra

        log.info(
            "INSERT PostgreSQL correcto | muestra=#%s | ts=%.3f | V_rob=%.2f V | I_rob=%.3f A | Chasis=%s Base=%s PiezasTot=%s TotalDB5=%s Ciclos=%s | Paros=%s",
            numero_muestra,
            datos.get("ts_controller") or 0.0,
            voltaje_robot or 0.0,
            corriente_robot or 0.0,
            chasis_cv,
            base_cv,
            piezas_totales,
            total_parts_cv,
            ciclos_calc,
            datos_plc.get("paros_emergencia_total")
        )

        evento_sistema(
            "registro",
            "postgresql",
            f"Insert correcto; muestra={numero_muestra}; ts_controller={datos.get('ts_controller')}"
        )

    except Exception as error:
        try:
            if conexion_db is not None:
                conexion_db.rollback()
        except Exception:
            pass

        log.exception("Falló INSERT en PostgreSQL: %s", error)
        evento_sistema("error", "postgresql_insert", error)
        cerrar_db()


# ============================================================
# 9. CLIENTES MQTT (LOCAL + FACTORY VIEW / AVINT)
# ============================================================

avint = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id=CLIENT_ID + "_avint",
    protocol=mqtt.MQTTv311
)
avint.reconnect_delay_set(min_delay=2, max_delay=30)


def publicar_avint(datos, descripcion):
    if not avint.is_connected():
        log.warning("AVINT desconectado; no se publicó %s", descripcion)
        evento_factory("sin_conexion", descripcion)
        return

    try:
        contenido = json.dumps(
            datos,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":")
        )

        resultado = avint.publish(
            AVINT_TOPIC,
            payload=contenido,
            qos=1,
            retain=False
        )

        if resultado.rc != mqtt.MQTT_ERR_SUCCESS:
            log.error("Error al encolar publicación AVINT: %s", resultado.rc)
            evento_factory("error_publicacion", resultado.rc)

    except Exception as error:
        log.exception("Error publicando a AVINT")
        evento_factory("error_publicacion", error)


def avint_conectado(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        log.info("Conectado a Factory View (AVINT).")
        evento_factory("conectado", "Conexión AVINT establecida")
        client.subscribe(STATUS_TOPIC, qos=1)
        client.subscribe(ERROR_TOPIC, qos=1)

        with estado_lock:
            online_val = estado["conector_online"]
            plc_val = estado["plc_online"]
            rmode = estado["robot_mode"]
            rstate = estado["runtime_state"]
            smode = estado["safety_mode"]
            sin_mov = estado["robot_sin_movimiento"]
            seg_sin_mov = estado["seg_sin_movimiento"]
            dplc = dict(estado["datos_plc"])
            doee = dict(estado["oee"])

        snapshot = {
            "bridge_online": 1,
            "conector_online": online_val,
            "plc_online": plc_val,
            "celda_paros_emergencia_total": dplc.get("paros_emergencia_total", 0),
            "celda_paro_emergencia": dplc.get("paro_emergencia", 0),
            "celda_total_parts_cv": dplc.get("total_parts_cv", 0) or 0,
            "celda_ciclos": doee.get("ciclos", 0),
            "celda_disponibilidad": doee.get("disponibilidad", 0.0),
            "celda_rendimiento": doee.get("rendimiento", 0.0),
            "celda_calidad": doee.get("calidad", 100.0),
            "celda_oee": doee.get("oee", 0.0),
            "celda_piezas_totales": doee.get("piezas_totales", 0),
            "celda_robot_sin_movimiento": sin_mov,
            "celda_seg_sin_movimiento": seg_sin_mov,
            "bridge_timestamp": iso_actual()
        }
        if rmode is not None:
            snapshot["estado_robot_mode_valor"] = rmode
        if rstate is not None:
            snapshot["estado_runtime_state_valor"] = rstate
        if smode is not None:
            snapshot["estado_safety_mode_valor"] = smode

        publicar_avint(snapshot, "ESTADO_INICIAL")
    else:
        log.error("Error de conexión AVINT: %s", reason_code)
        evento_factory("error_conexion", reason_code)


def avint_desconectado(client, userdata, disconnect_flags, reason_code, properties):
    log.warning("Desconectado de AVINT: %s", reason_code)
    evento_factory("desconectado", reason_code)


def recibir_respuesta_avint(client, userdata, msg):
    contenido = msg.payload.decode("utf-8", errors="replace")
    if msg.topic == ERROR_TOPIC:
        log.error("ERROR DEVUELTO POR AVINT: %s", contenido)
        evento_factory("error_avint", contenido)
    elif contenido.strip():
        log.info("RESPUESTA STATUS AVINT: %s", contenido)
        evento_factory("status_avint", contenido)


avint.on_connect = avint_conectado
avint.on_disconnect = avint_desconectado
avint.on_message = recibir_respuesta_avint


local = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id=CLIENT_ID + "_local",
    protocol=mqtt.MQTTv311
)
local.reconnect_delay_set(min_delay=2, max_delay=30)
local.will_set(f"{BASE_TOPIC}/conector/online", "0", qos=1, retain=True)


def local_conectado(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        log.info("Conectado al broker MQTT local (%s:%s).", LOCAL_HOST, LOCAL_PORT)
        evento_sistema("conectado", "mqtt_local", "Broker local conectado")
        with estado_lock:
            online_actual = str(estado["conector_online"])
        client.publish(f"{BASE_TOPIC}/conector/online", online_actual, qos=1, retain=True)
    else:
        log.error("Error MQTT local: %s", reason_code)
        evento_sistema("error", "mqtt_local", reason_code)


local.on_connect = local_conectado


def emitir_evento_y_telemetria(subtopic, payload, retain=False, qos=0, enviar_avint=True):
    """Publica en el broker local (siempre) y en AVINT (controlado por tasa)."""
    topic_completo = f"{BASE_TOPIC}/{subtopic}"

    if isinstance(payload, (dict, list)):
        carga_str = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    else:
        carga_str = str(payload)

    if local.is_connected():
        local.publish(topic_completo, carga_str, qos=qos, retain=retain)

    evento_sistema("mensaje", topic_completo, carga_str)

    if enviar_avint:
        datos_avint = transformar_avint(subtopic, payload)
        publicar_avint(datos_avint, subtopic)


# ============================================================
# 10. HILO LECTOR RTDE DEL UR5e + PLC S7-1200
# ============================================================

def conectar_rtde(host, hz):
    con = rtde.RTDE(host, UR_PORT)
    con.connect()
    con.get_controller_version()
    nombres = [n for n, _ in CAMPOS_RTDE]
    tipos = [t for _, t in CAMPOS_RTDE]
    if not con.send_output_setup(nombres, tipos, frequency=hz):
        raise RuntimeError("Receta RTDE rechazada por el controlador UR5e")
    if not con.send_start():
        raise RuntimeError("send_start() RTDE falló")
    return con


def bucle_rtde(ur_ip, hz, tele_hz, avint_interval, bit_ciclo, stop_event):
    global paros_emergencia_contador
    prev = {}
    ciclos_ro1 = 0
    t_ciclo = None
    t_tele = 0.0
    t_avint_tele = 0.0
    t_inicio_turno = time.monotonic()
    t_ultimo_tick = t_inicio_turno
    tiempo_operacion_s = 0.0

    # Variables para detección de falta de movimiento del robot
    q0_previo = None
    t_ultimo_movimiento = time.monotonic()
    alerta_sin_mov_previa = 0

    espera = 1.0
    intervalo_tele = 1.0 / tele_hz

    while not stop_event.is_set():
        con = None
        try:
            log.info("Conectando por RTDE a UR5e (%s:%s)...", ur_ip, UR_PORT)
            con = conectar_rtde(ur_ip, hz)
            log.info("RTDE conectado correctamente al UR5e.")
            espera = 1.0
            prev.clear()
            t_ultimo_tick = time.monotonic()
            q0_previo = None
            t_ultimo_movimiento = time.monotonic()

            with estado_lock:
                estado["conector_online"] = 1
            emitir_evento_y_telemetria("conector/online", 1, retain=True, qos=1, enviar_avint=True)

            while not stop_event.is_set():
                d = con.receive()
                if d is None:
                    raise ConnectionError("RTDE receive() devolvió None")

                ts = {
                    "ts_edge": iso_actual(),
                    "ts_controller": round(d.timestamp, 3)
                }

                # 1. Estados principales por excepción (siempre van a AVINT al instante)
                for clave, valor, mapa in (
                    ("runtime_state", int(d.runtime_state), RUNTIME_MAP),
                    ("robot_mode", int(d.robot_mode), ROBOT_MODE_MAP),
                    ("safety_mode", int(d.safety_mode), SAFETY_MAP),
                ):
                    if prev.get(clave) != valor:
                        with estado_lock:
                            estado[clave] = valor
                        etiqueta = mapa.get(valor, "?")
                        log.info("Cambio %s -> %s (%s)", clave, valor, etiqueta)

                        # Si el robot entra en paro de emergencia por safety_mode y el PLC no lo contó aún
                        if clave == "safety_mode" and valor in (6, 7) and not plc_conectado:
                            with plc_lock:
                                paros_emergencia_contador += 1
                                guardar_contador_paros(paros_emergencia_contador, motivo=f"UR5e_{etiqueta}")
                                with estado_lock:
                                    estado["datos_plc"]["paros_emergencia_total"] = paros_emergencia_contador

                        emitir_evento_y_telemetria(
                            f"estado/{clave}",
                            {"valor": valor, "etiqueta": etiqueta, **ts},
                            retain=True,
                            qos=1,
                            enviar_avint=True
                        )
                        prev[clave] = valor

                # 2. Señales digitales de intercambio (ri0..7, ro0..7) -> solo local
                for pref in ("ri", "ro"):
                    v = getattr(d, REG_MAP[pref]) & 0xFF
                    for i in range(8):
                        b = (v >> i) & 1
                        k = f"{pref}{i}"
                        if prev.get(k) != b:
                            emitir_evento_y_telemetria(
                                f"senales/{k}",
                                {"valor": b, **ts},
                                retain=True,
                                qos=1,
                                enviar_avint=False
                            )
                            prev[k] = b

                # 3. Evento de ciclo en flanco de subida (ro:1) -> solo registro de evento
                if bit_ciclo:
                    pref, idx = bit_ciclo.split(":")
                    b = (getattr(d, REG_MAP[pref]) >> int(idx)) & 1
                    if b and prev.get("_ciclo") == 0:
                        ciclos_ro1 += 1
                        dur = None if t_ciclo is None else round(d.timestamp - t_ciclo, 3)
                        t_ciclo = d.timestamp
                        log.info("Flanco ro:1 #%s detectado | duración=%s s", ciclos_ro1, dur)
                        emitir_evento_y_telemetria(
                            "eventos/ciclo",
                            {"n": ciclos_ro1, "duracion_s": dur, **ts},
                            qos=1,
                            enviar_avint=True
                        )
                    prev["_ciclo"] = b

                # 4. Telemetría decimada a 2 Hz: Robot + PLC (DB5) + OEE + Falta de movimiento
                ahora_mono = time.monotonic()
                if ahora_mono - t_tele >= intervalo_tele:
                    t_tele = ahora_mono
                    datos_plc, nuevo_paro_plc = leer_estado_plc()

                    dt = ahora_mono - t_ultimo_tick
                    t_ultimo_tick = ahora_mono

                    # Detectar falta de movimiento en la articulación base (q_0)
                    q0_actual = d.actual_q[0]
                    if q0_previo is None or abs(q0_actual - q0_previo) >= UMBRAL_MOVIMIENTO_RAD:
                        q0_previo = q0_actual
                        t_ultimo_movimiento = ahora_mono

                    seg_sin_movimiento = round(ahora_mono - t_ultimo_movimiento, 1)
                    robot_sin_movimiento = 1 if seg_sin_movimiento >= TIEMPO_SIN_MOVIMIENTO_S else 0
                    nueva_alerta_sin_mov = (robot_sin_movimiento == 1 and alerta_sin_mov_previa == 0)
                    if nueva_alerta_sin_mov:
                        log.warning("¡ALERTA: Robot sin movimiento por %.1f s!", seg_sin_movimiento)
                    alerta_sin_mov_previa = robot_sin_movimiento

                    # Acumular tiempo de operación solo si el robot está ejecutando y sin paro de emergencia
                    en_operacion = (
                        int(d.runtime_state) == 2      # PLAYING
                        and int(d.robot_mode) == 7     # RUNNING
                        and (datos_plc.get("paro_emergencia") == 0)
                    )
                    if en_operacion:
                        tiempo_operacion_s += dt

                    tiempo_planificado_s = ahora_mono - t_inicio_turno
                    metricas_oee = calcular_oee(
                        tiempo_planificado_s,
                        tiempo_operacion_s,
                        datos_plc
                    )

                    voltaje_rob = round(d.actual_robot_voltage, 2)
                    corriente_rob = round(d.actual_robot_current, 3)
                    voltaje_main = round(d.actual_main_voltage, 2)
                    potencia = round(d.actual_robot_voltage * d.actual_robot_current, 1)
                    temps = [round(x, 1) for x in d.joint_temperatures]

                    v_juntas = [round(x, 3) for x in d.actual_joint_voltage]
                    i_juntas = [round(x, 4) for x in d.actual_current]
                    i_obj = [round(x, 4) for x in d.target_current]

                    payload_tele = {
                        "q_rad": [round(x, 4) for x in d.actual_q],
                        "tcp": [round(x, 4) for x in d.actual_TCP_pose],
                        "temp_c": temps,
                        "temp_max_c": max(temps) if temps else 0.0,
                        "voltaje_v": voltaje_rob,
                        "corriente_a": corriente_rob,
                        "potencia_w": potencia,
                        "speed_scaling": round(d.speed_scaling, 3),
                        **ts
                    }

                    with estado_lock:
                        estado["telemetria"] = payload_tele
                        estado["voltaje_robot"] = voltaje_rob
                        estado["corriente_robot"] = corriente_rob
                        estado["voltaje_principal"] = voltaje_main
                        estado["voltajes_juntas"] = v_juntas
                        estado["corrientes_juntas"] = i_juntas
                        estado["corrientes_objetivo"] = i_obj
                        estado["oee"] = metricas_oee
                        estado["robot_sin_movimiento"] = robot_sin_movimiento
                        estado["seg_sin_movimiento"] = seg_sin_movimiento
                        estado["telemetria_recibida_monotonic"] = ahora_mono
                        estado["telemetria_numero"] += 1
                        num_muestra = estado["telemetria_numero"]
                        rm = estado["robot_mode"]
                        rs = estado["runtime_state"]

                    # Publicar si toca el intervalo de 5s O al instante si hay paro / alerta sin movimiento
                    toca_avint = (
                        ((ahora_mono - t_avint_tele) >= avint_interval)
                        or nuevo_paro_plc
                        or nueva_alerta_sin_mov
                    )
                    if toca_avint:
                        t_avint_tele = ahora_mono
                        log.info(
                            "Enviando a AVINT | #%s | P=%.1fW | PiezasTot=%s | TotalDB5=%s | Ciclos=%s | OEE=%.2f%% (D=%.2f%% R=%.2f%% C=%.2f%%) | SinMov=%s (%.1fs) | Paro=%s (Total=%s)",
                            num_muestra,
                            potencia,
                            metricas_oee["piezas_totales"],
                            datos_plc.get("total_parts_cv"),
                            metricas_oee["ciclos"],
                            metricas_oee["oee"],
                            metricas_oee["disponibilidad"],
                            metricas_oee["rendimiento"],
                            metricas_oee["calidad"],
                            robot_sin_movimiento,
                            seg_sin_movimiento,
                            datos_plc.get("paro_emergencia"),
                            datos_plc.get("paros_emergencia_total")
                        )

                    guardar_medicion_csv(payload_tele, rm, rs, datos_plc, metricas_oee, robot_sin_movimiento)

                    emitir_evento_y_telemetria(
                        "telemetria",
                        payload_tele,
                        qos=0,
                        enviar_avint=toca_avint
                    )

                    # Publicar estado completo de la celda + métricas OEE + detector de movimiento
                    payload_celda = {
                        **datos_plc,
                        **metricas_oee,
                        "robot_sin_movimiento": robot_sin_movimiento,
                        "seg_sin_movimiento": seg_sin_movimiento,
                        "ts_edge": ts["ts_edge"]
                    }
                    emitir_evento_y_telemetria(
                        "celda",
                        payload_celda,
                        qos=1 if (nuevo_paro_plc or nueva_alerta_sin_mov) else 0,
                        enviar_avint=toca_avint
                    )

        except Exception as err:
            if not stop_event.is_set():
                log.error("RTDE desconectado/error (%s). Reintentando en %.1f s...", err, espera)
                with estado_lock:
                    estado["conector_online"] = 0
                emitir_evento_y_telemetria("conector/online", 0, retain=True, qos=1, enviar_avint=True)
                emitir_evento_y_telemetria(
                    "conector/error",
                    {"error": repr(err), "ts_edge": iso_actual()},
                    qos=1,
                    enviar_avint=True
                )
                stop_event.wait(espera)
                espera = min(espera * 2, 30.0)
        finally:
            if con is not None:
                try:
                    con.disconnect()
                except Exception:
                    pass


# ============================================================
# 11. PROGRAMA PRINCIPAL
# ============================================================

def main():
    global paros_emergencia_contador

    parser = argparse.ArgumentParser(description="Monitor Global Celda UR5e + PLC V5")
    parser.add_argument("--ur", default=UR_IP_DEFAULT, help=f"IP del controlador UR5e (default: {UR_IP_DEFAULT})")
    parser.add_argument("--hz", type=float, default=RTDE_HZ, help=f"Frecuencia lectura RTDE (default: {RTDE_HZ})")
    parser.add_argument("--tele-hz", type=float, default=TELE_HZ, help=f"Frecuencia telemetría local/CSV (default: {TELE_HZ})")
    parser.add_argument("--avint-sec", type=float, default=AVINT_TELE_INTERVAL, help=f"Segundos entre envíos a AVINT (default: {AVINT_TELE_INTERVAL})")
    parser.add_argument("--bit-ciclo", default=BIT_CICLO_DEFAULT, help=f"Bit de ciclo p.ej. ro:1 (default: {BIT_CICLO_DEFAULT})")
    parser.add_argument("--reiniciar-paros", action="store_true", help="Reinicia a 0 el contador persistente de paros de emergencia")
    args = parser.parse_args()

    if not ENDPOINT_TOKEN:
        raise RuntimeError(
            "FACTORY_TOKEN está vacío. Ejecuta: export FACTORY_TOKEN=\"Dev_1\""
        )

    paros_emergencia_contador = cargar_contador_paros(reiniciar=args.reiniciar_paros)
    with estado_lock:
        estado["datos_plc"]["paros_emergencia_total"] = paros_emergencia_contador

    stop_event = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop_event.set())
    signal.signal(signal.SIGTERM, lambda *_: stop_event.set())

    log.info("=" * 68)
    log.info("MONITOR GLOBAL CELDA UR5e + PLC S7-1200 (V5 + OEE DB5) -> AVINT + CSV + POSTGRES")
    log.info("=" * 68)
    log.info("UR5e: %s:%s | PLC: %s | Local=%.1f Hz | AVINT=cada %.1f s | Ciclo ideal=%.1f s",
             args.ur, UR_PORT, PLC_IP, args.tele_hz, args.avint_sec, TIEMPO_CICLO_IDEAL_S)
    log.info("Directorio CSV: %s | Paros acumulados: %s", DIRECTORIO_CSV, paros_emergencia_contador)

    evento_sistema("inicio", "monitor_global_v5", f"Monitor Global V5 iniciado (paros={paros_emergencia_contador})")

    if conectar_db():
        log.info("Prueba inicial de PostgreSQL: correcta.")
    else:
        log.warning("PostgreSQL no disponible al inicio; se reintentará automáticamente.")

    avint.connect_async(AVINT_HOST, AVINT_PORT, keepalive=60)
    avint.loop_start()

    local.connect_async(LOCAL_HOST, LOCAL_PORT, keepalive=60)
    local.loop_start()

    hilo_rtde = threading.Thread(
        target=bucle_rtde,
        args=(args.ur, args.hz, args.tele_hz, args.avint_sec, args.bit_ciclo, stop_event),
        name="HiloRTDE",
        daemon=True
    )
    hilo_rtde.start()

    ultimo_heartbeat = 0.0
    ultimo_registro_db = time.monotonic()

    try:
        while not stop_event.is_set():
            t = time.monotonic()

            if avint.is_connected() and (t - ultimo_heartbeat >= HEARTBEAT_INTERVAL):
                with estado_lock:
                    online_val = estado["conector_online"]
                    plc_val = estado["plc_online"]
                publicar_avint(
                    {
                        "bridge_online": 1,
                        "conector_online": online_val,
                        "plc_online": plc_val,
                        "bridge_timestamp": iso_actual()
                    },
                    "HEARTBEAT"
                )
                ultimo_heartbeat = t

            if t - ultimo_registro_db >= INTERVALO_DB:
                guardar_postgres()
                ultimo_registro_db = t

            stop_event.wait(0.5)

    finally:
        log.info("Deteniendo Monitor Global V5...")
        stop_event.set()
        hilo_rtde.join(timeout=3.0)

        if local.is_connected():
            local.publish(f"{BASE_TOPIC}/conector/online", "0", qos=1, retain=True).wait_for_publish(2)

        if plc_client is not None:
            try:
                plc_client.disconnect()
            except Exception:
                pass

        evento_sistema("detenido", "monitor_global_v5", "Monitor Global V5 detenido")

        local.disconnect()
        avint.disconnect()
        local.loop_stop()
        avint.loop_stop()
        cerrar_db()

        log.info("Monitor Global V5 finalizado correctamente.")


if __name__ == "__main__":
    main()