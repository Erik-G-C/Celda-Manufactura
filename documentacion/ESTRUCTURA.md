
# Inventario y organización del repositorio

## Criterio aplicado

El repositorio se reorganizó por tipo de recurso y propósito. Los archivos existentes se trasladaron conservando sus nombres y contenido binario; no se eliminaron versiones ni entregables. El README principal renovado y este inventario son documentación de navegación. El README original se conserva íntegro en documentacion/README_PREVIO.md.

## Correspondencia de archivos

| Archivo original | Nueva ubicación |
|---|---|
| README.md original | documentacion/README_PREVIO.md (copia íntegra de referencia) |
| Publicador_Global_V3.py | src/publicador/Publicador_Global_V3.py |
| Publicador_Global_V4.py | src/publicador/Publicador_Global_V4.py |
| Publicador_Global_V5.py | src/publicador/Publicador_Global_V5.py |
| Dashboard_AVINT.json | configuracion/avint/Dashboard_AVINT.json |
| Finalv1.zap19 | proyectos_automatizacion/plc/Finalv1.zap19 |
| Partes_Final.jobx | proyectos_automatizacion/robot/Partes_Final.jobx |
| Celda_Monitor_Entrega_v5.zip | distribucion/v5/Celda_Monitor_Entrega_v5.zip |
| Celda_Monitor_ISO1_Docker.iso | distribucion/v5/Celda_Monitor_ISO1_Docker.iso |
| Celda_Monitor_ISO2_Publicador_V5.iso | distribucion/v5/Celda_Monitor_ISO2_Publicador_V5.iso |
| SHA256SUMS.txt | distribucion/v5/SHA256SUMS.txt |
| Arquitectura de manufactura.jpg | assets/arquitectura/Arquitectura de manufactura.jpg |
| Arquitectura propuesta inicialmente de la celda.jpeg | assets/arquitectura/Arquitectura propuesta inicialmente de la celda.jpeg |
| Celda Ciber - Webcams.jpeg | assets/galeria/Celda Ciber - Webcams.jpeg |
| Collage_Celda_1920x1080.png | assets/galeria/Collage_Celda_1920x1080.png |
| imagen_2026-11-18_185326199.png | assets/galeria/imagen_2026-11-18_185326199.png |
| Celda Monitor_Guía rápida de instalación, uso y fallas.pdf | documentacion/guias/Celda Monitor_Guía rápida de instalación, uso y fallas.pdf |
| Manual de Operación y Referencia - Monitoreo UR5e y PLC S7-1200.pdf | documentacion/guias/Manual de Operación y Referencia - Monitoreo UR5e y PLC S7-1200.pdf |
| Documentación del Publicador Global V5 (UR5e + S7-1200).docx | documentacion/tecnica/Documentación del Publicador Global V5 (UR5e + S7-1200).docx |
| Documentación del Publicador Global V5 (UR5e + S7-1200).pdf | documentacion/tecnica/Documentación del Publicador Global V5 (UR5e + S7-1200).pdf |
| Ficha Tecnica.jpg | documentacion/tecnica/Ficha Tecnica.jpg |
| Ficha Técnica - Sistema de Monitoreo Global UR5e y PLC S7-1200.pdf | documentacion/tecnica/Ficha Técnica - Sistema de Monitoreo Global UR5e y PLC S7-1200.pdf |
| SM_ICP_Mapeo_Variables_Alertas.xlsx | documentacion/tecnica/SM_ICP_Mapeo_Variables_Alertas.xlsx |
| Lamina_defineX_60x90cm.pdf | documentacion/entregables/Lamina_defineX_60x90cm.pdf |
| Poster_defineX_60x90.pdf | documentacion/entregables/Poster_defineX_60x90.pdf |

## Resumen

- **25 archivos preexistentes** conservados y reubicados.
- **0 archivos preexistentes eliminados.**
- Los archivos de código, documentos, imágenes, proyectos de automatización, ZIP, ISO y hashes conservan sus datos originales.
- Se añadieron un README principal renovado y dos documentos de navegación.
- Las sumas SHA-256 se mantienen junto a las ISO, por lo que sus rutas relativas siguen siendo válidas al ejecutar la comprobación desde distribucion/v5/.

## Árbol de alto nivel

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
