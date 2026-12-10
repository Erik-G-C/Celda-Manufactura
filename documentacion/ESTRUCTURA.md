# Estructura del repositorio

El repositorio se organiza por tipo de recurso y propósito: código fuente, configuración, proyectos de automatización, distribución, documentación y material gráfico.

## Árbol de directorios

```text
Celda-Manufactura/
├── README.md
├── .gitignore
├── assets/
│   ├── arquitectura/
│   │   └── fuentes_svg/
│   └── galeria/
├── configuracion/
│   └── avint/
├── distribucion/
│   └── v5/
├── documentacion/
│   ├── evento_defineX/
│   ├── guias/
│   ├── reporte/
│   └── tecnica/
├── proyectos_automatizacion/
│   ├── plc/
│   └── vision/
└── src/
    └── publicador/
```

## Inventario de archivos

| Ruta | Descripción |
|---|---|
| `README.md` | Presentación general del proyecto. |
| `.gitignore` | Exclusiones de control de versiones (credenciales locales, datos generados). |
| `assets/arquitectura/Arquitectura de manufactura.jpg` | Arquitectura del sistema de monitoreo. |
| `assets/arquitectura/Arquitectura propuesta inicialmente de la celda.jpeg` | Diagrama funcional de la celda. |
| `assets/arquitectura/fuentes_svg/` | Fuentes editables (SVG) de los dos diagramas. |
| `assets/galeria/Dashboard.png` | Captura completa del dashboard de monitoreo. |
| `assets/galeria/Collage_Celda_1920x1080.png` | Collage de la celda, el monitoreo y el tablero del PLC. |
| `assets/galeria/Celda Ciber - Foto 1.jpeg` | Fotografía de la celda: UR5e, cámara y banda. |
| `assets/galeria/Celda Ciber - Foto 2.jpeg` | Fotografía del tablero con el PLC S7-1200. |
| `assets/galeria/Celda Ciber - Foto 3.jpeg` | Vista general de la celda. |
| `assets/galeria/Celda Ciber - Webcams.jpeg` | Cámaras de la celda durante la operación. |
| `configuracion/avint/Dashboard_AVINT.json` | Exportación del dashboard *Monitoreo de Celda* de Factory View (Avint). |
| `distribucion/v5/Celda_Monitor_ISO1_Docker.iso` | ISO 1: Celda Monitor en Docker. |
| `distribucion/v5/Celda_Monitor_ISO2_Publicador_V5.iso` | ISO 2: Publicador Global V5 con servicios locales. |
| `distribucion/v5/Celda_Monitor_Entrega_v5.zip` | Paquete fuente de la entrega (scripts, instaladores y guías). |
| `distribucion/v5/SHA256SUMS.txt` | Sumas SHA-256 de las imágenes ISO. |
| `documentacion/README.md` | Índice de la documentación. |
| `documentacion/ESTRUCTURA.md` | Este inventario. |
| `documentacion/README_PREVIO.md` | Descripción de la primera iteración del sistema (publicador V3). |
| `documentacion/reporte/Celda_Reporte_Final.pdf` | Reporte final del proyecto. |
| `documentacion/guias/Celda Monitor_Guía rápida de instalación, uso y fallas.pdf` | Guía rápida de instalación, uso y fallas. |
| `documentacion/guias/Manual de Operación y Referencia - Monitoreo UR5e y PLC S7-1200(para script del publicador V5).pdf` | Manual de operación y referencia (publicador V5). |
| `documentacion/tecnica/Documentación del Publicador Global V5 (UR5e + S7-1200).pdf` | Documentación técnica del publicador V5 (PDF). |
| `documentacion/tecnica/Documentación del Publicador Global V5 (UR5e + S7-1200).docx` | Documentación técnica del publicador V5 (DOCX). |
| `documentacion/tecnica/Ficha técnica - Script Publicador V5.jpeg` | Ficha técnica del publicador V5. |
| `documentacion/tecnica/SM_ICP_Mapeo_Variables_Alertas.xlsx` | Mapeo de variables y alertas. |
| `documentacion/evento_defineX/Lamina_defineX_60x90cm.pdf` | Lámina presentada en el evento define X. |
| `documentacion/evento_defineX/Poster_defineX_60x90.pdf` | Póster presentado en el evento define X. |
| `proyectos_automatizacion/plc/Finalv1.zap19` | Proyecto del PLC Siemens S7-1200 (archivo de TIA Portal V19). |
| `proyectos_automatizacion/vision/Partes_Final.jobx` | Trabajo de inspección de partes de la cámara Cognex In-Sight 2801 (EasyBuilder). |
| `src/publicador/README.md` | Documentación del publicador. |
| `src/publicador/Publicador_Global_V3.py` | Publicador Global, versión V3. |
| `src/publicador/Publicador_Global_V4.py` | Publicador Global, versión V4. |
| `src/publicador/Publicador_Global_V5.py` | Publicador Global, versión V5 (final). |

## Versiones

- **Publicador:** la versión V5 es la versión final y la que se distribuye en las imágenes ISO. Las versiones V3 y V4 corresponden a iteraciones previas del desarrollo.
- **Distribución:** las imágenes ISO de [`distribucion/v5/`](../distribucion/v5/) incluyen sus sumas SHA-256 en `SHA256SUMS.txt`.
