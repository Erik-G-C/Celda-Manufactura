# Celda-Manufactura
Celda Manufactura

# Sistema de Monitoreo Ciberfísico — Celda de Manufactura (UR5e + PLC S7-1200)

**Laboratorio de Sistemas Ciberfísicos — Celda 1 (`ur5e-01`)**  
Integración de telemetría industrial en tiempo real, almacenamiento histórico local/relacional y visualización remota en la nube para una celda robótica de ensamble.

---

## 1. Objetivo del Proyecto
Desarrollar, integrar y validar un sistema de monitoreo ciberfísico capaz de adquirir en tiempo real las variables cinemáticas, eléctricas, térmicas y de seguridad de un robot colaborativo **Universal Robots UR5e**, junto con el estado de producción, bandas transportadoras, sensores ópticos y paro de emergencia de un **PLC Siemens S7-1200**, centralizando los datos hacia:
* Un **broker MQTT local** para comunicación de baja latencia en la celda.
* Un **registro histórico acumulativo en CSV** de alta resolución (`2 Hz`).
* Una **base de datos relacional PostgreSQL** para trazabilidad estructurada minuto a minuto.
* La plataforma **Factory View (AVINT)** para supervisión remota y alertas operativas.

---

## 2. Arquitectura General del Sistema

```text
┌───────────────────────────┐       RTDE (50 Hz)        ┌──────────────────────────────────────────┐
│  Robot UR5e (192.168.0.14)│ ────────────────────────► │                                          │
└───────────────────────────┘                           │          Gateway Edge (Python 3)         │
                                                        │         Publicador_Global_V3.py          │
┌───────────────────────────┐      Snap7 (2 Hz)         │                                          │
│ PLC S7-1200 (192.168.0.10)│ ────────────────────────► │  • Lectura paralela UR5e + PLC           │
└───────────────────────────┘                           │  • Lógica NC invertida E-Stop (%I0.4)    │
                                                        └────┬──────────┬──────────┬──────────┬────┘
                                                             │          │          │          │
                   ┌─────────────────────────────────────────┘          │          │          │
                   ▼ (2 Hz)                                             ▼ (2 Hz)   ▼ (60 s)   ▼ (5 s / Excepción)
      ┌─────────────────────────┐                          ┌────────────────┐ ┌──────────┐ ┌──────────────────────┐
      │ Broker MQTT Local       │                          │ CSV Acumulativo│ │PostgreSQL│ │ Factory View (AVINT) │
      │ Mosquitto (127.0.0.1)   │                          │ mediciones_ur5e│ │  Tabla   │ │ Dashboard: Monitoreo │
      └─────────────────────────┘                          │  (36 columnas) │ │ histórica│ │     de Celda v5      │
                                                           └────────────────┘ └──────────┘ └──────────────────────┘
