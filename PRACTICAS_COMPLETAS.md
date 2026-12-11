# Base completa para el proyecto final

El alumnado recibe el código de los bloques. El trabajo de laboratorio se centra
en preguntas, configuración, experimentos e interpretación. Las soluciones de
fuente y canal proceden de `tdi-msepulcre`; las prácticas vigentes 3/4 ya estaban
disponibles localmente en este repositorio.

| Práctica | Bloques vigentes | Experimentos |
|---|---|---|
| 1 | `sources.py`, `metrics.py`, `source_coding/` | `practica_01_parte_1/2.py` |
| 2 | `digital_link.py`, `channel_coding/` | `practica_02_parte_1/2.py` |
| 3 | `estimation.py` | `practica_03.py` |
| 4 | `channel_equalization.py` | `practica_04.py` |

Los módulos `statistical_channel.py`, `equalization.py`, `learning_receiver.py`
y sus pruebas corresponden a borradores anteriores. Se conservan sin cambios;
sus tres archivos de pruebas se excluyen explícitamente en `pytest.ini` porque
las plantillas siguen sin implementar y no son los módulos de las prácticas vigentes.
La práctica 5 queda fuera del proyecto acordado.

## Verificación

`python -m pytest` comprueba la base vigente. Las pruebas nuevas de Viterbi usan
un codificador escalar independiente, enumeración de todas las palabras cortas,
ruido, borrados implícitos y comparación con FECConv. El contrato de salida es
N-D+1 bits; el simulador deberá aportar el relleno de terminación necesario.

`python -m experiments.benchmark_viterbi` mide ambos decodificadores con las mismas
observaciones. La velocidad depende del equipo y de los parámetros. El código
propio conoce el estado inicial cero; FECConv y el código propio pueden diferir
en inicialización y desempate, por lo que no se exige identidad bajo cualquier ruido.
El oráculo exhaustivo comprueba optimalidad en los bloques cortos.

La implementación propia admite L de 2 a 13 y decisiones duras, blandas cuantificadas
y no cuantificadas. La biblioteca queda en `convolutional_reference.py`. Hamming
sigue usando la biblioteca. Las prácticas existentes mantienen sus interfaces.
