# Proyecto final: laboratorio de diseño de comunicaciones

## Decisiones acordadas

- Desarrollar en `tdi`, entregando las funciones completas al alumnado.
- Conservar la compatibilidad con las cuatro prácticas vigentes.
- Dar prioridad al diseño, la experimentación y la interpretación en laboratorio.
- Reutilizar código propio o bibliotecas según corrección, claridad y rendimiento.
- Fuente: texto e imagen; sin compresión, Huffman, aritmética y LZ77.
- Canal: sin protección, Hamming y convolucional.
- Modulación: BPSK, QPSK y 16-QAM; energía y ruido definidos explícitamente.
- Canales conocidos y ocultos por convenio: comenzar con multitrayecto fijo y
  añadir variación temporal.
- Motor Python independiente del GUI local. Cada ejecución se conserva con
  configuración, fuente, semillas, revisión del código, CSV, figuras y reconstrucción.
- Mostrar errores y bloques irrecuperables; ofrecer también CRC con
  retransmisiones limitadas y coste de retorno/espera.

## Orden de desarrollo

1. Aportar soluciones de fuente/canal; comprobar las prácticas vigentes y crear
   un commit de base sin incluir borradores, informes ni resultados anteriores.
2. Recuperar y contrastar el Viterbi propio. Documentar diferencias con FECConv
   (estado inicial, empates y decisión retardada); medir tiempos sobre datos iguales.
3. Integrar una cadena mínima con longitudes, terminación y memoria explícitas.
4. Implementar exportación reproducible y restauración de configuraciones.
5. Generalizar señales reales/complejas y completar algoritmos y modulaciones.
6. Incorporar estimación, ecualización, pilotos y canales ocultos/variables.
7. Añadir GUI local, historial y comparación de experimentos.
8. Verificar de extremo a extremo y documentar las misiones del alumnado.

## Criterios de verificación

- Ejemplos conocidos e implementación independiente para los códigos propios.
- Enumeración exhaustiva de secuencias cortas y pruebas con ruido.
- Recuperación exacta sin ruido y correcta alineación de los bits útiles.
- El receptor sólo usa pilotos y decisiones propias; las etiquetas originales
  quedan reservadas al evaluador.
- Los CSV contienen los datos de las gráficas y los denominadores de las métricas.
- Las ejecuciones guardadas no se sobrescriben y la fuente se conserva con hash.
- La interfaz no vuelve a transmitir al cambiar controles ni altera resultados previos.

Los módulos `statistical_channel.py`, `equalization.py`, `learning_receiver.py` y
los experimentos antiguos divididos en partes siguen siendo borradores históricos.
Las prácticas vigentes 3 y 4 usan `estimation.py`, `channel_equalization.py`,
`experiments/practica_03.py` y `experiments/practica_04.py`.

## Estado de esta primera implementación

Completados los ocho pasos para el modo de una sola transmisión: motor,
exportación, GUI local, canales didácticos y pruebas. Los perfiles normalizados de radio, adquisición
de trama y decisiones blandas de QAM quedan fuera de esta primera versión.

## Segunda fase: entrega fiable

Implementados ARQ stop-and-wait con límite configurable, aceptación por CRC y
estructura, retorno ideal con coste, latencia y estado temporal continuo.
CSV por intento, gráfica de coste/entrega y controles del GUI. Se mantiene la
carga de configuraciones de esquema 1 y el modo de visualizar errores.
Las pruebas incluyen rechazo aunque el payload coincida con el original, fin
de presupuesto, ausencia de oráculo, continuidad del ruido y contabilidad.

## Tercera fase: opciones de diseño y cierre del laboratorio

LLR con calibración reservada, entrelazado, SECDED y perfiles publicados EPA/EVA
con aproximación explícita de retardos/fases y movilidad. Evaluación de objetivos
con varias semillas y guía del alumnado. Panel reorganizado en pestañas apaisadas
con una gráfica a la vez. Se mantienen los ensayos de esquemas 1 y 2.

El alcance conserva sincronización conocida y retorno ideal. No se implementa
un estándar RF completo ni se garantiza que un CRC válido o una evaluación
empírica equivalgan a entrega sin errores en cualquier canal.
