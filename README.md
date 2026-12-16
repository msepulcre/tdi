# Tratamiento Digital de la Información

Código completo de las cuatro prácticas y laboratorio de diseño de un enlace
de comunicaciones extremo a extremo. El alumnado configura, experimenta y
justifica sus decisiones en el informe y la presentación oral.

Cada equipo creará para el proyecto un repositorio privado a partir de la
plantilla completa proporcionada por el profesor. Un integrante invita al resto
del equipo y al profesor como colaboradores. Los casos y las condiciones de
entrega se resumen en [GUIA_ALUMNADO_PROYECTO.md](GUIA_ALUMNADO_PROYECTO.md).

## Preparación del proyecto final

En Windows, haz doble clic en [Abrir_simulador.cmd](Abrir_simulador.cmd) desde
la carpeta del repositorio. La primera vez crea `.venv` e instala los paquetes
si hacen falta. Después abre el simulador en el navegador. Si falta Python 3.12,
instálalo desde el enlace de abajo, marca **Add Python to PATH** y vuelve a
abrir el archivo. Mantén abierta la ventana de comandos mientras usas el panel.

En macOS, abre [Abrir_simulador.command](Abrir_simulador.command) con doble clic
desde Finder. Necesita Python 3.12 y crea o reutiliza el entorno `.venv`. Si
faltan paquetes, instala la lista completa, incluidos `reedsolo` y
`scikit-dsp-comm`, usando el mismo Python con el que abre el simulador.
También se puede ejecutar desde Terminal con `sh Abrir_simulador.command`.

## Preparación manual

Instala [Python 3.12](https://www.python.org/downloads/release/python-31210/) y
abre una terminal en la raíz del repositorio, donde están
`requirements-proyecto-final.txt` y `app_proyecto_final.py`. Ejecuta los
comandos de tu sistema. El primer comando debe mostrar Python 3.12.

### Windows (CMD o PowerShell)

Con el lanzador `py`, comprueba que la versión es 3.12 antes de crear el entorno.

```cmd
py -3.12 --version
py -3.12 -m venv .venv
```

**Si Windows no reconoce `py`**, abre un CMD o PowerShell nuevo fuera de
Anaconda Prompt y ejecuta `python --version`. Si tampoco se reconoce
`python`, se abre Microsoft Store o aparece otra versión, instala Python
3.12 desde el enlace anterior, marca **Add Python to PATH** en el instalador
y abre otra consola. Si Python 3.12 ya está instalado, puedes volver a abrir
el instalador, elegir **Modify** y habilitar la opción de PATH.

Cuando `python --version` muestre Python 3.12, crea el entorno desde la raíz
del repositorio.

```cmd
python -m venv .venv
```

Si sigue apareciendo otra versión, usa la ruta completa del `python.exe` de
Python 3.12 y comprueba su versión antes de crear el entorno. En CMD escribe,
por ejemplo, `"C:\ruta\de\Python312\python.exe" --version` y luego usa esa
misma ruta con `-m venv .venv`. En PowerShell antepón `&` a la ruta entre
comillas en ambos comandos.

Con `.venv` creado, instala los paquetes y comprueba el entorno.

```cmd
.\.venv\Scripts\python.exe -m pip install -r requirements-proyecto-final.txt
.\.venv\Scripts\python.exe comprobar_entorno.py
```

### macOS y Linux

```sh
python3.12 --version
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-proyecto-final.txt
.venv/bin/python comprobar_entorno.py
```

La comprobación debe mostrar **Entorno TDI preparado**. Para ejecutar las
pruebas del repositorio, usa el mismo intérprete con `-m pytest -q`.
Si un entorno existente da un error de importación de `reedsolo` o
`sk_dsp_comm`, vuelve a ejecutar los dos últimos comandos de tu sistema.

## Panel del proyecto final

```cmd
.\.venv\Scripts\python.exe -m streamlit run app_proyecto_final.py --server.address 127.0.0.1
```

En macOS y Linux, usa el intérprete de la otra ruta.

```sh
.venv/bin/python -m streamlit run app_proyecto_final.py --server.address 127.0.0.1
```

Si el navegador no se abre automáticamente, abre `http://127.0.0.1:8501/` o
la dirección local que indique la consola. Mantén la consola abierta mientras
usas el panel y pulsa `Ctrl+C` para detenerlo.

En **Configuración del sistema**, elige los ajustes, escribe un nombre y pulsa
**Simular**. Se guardan la configuración, los CSV y las gráficas de todas las
repeticiones. Consulta la reconstrucción y las gráficas en **Resultados**.
Abre, descarga o elimina simulaciones desde **Simulaciones realizadas**.
También puedes abrir `resultados.html` con doble clic desde la carpeta de la
simulación. La vista usa los PNG de esa carpeta e incluye las métricas y
enlaces a los CSV. Para compartirla, copia la carpeta completa.

El modo de entrega permite visualizar daños en un solo envío o usar CRC con
retransmisiones limitadas. El retorno ACK/NACK se modela ideal, con duración y
espera configurables que cuentan en el rendimiento y la latencia.

Cada campo y métrica tiene un signo **?** con una explicación emergente. En
**Guía** se muestra directamente el [manual HTML](docs/manual_proyecto_final.html) completo.
Las imágenes cargadas y el ejemplo integrado se transmiten en RGB, sin el
contenedor PNG/JPEG; se mantiene la carga de ensayos antiguos en gris.

También puede ejecutarse el mismo motor sin interfaz. En los ejemplos siguientes,
sustituye `python` por la ruta del intérprete del entorno de tu sistema.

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

- Entrelazado por bloques y Reed–Solomon acortado sobre GF(256).
- Estimación LS, MAP con previa gaussiana y Kalman. Ecualización ZF y MMSE con canal estimado
  y seguimiento LMS dirigido por decisiones. El ajuste LS con pilotos se desarrolla en el apartado 6.4.
- Perfiles EPA/EVA publicados y adaptados a una rejilla de símbolos; variante móvil
  con Doppler por trayecto y escenarios que el usuario caracteriza mediante pilotos.
- Evaluación de objetivos con varias semillas, guardando cada ensayo completo.
- Panel apaisado con transmisor, canal, receptor, entrega y simulación en la misma pestaña.

[GUIA_ALUMNADO_PROYECTO.md](GUIA_ALUMNADO_PROYECTO.md) resume los casos de estudio,
los resultados que se deben presentar y la exposición oral.
