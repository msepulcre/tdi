# Tratamiento Digital de la Información

Código completo de las cuatro prácticas y laboratorio de diseño de un enlace
de comunicaciones extremo a extremo. El alumnado configura, experimenta y
justifica sus decisiones en el informe y la presentación oral.

Cada equipo creará para el proyecto un repositorio privado a partir de la
plantilla completa proporcionada por el profesor. Un integrante invita al resto
del equipo y al profesor como colaboradores. Los casos y las condiciones de
entrega se resumen en [GUIA_ALUMNADO_PROYECTO.md](GUIA_ALUMNADO_PROYECTO.md).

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

Abrir un navegador y escribir `http://127.0.0.1:8501/` en la barra de direcciones.
Mantener la consola abierta mientras se utiliza el panel.

En **Configuración del sistema**, selecciona los ajustes y pulsa **Simular una
vez** para usar la semilla inicial. **Simular varias semillas** repite los ajustes
y contrasta las medias con los límites. Consulta la reconstrucción y las gráficas
en **Resultados**. Guarda la última simulación con un nombre en **Ensayos**.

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
supuestos y casos de estudio. [PRACTICAS_COMPLETAS.md](PRACTICAS_COMPLETAS.md)
identifica los módulos vigentes y los borradores conservados.

## Organización

- `tdi/`: funciones reutilizables; `final_project/` contiene la integración.
- `experiments/`: estudios de las prácticas, programa del proyecto y benchmark.
- `tests/`: comprobaciones de corrección e integración.
- `resultados/proyecto_final/`: ensayos personales, excluidos de Git.
- `verificacion/`: mediciones de referencia de esta implementación.

Fuente: sin compresión, Huffman, aritmética y LZ77. Canal: sin FEC, Hamming,
Reed–Solomon y convolucional. SECDED se conserva para ensayos guardados. Modulaciones: BPSK, QPSK y 16-QAM. Las funciones FIR compartidas
admiten señales reales/complejas y mantienen las llamadas de las prácticas.
Los decisores DFE/MLSE originales siguen siendo específicos de BPSK.

Viterbi usa una implementación NumPy propia, con oráculos independientes y
FECConv como referencia. `python -m experiments.benchmark_viterbi` permite medir
el rendimiento en cada ordenador. Se conserva `scikit-dsp-comm` para Hamming,
perforado en la práctica y comprobaciones de referencia.

## Ampliaciones del laboratorio

- Viterbi blando mediante LLR, calibrado con pilotos reservados.
- Entrelazado por bloques y Reed–Solomon acortado sobre GF(256).
- Estimación LS, MAP con previa gaussiana y Kalman. Ecualización ZF y MMSE con canal estimado
  y seguimiento LMS/NLMS dirigido por decisiones.
- Perfiles EPA/EVA publicados y adaptados a una rejilla de símbolos; variante móvil
  con Doppler por trayecto y escenario oculto extendido.
- Evaluación de objetivos con varias semillas, guardando cada ensayo completo.
- Panel apaisado con transmisor, canal, receptor, entrega y simulación en la misma pestaña.

[GUIA_ALUMNADO_PROYECTO.md](GUIA_ALUMNADO_PROYECTO.md) resume los casos de estudio,
los resultados que se deben presentar y la exposición oral.
