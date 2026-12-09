
<div align="center">

  <img src="assets/galeria/Collage_Celda_1920x1080.png" alt="Vista general de la celda de manufactura" width="100%">

  <h1>Celda de Manufactura · Sistema de Monitoreo Ciberfísico</h1>
  <p><strong>Integración de un robot colaborativo UR5e y un PLC Siemens S7-1200 para supervisión, trazabilidad y análisis de operación.</strong></p>

  <p>
    <img src="https://img.shields.io/badge/Automatizaci%C3%B3n-Industrial-176B87?style=for-the-badge" alt="Automatización industrial">
    <img src="https://img.shields.io/badge/Robot-UR5e-20232A?style=for-the-badge" alt="Universal Robots UR5e">
    <img src="https://img.shields.io/badge/PLC-Siemens%20S7--1200-009999?style=for-the-badge" alt="Siemens S7-1200">
    <img src="https://img.shields.io/badge/Backend-Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/Mensajer%C3%ADa-MQTT-660066?style=for-the-badge" alt="MQTT">
    <img src="https://img.shields.io/badge/Base%20de%20datos-PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL">
  </p>

  <p><em>Repositorio técnico · Código fuente · Configuraciones · Documentación · Entregables</em></p>
</div>

---

## 📌 Índice

- [Acerca del proyecto](#-acerca-del-proyecto)
- [Arquitectura del sistema](#-arquitectura-del-sistema)
- [Flujo de información](#-flujo-de-información)
- [Estructura del repositorio](#-estructura-del-repositorio)
- [Componentes principales](#-componentes-principales)
- [Versiones y distribución](#-versiones-y-distribución)
- [Documentación y entregables](#-documentación-y-entregables)
- [Integridad de los archivos](#-integridad-de-los-archivos)
- [Notas de uso](#-notas-de-uso)

## 🧩 Acerca del proyecto

Este proyecto integra tecnologías de automatización y monitoreo para una celda robótica de manufactura. El sistema reúne información del robot colaborativo **Universal Robots UR5e** y del controlador **Siemens S7-1200**, y la distribuye a servicios locales y herramientas de supervisión.

La solución contempla:

- Adquisición de datos del robot mediante **RTDE**.
- Lectura de variables y señales del PLC mediante **Snap7**.
- Publicación de telemetría a través de **MQTT**.
- Registro histórico local en archivos **CSV**.
- Persistencia relacional mediante **PostgreSQL**.
- Visualización y supervisión remota mediante **Factory View (AVINT)**.

El repositorio conserva distintas iteraciones del publicador, configuraciones, proyectos de automatización, documentación técnica y paquetes de entrega.

## 🏗️ Arquitectura del sistema

La siguiente imagen corresponde a la arquitectura de manufactura incluida en el repositorio.

<p align="center">
  <img src="assets/arquitectura/Arquitectura%20de%20manufactura.jpg" alt="Arquitectura de la celda de manufactura" width="92%">
</p>

### Flujo general

| Etapa | Tecnología / componente | Función |
|---|---|---|
| Adquisición del robot | UR5e + RTDE | Variables cinemáticas, estado y telemetría del robot. |
| Adquisición del PLC | Siemens S7-1200 + Snap7 | Señales de proceso, sensores y contadores de producción. |
| Procesamiento | Python | Integra y organiza los datos de las fuentes industriales. |
| Comunicación local | MQTT / Mosquitto | Distribuye los datos dentro de la celda. |
| Historial | CSV | Conserva registros de telemetría. |
| Persistencia | PostgreSQL | Almacena información estructurada para consulta y trazabilidad. |
| Supervisión | Factory View (AVINT) | Presenta indicadores y variables para monitoreo remoto. |

> **Nota:** las frecuencias, direcciones de red y parámetros concretos dependen de la configuración de la instalación. Consulta el código y la documentación técnica antes de conectar el sistema a equipos reales.

## 🔄 Flujo de información

```text
┌──────────────────────┐       RTDE       ┌────────────────────────┐
│ Robot colaborativo   │ ───────────────► │                        │
│ Universal Robots     │                  │   Publicador Global    │
│ UR5e                 │                  │       Python           │
└──────────────────────┘                  │                        │
                                          └───────────┬────────────┘
┌──────────────────────┐     Snap7                    │
│ PLC Siemens          │ ────────────────────────────►│
│ S7-1200              │                              │
└──────────────────────┘                              │
                    ┌─────────────────────────────────┼──────────────────────┐
                    ▼                                 ▼                      ▼
             ┌────────────┐                    ┌────────────┐         ┌──────────────┐
             │ MQTT local │                    │ CSV        │         │ PostgreSQL   │
             │ Mosquitto  │                    │ histórico  │         │              │
             └─────┬──────┘                    └────────────┘         └──────────────┘
                   │
                   ▼
             ┌────────────┐
             │ AVINT      │
             │ Dashboard  │
             └────────────┘
```

## 🗂️ Estructura del repositorio

El contenido está agrupado por tipo de recurso y propósito para localizar rápidamente código, configuraciones, documentación, proyectos y entregables.

```text
Celda-Manufactura/
├── README.md
├── assets/
│   ├── arquitectura/
│   └── galeria/
├── configuracion/
│   └── avint/
├── distribucion/
│   └── v5/
├── documentacion/
│   ├── entregables/
│   ├── guias/
│   └── tecnica/
├── proyectos_automatizacion/
│   ├── plc/
│   └── robot/
└── src/
    └── publicador/
```

Consulta el [índice de documentación](documentacion/README.md) y el [inventario de archivos](documentacion/ESTRUCTURA.md) para acceder a cada material.

## ⚙️ Componentes principales

### Publicador Global

Se conservan las tres versiones disponibles del publicador:

| Versión | Archivo | Descripción |
|---|---|---|
| V3 | [Publicador_Global_V3.py](src/publicador/Publicador_Global_V3.py) | Iteración anterior del publicador. |
| V4 | [Publicador_Global_V4.py](src/publicador/Publicador_Global_V4.py) | Iteración intermedia. |
| V5 | [Publicador_Global_V5.py](src/publicador/Publicador_Global_V5.py) | Versión V5 incluida en el repositorio. |

El publicador V5 integra la lectura del UR5e y el PLC, y contempla salidas de telemetría hacia MQTT, CSV, PostgreSQL y AVINT. Revisa las dependencias y los parámetros de configuración del script antes de ejecutarlo.

### Dashboard AVINT

La configuración exportada se encuentra en [Dashboard_AVINT.json](configuracion/avint/Dashboard_AVINT.json). El archivo identifica el dashboard **Monitoreo de Celda v6**.

### Proyectos de automatización

- [Proyecto PLC](proyectos_automatizacion/plc/Finalv1.zap19)
- [Proyecto del robot](proyectos_automatizacion/robot/Partes_Final.jobx)

Estos archivos se conservan en su formato original. Para abrirlos se requiere el software compatible con cada formato y la versión correspondiente del entorno de ingeniería.

## 📦 Versiones y distribución

Los paquetes existentes se encuentran agrupados en [distribucion/v5/](distribucion/v5/):

| Archivo | Contenido |
|---|---|
| [Celda_Monitor_Entrega_v5.zip](distribucion/v5/Celda_Monitor_Entrega_v5.zip) | Paquete de entrega V5. |
| [Celda_Monitor_ISO1_Docker.iso](distribucion/v5/Celda_Monitor_ISO1_Docker.iso) | Imagen ISO 1 — Docker. |
| [Celda_Monitor_ISO2_Publicador_V5.iso](distribucion/v5/Celda_Monitor_ISO2_Publicador_V5.iso) | Imagen ISO 2 — Publicador V5. |
| [SHA256SUMS.txt](distribucion/v5/SHA256SUMS.txt) | Hashes SHA-256 registrados para las dos imágenes ISO. |

Los nombres se mantienen tal como fueron entregados. La presencia de un archivo en el repositorio no sustituye una prueba de instalación o validación en hardware.

## 📚 Documentación y entregables

La documentación se organizó por propósito:

- **Guías:** instalación, uso, operación y diagnóstico de fallas.
- **Técnica:** documentación del Publicador Global V5, ficha técnica y mapeo de variables/alertas.
- **Entregables:** lámina y póster del proyecto.
- **Arquitectura y galería:** imágenes de referencia, diagramas y fotografías de la celda.

Acceso directo: [documentacion/README.md](documentacion/README.md).

## 🔐 Integridad de los archivos

Para comprobar las imágenes ISO desde la carpeta de distribución:

```bash
cd distribucion/v5
sha256sum -c SHA256SUMS.txt
```

La comprobación compara los archivos presentes con los hashes registrados. Si se vuelve a generar una ISO, actualiza su suma SHA-256 antes de distribuirla.

## 📝 Notas de uso

1. Revisa la guía rápida y el manual de operación antes de desplegar el sistema.
2. Comprueba conectividad, direcciones IP, puertos y permisos de los equipos industriales.
3. Verifica las dependencias de Python y los servicios MQTT/PostgreSQL requeridos por el entorno.
4. Mantén respaldos de los proyectos de PLC y robot antes de realizar cambios en los equipos.
5. Utiliza los archivos de esta publicación como referencia; valida cada paquete en el entorno de destino.

---

<div align="center">
  **Celda de Manufactura · Sistema de Monitoreo Ciberfísico**
  <sub>UR5e · Siemens S7-1200 · Python · MQTT · PostgreSQL · AVINT</sub>
</div>
