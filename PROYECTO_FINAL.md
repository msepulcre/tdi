# Diseño de un sistema de comunicaciones

## Arquitectura del sistema

![Diagrama de bloques del sistema y del retorno de confirmación](docs/cadena_proyecto_final.svg)

El transmisor divide la información en paquetes, aplica codificación de fuente,
forma las tramas, añade protección de canal y modula. El receptor estima y
ecualiza el canal, obtiene decisiones, aplica decodificación de canal, verifica
la integridad y reconstruye la fuente. La confirmación permite solicitar
retransmisiones cuando ese modo está activado.

Los originales se reservan al evaluador para calcular errores y exactitud;
no deciden el receptor ni completan los datos no entregados.

## Opciones de configuración

| Bloque | Decisiones disponibles |
|---|---|
| Fuente | Texto UTF-8, píxeles RGB o telemetría; tamaño de paquete y compresión |
| Codificación de fuente | Sin compresión, Huffman, aritmética o LZ77 y su ventana |
| Codificación de canal | Sin código corrector, Hamming, SECDED o convolucional; paridad, generadores, profundidad y decisión |
| Modulación y reordenación | BPSK/QPSK/16-QAM; filas de entrelazado |
| Canal | Escenario, coeficientes propios, desplazamiento, ruido y Es/N0; rejilla y Doppler en los perfiles que los utilizan |
| Receptor | Estimador, memoria, regularización, ecualizador, longitud, retardo y paso de adaptación |
| Entrenamiento | Número e intervalo de pilotos y reserva de calibración blanda |
| Entrega | Visualización o CRC/retransmisiones; límite de reintentos, duración de confirmación y espera |
| Experimento | Semilla, repeticiones y objetivos de evaluación |

La cabecera de 13 bytes y la comprobación CRC32 de 4 bytes son **fijas**.
El CRC detecta errores; el código corrector se selecciona de forma independiente.
Los modelos de compresión se generan automáticamente a partir del contenido
y del codificador. Sus bits atraviesan el canal y cuentan en el coste.
Las explicaciones de todos los parámetros se encuentran al final de este manual.

## Interfaz de usuario

Los comandos de inicio se ejecutan en una consola. Después se abre un navegador
y se introduce `http://127.0.0.1:8501/` en la barra de direcciones. La consola
mantiene el programa en ejecución y el navegador muestra la interfaz.

Seleccionar parámetros en **Configurar** y pulsar **Transmitir**. Cambiar controles
prepara el siguiente ensayo y conserva los resultados anteriores hasta ejecutar.
**Destino** muestra la reconstrucción; **Diagnóstico**, las medidas y gráficas;
**Ensayos** guarda, carga y compara simulaciones; **Evaluar** repite la última
configuración ejecutada con varias semillas. El signo **?** proporciona ayuda
local y **Guía** permite consultar o descargar este manual.

## Métricas de evaluación

La **tasa útil de transferencia G**, denominada goodput en los CSV, es el número
de bits originales de paquetes recuperados completamente dividido por los
períodos de símbolo consumidos en toda la transferencia. El panel la muestra
como **Bits útiles/uso**. No es directamente una tasa en bits por segundo.

Si un paquete de 100 bytes se recibe tras tres intentos, aporta 800 bits útiles
una sola vez, mientras que su duración incluye los tres intentos, sus respuestas
y esperas. Un paquete incorrecto o perdido no aporta bits al numerador de esta
métrica aunque contenga algunos bytes correctos. Pilotos y guardas consumen
tiempo además de los símbolos que representan datos.

Se interpreta junto con BER (errores de bit), PER (paquetes no recuperados
exactamente), latencia, pérdidas y error de entrenamiento. El apartado
Interpretación de métricas precisa sus denominadores. El ejemplo numérico al
final del manual deriva cada suma de datos, pilotos y guardas.

## Fuentes y compresión

- Texto UTF-8: bytes reales, incluidos caracteres acentuados. Una secuencia UTF-8
  dañada se representa con el carácter de sustitución del visor.
- Imagen: se carga PNG/JPEG/BMP y se transmiten los píxeles RGB uint8, tres bytes
  por píxel en orden R, G, B y filas consecutivas, no el contenedor del archivo.
  El ejemplo en color tiene 64 × 64 píxeles (12288 bytes). También se admiten
  matrices grises y se siguen cargando los ensayos antiguos de escala de grises.
- Telemetría de ejemplo: CSV completo de 96 registros, 1668 bytes, transmitido
  como texto. El simulador no interpreta sus columnas.
- Ejemplos integrados: fragmento inicial normalizado del Quijote e imagen sintética.
  Para el caso A, copiar el contenido completo de `quijote_prueba.txt` en el campo
  Texto a transmitir y seleccionar Texto; comprobar los 1424 bytes de la fuente.

El tamaño configurable es el número de bytes originales por paquete (8–1024).
Las cabeceras, modelos y redundancia pueden producir una trama mucho mayor.
Huffman y aritmética envían por bloque su alfabeto y frecuencias; LZ77 envía
literales y referencias, sin una segunda etapa de Huffman. Las longitudes reales
de todos estos datos cuentan en el rendimiento. Es posible que no compriman.

Un bloque que no se puede descomprimir se considera borrado: '?' en texto y gris
128 en imagen. En RGB, si falta cualquier componente de un píxel se muestran
sus tres componentes en gris. Se conserva su posición y longitud. `bytes_entregados.npy` y
`bloques_perdidos.png` distinguen esos marcadores de información recibida.
Un CRC incorrecto se registra, pero el modo de visualización intenta descomprimir
y mostrar los datos dañados si su estructura lo permite. Nunca se sustituye
información dañada por el original.

## Entrega fiable y retransmisiones

Hay dos modos, configurables tanto en el panel como en consola:

- **Visualizar errores** (predeterminado): un intento por paquete; se muestra lo
  que se puede descomprimir, aunque falle el CRC. No consume retorno ni espera.
- **Entrega con CRC y retransmisiones**: stop-and-wait ARQ. Se acepta un paquete
  sólo si su CRC y su estructura son válidos y el receptor no ha divergido. Si
  falla, se vuelve a enviar la misma trama completa, con entrenamiento nuevo.

`max_retransmissions=2` permite un primer envío y hasta dos retransmisiones: como
máximo tres intentos por paquete. Cero permite un solo intento con validación
CRC. Si se agota el límite, el destino conserva un borrado en esa posición,
incluso si el decodificador produjo bytes que el CRC rechazó.

El transmisor recibe **ACK/NACK ideal, sin errores ni pérdidas**. No se simula su
forma de onda ni un código de retorno; se reserva una duración configurable de
`feedback_symbols` periodos de símbolo por respuesta. `turnaround_symbols`
añade la espera de retorno/procesamiento. Ambos se cobran tras cada intento,
incluido el ACK final o el último NACK antes de abandonar. Se usa una escala
común de periodos de símbolo para el enlace directo y el retorno.

El reloj del canal avanza también durante el retorno y la espera. La memoria
del enlace directo evoluciona con el transmisor en silencio. Canal, ruido,
pilotos y pesos adaptativos no se reinician al retransmitir. Cada copia se
decodifica por separado; no hay combinación de señales entre intentos.

La aceptación y las decisiones de repetir **no consultan el original**. Éste
sólo está disponible al evaluador para calcular métricas. Un CRC válido no
demuestra exactitud absoluta: un error no detectado se aceptaría y el evaluador
lo registraría en `accepted_corrupt_packets`. El modo fiable con un límite de
intentos tampoco garantiza recuperar toda la fuente.

## Modulación y duración de transmisión

BPSK, QPSK y 16-QAM tienen energía media de constelación Es=1; QPSK y QAM usan
etiquetado Gray. Se fija Es/N0 y ritmo de símbolos, no Eb/N0 de la fuente.
El ruido complejo cumple E|w|²=N0, con N0/2 por componente. Para BPSK la componente
ortogonal también existe y no altera el decisor coherente ideal.

Los pilotos son QPSK conocidos de energía unitaria, también cuando los datos usan
BPSK. Las guardas son cero: consumen tiempo/usos pero no energía de señal. Se
cuentan todos los usos (datos, pilotos y guardas); los taps no se renormalizan en
función de lo recibido. El ruido permanece fijo al cambiar FEC o compresión.

Hamming añade relleno hasta bloques completos. Convolucional añade ceros hasta
permitir recuperar todos los bits útiles con la profundidad de decisión elegida;
se contabiliza ese relleno. El enlace permite decisión dura o blanda mediante LLR.
En modo blando se reserva un bloque de pilotos para ajustar ganancia compleja,
offset y potencia de ruido a la salida del ecualizador, con ventanas separadas
de las usadas para entrenarlo. El LLR usa probabilidades gaussianas de cada bit
de BPSK/QPSK/16-QAM; el descrambler invierte el signo cuando corresponde.
Con ISI residual se trata de una aproximación gaussiana calibrada, no de un
decodificador óptimo conjunto de canal y código.

La calibración consume parte del mismo presupuesto de pilotos. No usa datos
originales ni el residuo del propio ajuste como si fuera ruido independiente.
Una configuración sin pilotos suficientes se rechaza antes de transmitir.

SECDED amplía Hamming con paridad global: corrige un bit y detecta dos por palabra.
Una palabra con error doble detectado impide ACK en el modo fiable, además del CRC.
No se garantiza detección para tres o más errores. El entrelazado permuta los
bits codificados por bloques, sin añadir relleno transmitido, y se deshace antes
de FEC tanto para bits duros como para LLR. Una fila lo desactiva.

## Canales y receptores

Los escenarios actuales son **modelos didácticos equivalentes**, no una
implementación de un estándar vehicular o satelital ni un sistema de RF completo.

- Conocido sin memoria: usa el primer tap configurado.
- Conocido multitrayecto: usa todos los taps configurados.
- Oculto fijo: realización de tres taps reproducible con la semilla.
- Oculto lento: fases que varían con el reloj de símbolos.
- Oculto con salto: modificación de los taps a partir del uso 4096.
- EPA/EVA: perfiles publicados, fases aleatorias fijas y retardos redondeados.
- EVA móvil: añade Doppler por trayecto sobre el reloj físico de símbolos.
- Oculto extendido: realización de un perfil con parámetros internos ocultos.

EPA y EVA usan las tablas B.2-1 y B.2-2 del anexo B de
[3GPP TS 36.104](https://www.etsi.org/deliver/etsi_TS/136100_136199/136104/10.14.00_60/ts_136104v101400p.pdf).
Las tablas originales contienen 7 y 9 trayectos. Sus retardos se redondean al
múltiplo más cercano del periodo elegido (200–2000 ns). Varios trayectos pueden
contribuir al mismo tap y se suman como amplitudes complejas. Las potencias medias
se normalizan antes de generar las fases, sin renormalizar cada realización.
`canal.json` conserva el PDP, la rejilla y el error de cuantificación para los
escenarios públicos; no revela las realizaciones ocultas.

La variante móvil usa fases de trayectoria con frecuencias dentro del Doppler
máximo. No reproduce el espectro clásico completo de la especificación, ni
retardos fraccionarios, pulsos o adquisición RF. Es una **adaptación docente**,
no un simulador conforme a LTE ni una validación V2X. La referencia Wiener fija
no se ofrece en el canal móvil.

El reloj cuenta también pilotos y guardas. El estado del canal persiste entre
llamadas; las guardas separan los bloques para las memorias contempladas.
En ARQ también cuentan el retorno y la espera; el escenario variable sigue
evolucionando durante esos intervalos.
Los ocultos son **ocultos por convenio**, puesto que el código completo se entrega.
No se muestran los taps verdaderos en el panel o en los resultados del receptor.

Antes de cada fragmento de datos se envía un bloque de pilotos. El intervalo de
entrenamiento limita los símbolos de datos entre esos bloques. Se estima un FIR
de la longitud elegida junto a un offset complejo. Los pilotos son pseudoaleatorios
para permitir identificar varios taps; una secuencia alternante no bastaría.

Receptores:

- Calibrado sin ecualización: compensa ganancia y offset, ignorando los ecos.
- LS: ajusta un ecualizador FIR con los pilotos de cada entrenamiento.
- MMSE de canal estimado: diseña el FIR con los taps estimados y una potencia
  residual de modelado/ruido obtenida de pilotos. Puede usarse en los ocultos.
- LMS/NLMS: adaptan con pilotos y conservan pesos entre entrenamientos. Durante
  los datos se congelan; no utilizan sus etiquetas verdaderas.
- Wiener ideal: referencia que conoce el canal, disponible sólo en canales
  conocidos, con el modelo de símbolos blancos de media cero.

El estimador de canal puede ser LS o LS regularizado (ridge complejo). Ridge
penaliza los taps hacia cero y deja libre el offset; su parámetro controla el
compromiso entre sesgo y varianza. El residuo de ese ajuste es un proxy de
ruido/modelado, no una estimación insesgada garantizada. No se usa la potencia
verdadera de ruido para diseñar el MMSE de canal estimado. El receptor blando
calibra después su modelo efectivo con pilotos reservados.

El MSE mostrado es **de entrenamiento**: residuo tras ajustar LS o error anterior
a cada actualización LMS/NLMS. No es una estimación independiente del error de
generalización. Los taps estimados se exportan en `entrenamiento.csv`.

Se supone sincronización de símbolo y límites/longitud de trama conocidos. El
tipo y las dimensiones de la fuente se fijan en el escenario. Los metadatos de
compresión y las longitudes de bloque sí se transmiten por el canal. No se simulan adquisición de
trama, CFO, pulsos de conformación, retardos fraccionarios ni sincronización RF.

## Resultados y reproducción

Cada guardado crea una carpeta nueva bajo `resultados/proyecto_final/`:

| Archivo | Contenido |
|---|---|
| `configuracion.json` | Todos los parámetros de la ejecución |
| `canal.json` | Perfil público, referencia y discretización; aviso de ocultación en los ocultos |
| `fuente.json`, `fuente.bin` | Metadatos, dimensiones, SHA256 y fuente exacta |
| `metricas.json`, `metricas.csv` | Métricas globales y sus denominadores |
| `paquetes.csv` | Resultado final, intentos, coste total y latencia por paquete |
| `intentos.csv` | CRC, ACK/NACK, errores, reloj y coste de cada intento |
| `entrenamiento.csv` | Paquete/intento, coste, MSE y parámetros estimados por entrenamiento |
| `constelacion.csv` | Hasta 10000 muestras iniciales TX/RX/ecualizadas |
| `pilotos.csv` | Errores cuadrados de entrenamiento, sin suavizar |
| `*.png`, `*.pdf` | Figuras; el suavizado usa una media móvil de hasta 32 muestras |
| `original.txt`, `recibido.txt` o imágenes | Visualización de fuente y destino |
| `recibido.bin`, `bytes_entregados.npy` | Datos y máscara de bytes entregados al destino |
| `entrega.png`, `entrega.pdf` | Intentos por paquete y coste de datos/pilotos/guardas/retorno/espera |
| `codigo/`, `entorno.json` | Instantánea del código, hashes, commit y versiones |
| `experimento.json` | Estado completo, fecha, etiqueta y supuestos |

Las carpetas `.pendiente_*` identifican guardados interrumpidos y no aparecen
en el historial. No se sobrescriben ensayos. La descarga ZIP contiene lo mismo
que la carpeta local. La variable `TDI_RESULTS_DIR` permite cambiar el directorio
del historial antes de arrancar la app.

Desde la pestaña Ensayos se puede cargar fuente y configuración y retransmitir.
Para repetir desde consola:

```text
python -m experiments.proyecto_final --load-experiment CARPETA_DEL_ENSAYO --label repeticion
```

También se admite `--config archivo.json`, `--text archivo.txt`, `--image archivo.png`
y `--output carpeta`. `--config` acepta el JSON exportado o directamente los
campos de configuración. Fuera del GUI puede usarse la instantánea de `codigo/`
con las versiones indicadas en el ensayo para conservar el comportamiento antiguo.

Ejemplo de entrega con hasta tres retransmisiones por paquete:

```text
python -m experiments.proyecto_final --demo text --delivery-mode reliable --max-retransmissions 3 --feedback-symbols 16 --turnaround-symbols 32 --label arq
```

Los cuatro argumentos de entrega sobrescriben únicamente esos campos si se
proporcionan junto con un experimento cargado o un JSON. Las exportaciones nuevas
usan esquema 3. Se siguen cargando los ensayos de esquemas 1 y 2: los campos ausentes
se completan con el modo de visualización y sus valores predeterminados.
Para reproducir exactamente una versión antigua, usar su instantánea de código.

Para un ejemplo comparativo reproducible con tres semillas:

```text
python -m experiments.comparar_entrega --trials 3 --esn0-db 7 --demo text
```

Guarda los ensayos individuales en el historial y un resumen CSV/PNG/PDF bajo
`resultados/proyecto_final/comparaciones/`. Compara visualización y ARQ con 0,
1 y 3 retransmisiones. Utiliza un enlace plano, QPSK y Hamming. Las medias son
descriptivas; deben repetirse en otros canales y condiciones antes de generalizar.

## Panel compacto y evaluación de objetivos

El panel distribuye el trabajo en pestañas. Los parámetros se organizan por
fuente, transmisor, canal, receptor y entrega; sólo se muestra una gráfica a la
vez. Los datos extensos permanecen en tablas acotadas y descargas, sin recortes.
Los puntos de partida son configuraciones válidas para explorar, no soluciones
óptimas. Se conserva la última transmisión al modificar controles o aplicar un
punto de partida; sólo **Transmitir** cambia los resultados.

Cada campo y métrica incluye un signo **?** junto a su etiqueta. Al pasar el
puntero o activar el icono se muestra una ayuda breve: significado, unidades,
coste y cuándo actúa el parámetro. En **Guía** se consulta el manual HTML completo
en el propio panel o se descarga para abrirlo sin conexión. La copia local es
`docs/manual_proyecto_final.html`; se regenera con
`python -m experiments.generar_manual` a partir de este documento y las ayudas.

En **Evaluar** se utiliza la configuración realmente ejecutada y la misma fuente,
con 3–20 semillas consecutivas. Cada ejecución se guarda íntegra. El resumen
compara medias observadas de error de paquete, goodput y latencia con objetivos
elegidos, y presenta la dispersión entre semillas. No certifica probabilidades
de error ni garantiza generalización. La compresión puede hacer que los bits
**originales** útiles por uso superen los bits por símbolo de la modulación.

```text
python -m experiments.evaluar_diseno CARPETA_DEL_ENSAYO --trials 3 --packet-error-max 0.1 --goodput-min 0.1 --latency-max 10000
```

Los resúmenes se conservan en `resultados/proyecto_final/evaluaciones/`, con
`evaluacion.json` y `ensayos.csv`. En el GUI pueden descargarse sus recuentos.

## Interpretación de métricas

- BER antes/después de FEC: bits incorrectos y total comparado en el evaluador,
  acumulados sobre **todos los intentos**, incluidos los fallidos.
- Error de paquete: bloque original no entregado exactamente al acabar. Leer
  junto con `first_attempt_packet_error_rate`, que mide el resultado inicial.
- Goodput: bits originales de bloques exactamente recuperados / usos totales.
- Ratio neto de fuente: bits de trama **del primer envío**, incluidos modelos,
  cabeceras y CRC, divididos por bits originales; mayor que uno es expansión.
  No cambia por repetir. `wire_bits_including_metadata` sí acumula los reenvíos.
- BER de fuente y MSE de imagen condicionados a datos entregados: leerlos
  junto con la tasa de borrados para evitar el sesgo de ignorar bloques perdidos.
  En RGB, el MSE promedia los errores cuadrados de R/G/B sólo en píxeles cuyos
  tres bytes se entregaron. `delivered_pixels` indica su denominador.
  La figura de diferencia muestra la media de diferencias absolutas entre
  componentes; incluye los marcadores de borrado y no mide calidad perceptual.
- Reconstrucción exacta: exige todos los bytes correctos y ningún borrado.
- Retransmisiones: intentos totales menos número de paquetes originales.
- Latencia por paquete: periodos de símbolo desde su primer envío hasta que se
  recibe el ACK final o se abandona. Incluye pilotos, guardas, todos los intentos,
  respuestas y esperas. No modela colas de otros flujos.

En modo fiable, la contabilidad cumple:

`channel_uses = forward_channel_uses + feedback_channel_uses + turnaround_channel_uses`.

El enlace directo incluye datos, pilotos y guardas de todos los intentos. El
goodput divide por ese total completo y cuenta cada bloque útil sólo una vez.
`paquetes.csv` agrega errores/costes de sus intentos, pero conserva un único
resultado final. `intentos.csv` permite inspeccionar cada NACK y su reenvío.

Por compatibilidad se conservan `bytes_decodificables.npy`,
`source_ber_on_decodable_blocks` e `image_mse_on_decodable_pixels`. Son alias de
la máscara/métricas de **entrega**; en ARQ un bloque decodificable pero rechazado
por CRC no forma parte del denominador. Los nombres nuevos son
`source_ber_on_delivered_blocks` e `image_mse_on_delivered_pixels`.

Cero errores observados no demuestra probabilidad de error nula. Los CSV conservan
los recuentos para justificar la muestra y repetir con otras semillas.

## Casos de estudio y evaluación experimental

El guion establece tres casos: transmisión de mensajes por un enlace satelital,
imágenes de inspección en un canal desconocido y telemetría con retorno retardado.
Las especificaciones se indican en el guion y se resumen en
`GUIA_ALUMNADO_PROYECTO.md`. Se emplean modelos equivalentes de banda base.

Se comparan configuraciones completas mediante controles de parámetros,
análisis de la aportación de un bloque y dimensionado. Como mínimo se estudian
8, 10 y 8 configuraciones distintas en A, B y C. Se utilizan semillas reservadas
para validar el diseño seleccionado. Las fuentes comunes se conservan en
`datos/proyecto_final/`; **Telemetría de ejemplo** carga la tabla CSV completa.

## Ejemplo de duración y tasa útil

Se transmite `quijote_prueba.txt`, de 1424 bytes: 11 paquetes de 128 bytes y uno
de 16, porque 1424 = 11 × 128 + 16. Se usa sin compresión, Hamming (7,4),
QPSK, canal plano h=1, desplazamiento cero, ruido desactivado, modelo de un tap,
LS M=7, D=0, 160 pilotos e intervalo 256; entrega Visualizar y semilla 101.

Cada paquete completo añade 13 bytes de cabecera y 4 de CRC: 128 + 13 + 4 = 145
bytes, es decir, 1160 bits. Hamming forma 1160 / 4 = 290 palabras de 7 bits:
2030 bits codificados. QPSK necesita 2030 / 2 = 1015 símbolos por paquete completo.

El paquete final tiene 16 + 13 + 4 = 33 bytes, 264 bits. Hamming produce
(264 / 4) × 7 = 462 bits codificados y QPSK 462 / 2 = 231 símbolos.
Por eso el número total de símbolos de las tramas es 11 × 1015 + 231 = 11396.
No se requiere relleno adicional en esas divisiones.

Cada trama completa de 1015 símbolos se divide en fragmentos de 256, 256, 256
y 247, con entrenamiento antes de cada fragmento. La final de 231 utiliza un
fragmento. Hay 11 × 4 + 1 = 45 entrenamientos, cada uno con 160 pilotos y dos
guardas de 16 períodos.

| Componente | Cálculo | Períodos de símbolo |
|---|---|---|
| Símbolos de las tramas | 11 × 1015 + 231 | 11396 |
| Símbolos de entrenamiento | 45 × 160 | 7200 |
| Guardas | 45 × (16 + 16) | 1440 |
| Confirmación y espera | Modo Visualizar | 0 |
| Duración total | 11396 + 7200 + 1440 | 20036 |

Se recuperan 1424 × 8 = 11392 bits originales. La tasa útil es
G = 11392 / 20036 = 0.56858 bits originales por período de símbolo.
La latencia media es 20036 / 12 = 1669.67 períodos por paquete; la duración
completa es 20036 períodos. Las sumas están en paquetes.csv y entrenamiento.csv.
