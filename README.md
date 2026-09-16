# Tratamiento Digital de la Informacion

Este repositorio contiene el proyecto acumulativo de las practicas de la asignatura. Los modulos de `tdi/` representan bloques reutilizables del sistema de comunicaciones. Los archivos de `experiments/` sirven para ejecutar los estudios de cada practica.

## Puesta en marcha

1. Crea tu repositorio privado a partir de esta plantilla.
2. Clonalo en tu ordenador con GitHub Desktop.
3. Crea el entorno con `conda env create -f environment.yml`.
4. Activa el entorno con `conda activate tdi`.
5. Comprueba la instalacion con `python comprobar_entorno.py`.
6. Ejecuta las pruebas con `python -m pytest`.

## Organizacion

- `tdi/`: funciones que se reutilizaran en practicas posteriores.
- `experiments/`: programas de los estudios experimentales.
- `tests/`: pruebas automaticas del codigo reutilizable.
- `resultados/`: figuras y tablas regenerables.
- `informes/`: informes preparados para el Campus Virtual; esta carpeta no se incorpora al repositorio.

No cambies los nombres ni los argumentos de las funciones proporcionadas. Puedes crear funciones auxiliares cuando te ayuden a organizar el codigo.

## Entrega

Antes de cada entrega, ejecuta las pruebas, revisa el informe y crea el commit indicado en el guion. A continuacion, usa **Push origin** en GitHub Desktop y entrega en el Campus Virtual el enlace al repositorio y el informe en PDF.
