<div align="center">

  <img src="assets/galeria/Collage_Celda_1920x1080.png" alt="Celda de manufactura: vista general, celda con cámara Cognex, monitoreo con cámaras, tablero del PLC y dashboard" width="100%">

  <h1>Celda de Manufactura · Sistema de Monitoreo Ciberfísico</h1>

  <p><strong>Integración de un robot colaborativo UR5e y un PLC Siemens S7-1200 para la supervisión, la trazabilidad y el análisis de la operación de una celda de manufactura.</strong></p>

  <p>
    <img src="https://img.shields.io/badge/Automatizaci%C3%B3n-Industrial-176B87?style=for-the-badge" alt="Automatización industrial">
    <img src="https://img.shields.io/badge/Robot-UR5e-20232A?style=for-the-badge" alt="Universal Robots UR5e">
    <img src="https://img.shields.io/badge/PLC-Siemens%20S7--1200-009999?style=for-the-badge" alt="Siemens S7-1200">
    <img src="https://img.shields.io/badge/Backend-Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/Mensajer%C3%ADa-MQTT-660066?style=for-the-badge" alt="MQTT">
    <img src="https://img.shields.io/badge/Base%20de%20datos-PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL">
    <img src="https://img.shields.io/badge/Despliegue-Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
  </p>

  <img src="assets/galeria/Dashboard.png" alt="Dashboard Monitoreo de Celda en Factory View (Avint)" width="640">

  <p><sub>Dashboard de monitoreo de la celda en Factory View (Avint): variables del UR5e, estado de la celda, producción, OEE y posiciones articulares.</sub></p>

</div>

---

## Contenido

- [Resumen](#resumen)
- [Arquitectura](#arquitectura)
- [Componentes de la celda](#componentes-de-la-celda)
- [Resultados](#resultados)
- [Publicador Global V5](#publicador-global-v5)
- [Entregables y distribución](#entregables-y-distribución)
- [Documentación](#documentación)
- [Presentación en el evento define X](#presentación-en-el-evento-define-x)
- [Galería](#galería)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Alcance y trabajo futuro](#alcance-y-trabajo-futuro)
- [Créditos](#créditos)

## Resumen

Este repositorio reúne el sistema de monitoreo ciberfísico desarrollado para una celda de manufactura con inspección en línea, compuesta por un robot colaborativo **Universal Robots UR5e**, un PLC **Siemens S7-1200** (CPU 1214C), una cámara **Cognex In-Sight 2801** y dos bandas transportadoras.

Sobre la celda opera un servicio de borde (*Edge*) de **solo lectura** que extrae el estado del robot mediante **RTDE** y el del proceso mediante **Snap7**, normaliza ambas fuentes al esquema de *Unified Namespace* (UNS) `itesm/puebla/lab-cps/celda1/ur5e-01/…` y lo publica por **MQTT** hacia un broker local y hacia **Factory View (Avint)**, además de registrarlo en **PostgreSQL** y en archivos **CSV**. El servicio calcula en el borde la disponibilidad, el rendimiento, la calidad y el OEE, un contador de paros de emergencia y una alerta de robot sin movimiento. No se instaló ningún URCap ni se modificó el programa del robot.

El trabajo se desarrolló en la Concentración de Sistemas Ciberfísicos del Tecnológico de Monterrey, Campus Puebla, con **Universal Robots** y **Avint IIoT** como socios formadores. Los entregables del proyecto son el dashboard de monitoreo y las imágenes ISO que permiten reproducir el sistema en distintos equipos (véase [Entregables y distribución](#entregables-y-distribución)).

## Arquitectura

<p align="center">
  <img src="assets/arquitectura/Arquitectura%20de%20manufactura.jpg" alt="Arquitectura del sistema de monitoreo" width="94%">
</p>

### Ruta del dato

| Etapa | Componente | Función |
|---|---|---|
| 1. Adquisición del robot | UR5e · RTDE (puerto 30004) | Estado, modo, seguridad, posición articular, pose del TCP, temperaturas, tensiones y corrientes, a 50 Hz. |
| 2. Adquisición del proceso | S7-1200 · Snap7 (S7comm) | Contadores, sensores, motores de banda y paro de emergencia, a 2 Hz. |
| 3. Normalización | Conector Python | Telemetría a 2 Hz con dos relojes (host y controlador), OEE, paros de emergencia y robot sin movimiento. |
| 4. Distribución local | Mosquitto (puerto 1883) | Publicación al árbol UNS del broker local. |
| 5. Supervisión | Factory View (Avint) | Telemetría cada 5 s, envío inmediato ante eventos y *heartbeat* cada 30 s. |
| 6. Persistencia relacional | PostgreSQL (puerto 5432) | Inserción cada 60 s en `public.mediciones_ur5e`. |
| 7. Historial | Archivos CSV | Telemetría, eventos MQTT y eventos de Factory View. |

El conector no escribe en el UR5e ni en el PLC: el flujo de datos hacia el servidor de operaciones es unidireccional.

### Diagrama funcional de la celda

<p align="center">
  <img src="assets/arquitectura/Arquitectura%20propuesta%20inicialmente%20de%20la%20celda.jpeg" alt="Diagrama funcional de la celda: fuentes de datos, hardware de comunicación y plataforma de servicios" width="72%">
</p>

## Componentes de la celda

| Equipo | Detalle | Función |
|---|---|---|
| Universal Robots UR5e con pinza Robotiq | 192.168.0.14 · PolyScope 5.14.3 | Manipulador central; fuente del estado del robot (RTDE). |
| Siemens S7-1200 CPU 1214C | 192.168.0.10 · firmware V4.5.1 | Lógica de proceso, bandas, sensores y contadores (Snap7). |
| Cognex In-Sight 2801 | 192.168.0.11 | Inspección óptica, conectada al PLC por PROFINET. |
| Pepperl+Fuchs ICE3-8IOL-K45S-RJ45 | 192.168.0.12 | Maestro IO-Link con MQTT/JSON nativo; comunicación entre dispositivos. |
| Dos bandas transportadoras de 50 cm | Salidas %Q0.2 (cámara) y %Q0.3 (almacén) | Transporte de entrada y salida de piezas. |

El intercambio de estados y comandos entre el PLC (controlador PROFINET) y el UR5e (dispositivo IO) se realiza mediante registros de propósito general sobre PROFINET IO, sin cableado punto a punto de entradas y salidas digitales. El ciclo validado por cronómetro es de **78.45 s por pieza**.

## Resultados

Se ejecutaron tres corridas prolongadas con el conector (detalle completo en el [reporte final](documentacion/reporte/Celda_Reporte_Final.pdf)):

| Corrida | Duración | Piezas | Disponibilidad | Rendimiento | OEE |
|---|---|---|---|---|---|
| 1 | 3,983 min (66.4 h) | 2,378 | 100.0 % | 59.7 % | 59.7 % |
| 2 | 3,214 min (53.6 h) | 2,315 | 100.0 % | 72.0 % | 72.0 % |
| 3 | 4,927 min (82.1 h) | 3,098 | 99.0 % | 63.5 % | 62.9 % |

La calidad se mantiene fija en 100 % en esta versión. La potencia eléctrica media del robot fue de aproximadamente 25 W durante la operación, lo que permite distinguir operación de inactividad sin sensores adicionales.

## Publicador Global V5

El conector se encuentra en [`src/publicador/Publicador_Global_V5.py`](src/publicador/Publicador_Global_V5.py) (documentación específica en [`src/publicador/README.md`](src/publicador/README.md)).

| Parámetro | Valor |
|---|---|
| Lectura RTDE (UR5e) | 50 Hz |
| Lectura del PLC (Snap7) | 2 Hz |
| Telemetría MQTT local y CSV | 2 Hz |
| Envío a Factory View (Avint) | cada 5 s, e inmediato ante eventos; *heartbeat* cada 30 s |
| Inserción en PostgreSQL | cada 60 s (39 columnas) |
| Tiempo de ciclo ideal para el rendimiento | 240 s por ciclo de 4 piezas |
| Detección de robot sin movimiento | 120 s con variación de la articulación base inferior a 0.005 rad |

| Versión | Archivo | Descripción |
|---|---|---|
| V3 | [`Publicador_Global_V3.py`](src/publicador/Publicador_Global_V3.py) | Primera iteración del publicador. |
| V4 | [`Publicador_Global_V4.py`](src/publicador/Publicador_Global_V4.py) | Iteración intermedia. |
| **V5** | [`Publicador_Global_V5.py`](src/publicador/Publicador_Global_V5.py) | **Versión final**, incluida en las imágenes ISO y documentada en el manual y la ficha técnica. |

<p align="center">
  <img src="documentacion/tecnica/Ficha%20t%C3%A9cnica%20-%20Script%20Publicador%20V5.jpeg" alt="Ficha técnica del Publicador Global V5" width="560">
</p>

<p align="center"><sub>Ficha técnica del Publicador Global V5: red, variables del PLC, OEE y esquema de datos.</sub></p>

El dashboard configurado en Factory View se exporta en [`configuracion/avint/Dashboard_AVINT.json`](configuracion/avint/Dashboard_AVINT.json) (*Monitoreo de Celda*).

## Entregables y distribución

Los entregables del proyecto son las imágenes ISO de datos (no booteables, montables en Ubuntu 24.04 y Windows 11 y copiables a una memoria USB) incluidas en [`distribucion/v5/`](distribucion/v5/):

| Archivo | Contenido | Plataforma |
|---|---|---|
| [`Celda_Monitor_ISO1_Docker.iso`](distribucion/v5/Celda_Monitor_ISO1_Docker.iso) | Celda Monitor completo en Docker: broker MQTT, PostgreSQL, publicador y pgAdmin. | Ubuntu 24.04 y Windows 11 |
| [`Celda_Monitor_ISO2_Publicador_V5.iso`](distribucion/v5/Celda_Monitor_ISO2_Publicador_V5.iso) | Publicador Global V5 con Mosquitto y PostgreSQL locales y entorno virtual de Python. | Ubuntu 24.04 |
| [`Celda_Monitor_Entrega_v5.zip`](distribucion/v5/Celda_Monitor_Entrega_v5.zip) | Paquete fuente: scripts de construcción de las ISO, instaladores y guías. | Ubuntu 24.04 |
| [`SHA256SUMS.txt`](distribucion/v5/SHA256SUMS.txt) | Sumas SHA-256 de las dos imágenes ISO. | — |

**Instalación.** Con la ISO montada, ejecutar `bash INSTALAR_UBUNTU.sh` en Ubuntu 24.04 o `INSTALAR_WINDOWS.bat` en Windows 11 (ISO 1), y `bash INSTALAR_UBUNTU.sh` en Ubuntu 24.04 (ISO 2). El procedimiento completo, la configuración de direcciones IP y la resolución de fallas se describen en la [guía rápida](documentacion/guias/Celda%20Monitor_Gu%C3%ADa%20r%C3%A1pida%20de%20instalaci%C3%B3n%2C%20uso%20y%20fallas.pdf) y en el [manual de operación](documentacion/guias/Manual%20de%20Operaci%C3%B3n%20y%20Referencia%20-%20Monitoreo%20UR5e%20y%20PLC%20S7-1200%28para%20script%20del%20publicador%20V5%29.pdf).

**Integridad.** Para comprobar las imágenes desde la carpeta de distribución:

```bash
cd distribucion/v5
sha256sum -c SHA256SUMS.txt
```

## Documentación

| Documento | Descripción |
|---|---|
| [Reporte final](documentacion/reporte/Celda_Reporte_Final.pdf) | Reporte final del proyecto: diseño, arquitectura, corridas, ciberseguridad y análisis de factibilidad. |
| [Manual de operación y referencia](documentacion/guias/Manual%20de%20Operaci%C3%B3n%20y%20Referencia%20-%20Monitoreo%20UR5e%20y%20PLC%20S7-1200%28para%20script%20del%20publicador%20V5%29.pdf) | Operación y referencia del monitoreo del UR5e y el PLC S7-1200 con el publicador V5. |
| [Guía rápida](documentacion/guias/Celda%20Monitor_Gu%C3%ADa%20r%C3%A1pida%20de%20instalaci%C3%B3n%2C%20uso%20y%20fallas.pdf) | Instalación, uso y resolución de fallas de Celda Monitor. |
| [Documentación del Publicador Global V5 (PDF)](documentacion/tecnica/Documentaci%C3%B3n%20del%20Publicador%20Global%20V5%20%28UR5e%20%2B%20S7-1200%29.pdf) · [DOCX](documentacion/tecnica/Documentaci%C3%B3n%20del%20Publicador%20Global%20V5%20%28UR5e%20%2B%20S7-1200%29.docx) | Descripción técnica del conector. |
| [Ficha técnica del publicador V5](documentacion/tecnica/Ficha%20t%C3%A9cnica%20-%20Script%20Publicador%20V5.jpeg) | Resumen de red, variables del PLC, métricas OEE y esquema de datos. |
| [Mapeo de variables y alertas](documentacion/tecnica/SM_ICP_Mapeo_Variables_Alertas.xlsx) | Correspondencia de variables y alertas del sistema (XLSX). |

El índice completo se encuentra en [`documentacion/README.md`](documentacion/README.md).

## Presentación en el evento define X

El proyecto se presentó en el evento **define X** (Expo Ingenierías, Campus Puebla, diciembre de 2026). La lámina y el póster de 60 × 90 cm utilizados en esa presentación se incluyen en este repositorio como respaldo del evento, en [`documentacion/evento_defineX/`](documentacion/evento_defineX/):

- [Lámina define X](documentacion/evento_defineX/Lamina_defineX_60x90cm.pdf)
- [Póster define X](documentacion/evento_defineX/Poster_defineX_60x90.pdf)

## Galería

<table>
  <tr>
    <td align="center" width="50%"><img src="assets/galeria/Celda%20Ciber%20-%20Foto%201.jpeg" alt="Celda con UR5e, cámara de inspección y banda transportadora"><br><sub>UR5e, cámara de inspección y banda transportadora.</sub></td>
    <td align="center" width="50%"><img src="assets/galeria/Celda%20Ciber%20-%20Foto%203.jpeg" alt="Vista general de la celda"><br><sub>Vista general de la celda.</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="assets/galeria/Celda%20Ciber%20-%20Foto%202.jpeg" alt="Tablero con el PLC Siemens S7-1200"><br><sub>Tablero con el PLC Siemens S7-1200.</sub></td>
    <td align="center" width="50%"><img src="assets/galeria/Celda%20Ciber%20-%20Webcams.jpeg" alt="Cámaras de la celda y dashboard en operación"><br><sub>Cámaras de la celda durante la operación y dashboard de monitoreo.</sub></td>
  </tr>
</table>

## Estructura del repositorio

```text
Celda-Manufactura/
├── README.md
├── assets/
│   ├── arquitectura/          Diagramas de arquitectura (con fuentes SVG)
│   └── galeria/               Fotografías, dashboard y capturas de la celda
├── configuracion/
│   └── avint/                 Exportación del dashboard de Factory View
├── distribucion/
│   └── v5/                    Imágenes ISO, paquete de entrega y sumas SHA-256
├── documentacion/
│   ├── evento_defineX/        Lámina y póster del evento define X
│   ├── guias/                 Guía rápida y manual de operación
│   ├── reporte/               Reporte final
│   └── tecnica/               Documentación técnica, ficha y mapeo de variables
├── proyectos_automatizacion/
│   ├── plc/                   Proyecto del PLC (TIA Portal)
│   └── vision/                Trabajo de inspección de la cámara Cognex In-Sight
└── src/
    └── publicador/            Publicador Global V3, V4 y V5
```

El inventario detallado se encuentra en [`documentacion/ESTRUCTURA.md`](documentacion/ESTRUCTURA.md).

## Alcance y trabajo futuro

- **Calidad con visión:** integrar la cámara Cognex In-Sight 2801 mediante OPC UA para incorporar los veredictos OK/NOK al cálculo de calidad y del OEE.
- **Seguridad de la comunicación:** cifrado de extremo a extremo (MQTTS/mTLS, OPC UA cifrado) y control de acceso por tópico en el broker local.
- **Operación colaborativa:** ampliar la receta RTDE con el estado de seguridad del robot (*safety status*, escalado de velocidad y modos de protección) para distinguir paros protectores, de salvaguarda y de emergencia.

## Créditos

Proyecto desarrollado en la Concentración de Sistemas Ciberfísicos, Tecnológico de Monterrey, Campus Puebla.

**Autores:** Aldo Daniel Mendoza Valle · Erik García Cruz

**Socios formadores:** Universal Robots · Avint IIoT

---

<div align="center">
  <sub><strong>Celda de Manufactura · Sistema de Monitoreo Ciberfísico</strong></sub><br>
  <sub>UR5e · Siemens S7-1200 · Python · MQTT · PostgreSQL · Factory View (Avint)</sub>
</div>
