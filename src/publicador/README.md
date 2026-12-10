# Publicador Global

Conector de borde de solo lectura que extrae el estado de un robot **Universal Robots UR5e** (RTDE) y de un **PLC Siemens S7-1200** (Snap7), lo normaliza al esquema UNS `itesm/puebla/lab-cps/celda1/ur5e-01/…` y lo publica por MQTT, hacia Factory View (Avint), PostgreSQL y archivos CSV.

## Versiones

| Versión | Archivo | Descripción |
|---|---|---|
| V3 | `Publicador_Global_V3.py` | Primera iteración. |
| V4 | `Publicador_Global_V4.py` | Iteración intermedia. |
| **V5** | `Publicador_Global_V5.py` | Versión final, incluida en las imágenes ISO. |

## Salidas del V5

| Destino | Frecuencia | Contenido |
|---|---|---|
| Broker MQTT local (127.0.0.1:1883) | 2 Hz | Árbol UNS: estado, señales, eventos de ciclo, telemetría y datos de la celda. |
| Factory View (Avint) | cada 5 s; inmediato ante eventos; *heartbeat* cada 30 s | Mensaje JSON aplanado con telemetría y estado de la celda. |
| PostgreSQL (127.0.0.1:5432) | cada 60 s | Tabla `public.mediciones_ur5e` (39 columnas). |
| Archivos CSV | 2 Hz | `mediciones_ur5e.csv`, `eventos_mqtt.csv` y `eventos_factory_view.csv`. |
| Estado persistente | al cambiar | `estado_paros_emergencia.json` (contador acumulado de paros de emergencia). |

## Dependencias

Python 3 con las bibliotecas siguientes (versiones empleadas en las imágenes ISO):

```text
paho-mqtt==2.1.0
psycopg2-binary==2.9.10
python-snap7==2.0.2
```

El cliente RTDE de Universal Robots se instala desde su repositorio oficial:

```bash
pip install "git+https://github.com/UniversalRobots/RTDE_Python_Client_Library.git"
```

## Variables de entorno

| Variable | Uso |
|---|---|
| `FACTORY_TOKEN` | Identificador del *endpoint* de Factory View (Avint). Es obligatoria. |
| `PGPASSWORD` | Contraseña de PostgreSQL. Si no se define, el script la solicita al iniciar. |

## Ejecución

```bash
export FACTORY_TOKEN="<token>"
export PGPASSWORD="<contraseña>"
python3 Publicador_Global_V5.py
```

Opciones disponibles:

| Opción | Descripción |
|---|---|
| `--ur` | Dirección IP del controlador UR5e (por defecto `192.168.0.14`). |
| `--hz` | Frecuencia de lectura RTDE (por defecto 50 Hz). |
| `--tele-hz` | Frecuencia de la telemetría local y de los CSV (por defecto 2 Hz). |
| `--avint-sec` | Segundos entre envíos a Factory View (por defecto 5 s). |
| `--bit-ciclo` | Bit de registro que marca el ciclo (por defecto `ro:1`). |
| `--reiniciar-paros` | Reinicia a 0 el contador persistente de paros de emergencia. |

Para el despliegue completo con Mosquitto, PostgreSQL y pgAdmin se recomienda emplear las imágenes ISO de [`distribucion/v5/`](../../distribucion/v5/).
