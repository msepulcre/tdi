# Proyecto final: diseñar y defender un enlace de comunicaciones

## Encargo del grupo

Diseñar un sistema extremo a extremo capaz de transmitir texto y una imagen
por distintos canales, justificando sus decisiones y los compromisos de
fiabilidad, eficiencia y latencia. Se proporciona el código de los bloques y
su integración. El trabajo central es formular hipótesis, experimentar y decidir.

El grupo comparte una única solución. Sus tres integrantes deben conocer la
cadena completa y participar en el informe y la presentación oral.

## Preparación

1. Instalar o actualizar el entorno según el README y ejecutar las pruebas.
2. Abrir el panel y transmitir texto e imagen con la configuración de base.
3. Guardar un ensayo y localizar configuración, CSV, figuras y reconstrucción.
4. Comprobar la recuperación exacta sin ruido antes de interpretar el ruido.

Los puntos de partida son configuraciones para explorar, no recomendaciones
universales. Las comparaciones deben incluir sus costes completos.

## Misión 1: comprobar la cadena

Explicar el recorrido desde los bytes originales hasta el destino. Identificar
qué información necesita conocer el receptor y qué información sólo posee el
evaluador. Justificar relleno, terminación, retardos, pilotos, guardas y CRC.

Guardar una transmisión sin ruido con recuperación exacta y otra con daños
visibles. Distinguir error de bit, error de paquete, bloque no decodificable y
bloque rechazado por CRC. Un bloque gris o ? no es un dato reparado.

## Misión 2: elegir compresión y protección

Comparar sin compresión, Huffman, aritmética y LZ77 para texto y píxeles grises.
Usar al menos dos tamaños de bloque. Contar modelos y cabeceras, no sólo la
palabra comprimida. Investigar cómo un error residual afecta a la reconstrucción.

Comparar sin FEC, Hamming, SECDED y convolucional en condiciones declaradas.
Justificar cuándo interesa detectar un bloque malo y cuándo corregirlo. Explorar
el entrelazado y explicar qué cambia y qué no cambia al permutar los bits.

## Misión 3: modular, calibrar y ecualizar

Comparar BPSK, QPSK y 16-QAM a igual Es/N0 y ritmo de símbolos. Explicar por qué
transmitir más bits por símbolo no garantiza más información útil al destino.

Comparar decisión dura y blanda con convolucional. Identificar los pilotos
reservados para calibración y su coste. Las métricas gaussianas del receptor
blando son aproximadas cuando queda ISI; contrastar longitudes de ecualización
y presupuestos de entrenamiento distintos.

Contrastar estimación LS y regularizada, y al menos dos ecualizadores. Para
MMSE basado en el modelo estimado, justificar qué estimaciones necesita y cómo
afecta un modelo de canal demasiado corto. Separar error de entrenamiento y
calidad de recuperación de los datos.

## Misión 4: caracterizar un enlace desconocido

Comenzar con el oculto fijo. Elegir memoria del modelo, longitud del ecualizador,
retardo y pilotos a partir de observaciones. Después probar el canal extendido
o uno variable, manteniendo un registro de qué hipótesis dejan de funcionar.

Para un perfil público EPA/EVA, relacionar retardos y potencias con el periodo
de símbolo y los taps discretos. Explicar la diferencia entre el perfil publicado
y la adaptación del simulador. Los ocultos son ocultos por convenio: no se
evalúa inspeccionar su implementación.

## Misión 5: decidir cómo entregar la información

Comparar visualización de errores y entrega mediante CRC/ARQ. Probar límites
de 0, 1 y 3 retransmisiones y cambiar el coste del retorno. Relacionar pérdida
final, goodput y latencia. El receptor decide ACK/NACK sin consultar el original.

Investigar un caso en que más protección o retransmisiones no compense según
el objetivo elegido. El ruido y el reloj continúan entre intentos; no suponer
que los paquetes posteriores ven muestras idénticas entre estrategias.

## Objetivos y evaluación experimental

El panel permite fijar límites de error de paquete y latencia, y un mínimo de
goodput. Como ejercicio inicial se pueden usar error medio <=0.1, goodput >=0.1
bits originales/uso y latencia media <=10000 símbolos; después se ajustará la
exigencia al escenario elegido. Estos valores no constituyen una rúbrica.

Evaluar cada configuración final con al menos tres semillas. Elegir el diseño
con unas semillas y comprobarlo con otras, indicando la dispersión observada.
Cumplir los objetivos en esa muestra no garantiza el mismo resultado futuro.
Los errores codificados o de un mismo paquete pueden estar correlacionados:
no tratar todos los bits como ensayos Bernoulli independientes sin justificarlo.

## Informe

Entregar la configuración recomendada, los ensayos reproducibles y un informe con:

- Objetivos, fuentes, escenarios y supuestos.
- Hipótesis iniciales y alternativas comparadas.
- Tablas y figuras extraídas de los ensayos, con unidades y denominadores.
- Decisiones justificadas, una alternativa descartada y sus motivos.
- Comprobación con otras semillas y límites de las conclusiones.
- Uso realizado de IA y forma de comprobar sus aportaciones, si lo hubo.

Seleccionar evidencia que responda a las preguntas. Conservar configuración,
fuente, semillas y versiones para que otra persona pueda reproducirla.

## Presentación oral

Mostrar una transmisión y explicar una decisión de diseño que cambie su
resultado. Los tres integrantes deben poder responder sobre compresión, FEC,
estimación, ecualización y métricas. Cuestiones para la discusión:

- ¿Por qué una BER menor puede no mejorar el goodput?
- ¿Qué coste tiene reducir el tamaño del paquete o añadir pilotos?
- ¿Qué información se utiliza para calibrar el receptor blando?
- ¿Cómo se distingue un error detectado de uno no detectado?
- ¿Qué conclusión dejaría de ser válida si cambia el canal?
- ¿Cómo reproduciría otra persona el ensayo que apoya su recomendación?
