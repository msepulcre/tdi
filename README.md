# Tratamiento Digital de la Información

Código completo de las cuatro prácticas y laboratorio de diseño de un enlace
de comunicaciones extremo a extremo. El alumnado configura, experimenta y
justifica sus decisiones en el informe y la presentación oral.

Este curso, el proyecto se realiza desde un único repositorio nuevo del grupo,
creado a partir de la versión completa de la plantilla que confirme el profesor.
Se invita a los demás integrantes y al profesor; se conservan los repositorios
previos sin copiar sus implementaciones individuales encima de esta base.
El encargo se organiza en dos casos de diseño, resumidos en
[GUIA_ALUMNADO_PROYECTO.md](GUIA_ALUMNADO_PROYECTO.md).

## Preparación

```text
conda env create -f environment.yml
conda activate tdi
python comprobar_entorno.py
python -m pytest
```

Si ya existe el entorno: `conda env update -f environment.yml --prune`.
Como alternativa, con Python 3.12 puede crearse un entorno virtual e instalar
`requirements-proyecto-final.txt`. Ejecutar los comandos desde la raíz del repositorio.

## Panel del proyecto final

```text
python -m streamlit run app_proyecto_final.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Seleccionar fuente, compresión, código, modulación, canal y receptor; pulsar
**Transmitir**. Se muestran el texto o imagen recibidos, las constelaciones,
errores, fiabilidad y rendimiento útil. El botón **Guardar experimento con CSV
y gráficas** conserva el ensayo completo en una carpeta nueva.

El modo de entrega permite visualizar daños en un solo envío o usar CRC con
retransmisiones limitadas. El retorno ACK/NACK se modela ideal, con duración y
espera configurables que cuentan en el rendimiento y la latencia.

Cada campo y métrica tiene un signo **?** con una explicación emergente. En
**Guía** puede consultarse y descargarse el [manual HTML](docs/manual_proyecto_final.html).
Las imágenes cargadas y el ejemplo integrado se transmiten en RGB, sin el
contenedor PNG/JPEG; se mantiene la carga de ensayos antiguos en gris.

También puede ejecutarse el mismo motor sin interfaz:

```text
python -m experiments.proyecto_final --demo text --label primera_prueba
python -m experiments.proyecto_final --demo image --label imagen
python -m experiments.proyecto_final --demo text --delivery-mode reliable --max-retransmissions 3 --label entrega_fiable
```

Consultar [PROYECTO_FINAL.md](PROYECTO_FINAL.md) para configuraciones, exportación,
supuestos y misiones sugeridas. [PRACTICAS_COMPLETAS.md](PRACTICAS_COMPLETAS.md)
identifica los módulos vigentes y los borradores conservados.

## Organización

- `tdi/`: funciones reutilizables; `final_project/` contiene la integración.
- `experiments/`: estudios de las prácticas, programa del proyecto y benchmark.
- `tests/`: comprobaciones de corrección e integración.
- `resultados/proyecto_final/`: ensayos personales, excluidos de Git.
- `verificacion/`: mediciones de referencia de esta implementación.

Fuente: sin compresión, Huffman, aritmética y LZ77. Canal: sin FEC, Hamming,
SECDED y convolucional. Modulaciones: BPSK, QPSK y 16-QAM. Las funciones FIR compartidas
admiten señales reales/complejas y mantienen las llamadas de las prácticas.
Los decisores DFE/MLSE originales siguen siendo específicos de BPSK.

Viterbi usa una implementación NumPy propia, con oráculos independientes y
FECConv como referencia. `python -m experiments.benchmark_viterbi` permite medir
el rendimiento en cada ordenador. Se conserva `scikit-dsp-comm` para Hamming,
perforado en la práctica y comprobaciones de referencia.

## Ampliaciones del laboratorio

- Viterbi blando mediante LLR, calibrado con pilotos reservados.
- Entrelazado por bloques y Hamming extendido SECDED.
- Estimación LS o regularizada y MMSE basado en el canal estimado.
- Perfiles EPA/EVA publicados y adaptados a una rejilla de símbolos; variante móvil
  con Doppler por trayecto y escenario oculto extendido.
- Evaluación de objetivos con varias semillas, guardando cada ensayo completo.
- Panel apaisado por pestañas: configurar, destino, diagnóstico, ensayos y evaluación.

[GUIA_ALUMNADO_PROYECTO.md](GUIA_ALUMNADO_PROYECTO.md) propone las misiones,
evidencias para el informe y cuestiones para la defensa oral.
