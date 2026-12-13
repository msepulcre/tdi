# Diseño de un sistema de comunicaciones

## Arquitectura de transmisión y recepción
La figura 1 presenta el recorrido de la información desde la fuente hasta el destino. El transmisor se organiza de arriba abajo en la columna izquierda; el canal conecta con el receptor, que se recorre de abajo arriba en la derecha. Se destacan las funciones de codificación y decodificación de fuente y canal, estimación y ecualización. Las etiquetas de las flechas identifican las representaciones que se intercambian entre las etapas principales. Las flechas discontinuas transportan información de ajuste o control.

### Transmisor.
La fuente de información (T1) convierte el texto, los píxeles de una imagen o la telemetría en una secuencia de fuente, es decir, una cadena de bytes. La paquetización (T2) la divide, manteniendo su orden, en paquetes de fuente P_i de hasta un número configurable de bytes; el último puede ser más corto. La codificación de fuente (T3) se aplica de forma independiente a cada paquete y produce su contenido comprimido C_i.

Algunos codificadores necesitan además **información auxiliar para la decodificación**, que se denota A_i. Son los datos que permiten al receptor interpretar el código de compresión utilizado en ese paquete. En Huffman, esta implementación transmite los símbolos y sus frecuencias, a partir de los cuales el receptor reconstruye el código o diccionario de palabras binarias. En codificación aritmética, las frecuencias permiten reproducir los intervalos de decodificación. LZ77 incluye literales y referencias dentro del contenido comprimido y reconstruye su diccionario al decodificar; no necesita una tabla adicional transmitida por separado. La información auxiliar A_i puede, por tanto, estar vacía y su longitud cuenta en el coste de transmisión.

La inserción de cabecera (T4) reúne la identificación del codificador, las longitudes necesarias, la información auxiliar y el contenido comprimido en un cuerpo de trama. T5 añade el control de integridad para que el receptor pueda detectar alteraciones del conjunto. Así se obtiene una trama F_i por paquete de fuente. En el modo con retransmisiones, la trama permanece pendiente hasta que el receptor confirma su aceptación o se agotan los intentos permitidos.

La codificación de canal (T6) transforma los bits de la trama en bits protegidos. En los códigos por bloques, se forman palabras de código y se completa la última si es necesario. El entrelazado (T7) cambia el orden de los bits y la aleatorización (T8) aplica una secuencia reversible; ninguna de estas dos operaciones añade redundancia. La modulación (T9) convierte los bits en símbolos de datos s_i. T10 divide esta secuencia en fragmentos de transmisión, también llamados segmentos de símbolos, para limitar la separación entre entrenamientos. T11 incorpora pilotos conocidos y guardas a cada fragmento. Los fragmentos pertenecen a la misma trama: no se vuelven a comprimir ni reciben nuevas cabeceras o comprobaciones de integridad.

### Receptor.
El canal transforma los símbolos transmitidos en observaciones complejas recibidas. R1 identifica las posiciones de pilotos y datos. La estimación del canal (R12) utiliza los pilotos recibidos y sus valores conocidos para obtener los coeficientes del canal y el desplazamiento aditivo. La ecualización (R2) utiliza el entrenamiento para ajustar un filtro y recuperar estimaciones de los símbolos de datos, compensando las distorsiones del canal. La estimación entrega parámetros al receptor; las muestras de datos siguen la conexión directa hacia el ecualizador.

La demodulación (R3) produce bits decididos o valores de confianza (LLR). En este último caso, R13 calibra la ganancia y la perturbación efectiva utilizando pilotos ecualizados reservados para esa función. R4 deshace la aleatorización y R5 restituye el orden de los bits anterior al entrelazado. La decodificación de canal (R6) procesa la secuencia completa correspondiente a la trama, intenta corregir sus errores y devuelve los bits estimados de F_i. No se decodifica cada fragmento como si fuera una trama independiente.

R7 comprueba la integridad de la trama recibida. R8 interpreta su cabecera y separa el contenido comprimido C_i y la información auxiliar A_i, junto con sus longitudes. La decodificación de fuente (R9) reconstruye el paquete de fuente utilizando esos datos. R10 sitúa cada paquete reconstruido en su posición dentro de la secuencia de fuente, conservando los huecos de los paquetes no entregados. Finalmente, R11 representa la secuencia reconstruida como texto, imagen o telemetría e identifica las pérdidas mediante su máscara de entrega.

El control de entrega recibe el resultado de integridad y comprueba también la validez de la cabecera, la decodificación de fuente y el estado del receptor. Si procede repetir, solicita la misma trama pendiente, representada junto a la salida de T5. En la implementación se conservan también sus símbolos modulados: reutilizarlos evita recalcular las etapas anteriores y la ejecución continúa en T10 con nuevos pilotos. Se repite la trama completa, no sólo el fragmento que haya fallado. La comparación con la fuente original se reserva al evaluador y no decide la confirmación.

![Arquitectura del enlace: representaciones de datos y control de la trama pendiente](docs/cadena_proyecto_final.svg)

El simulador supone conocidos el ritmo de símbolo, los límites y longitudes de las transmisiones y la posición de cada paquete. El tipo y las dimensiones de la fuente se fijan en el escenario; no forman parte de la cabecera. La cabecera, la información auxiliar de compresión, el contenido comprimido y su control de integridad sí atraviesan el canal.

### Unidades de información.
Las representaciones introducidas al recorrer la arquitectura se resumen en la tabla siguiente. La secuencia de fuente, el paquete de fuente, el contenido comprimido, la trama, la palabra de código y el fragmento de transmisión designan unidades distintas, con longitudes que cambian a lo largo del enlace.

| Unidad | Significado |
|---|---|
| Secuencia de fuente | Cadena ordenada de N bytes que representa el texto, los píxeles o la telemetría completos. |
| Paquete de fuente | Porción consecutiva de la secuencia original, de hasta B bytes. Se denota P_i. El último puede contener menos de B bytes. |
| Contenido comprimido | Representación C_i de un único paquete P_i, acompañada por la información auxiliar de decodificación A_i cuando se necesita. Su longitud puede ser mayor que la original. |
| Trama | Secuencia F_i formada por cabecera, información auxiliar de compresión, contenido comprimido y control de integridad. Hay una trama por paquete de fuente. |
| Palabra de código | Unidad sobre la que opera el código corrector. Una trama puede contener muchas palabras de código; una palabra no es un paquete. |
| Fragmento de transmisión | Parte de los símbolos de datos de una trama. Se transmite con sus propios pilotos y guardas. Una trama puede requerir varios fragmentos. |

En el diagrama, **bloque** designa una función del sistema. Para las unidades de datos se utilizarán los términos de la tabla. Un bloque de entrenamiento es un conjunto de pilotos, mientras que el campo `source_block_bytes` de las configuraciones indica el tamaño del paquete de fuente.

La figura 2 representa estas transformaciones siguiendo el primer paquete del texto de 1424 bytes, con paquetes de hasta 128 bytes. Se utiliza Huffman para mostrar tanto el contenido comprimido como la información auxiliar que debe acompañarlo. Sus longitudes se han obtenido con el codificador proporcionado: 525 bits de contenido, almacenados en 66 bytes, y 75 bytes de información auxiliar para reconstruir el diccionario. Con cabecera y CRC se forma una trama de 158 bytes. Hamming (7,4) y QPSK producen después 1106 símbolos de datos, que se dividen en cinco fragmentos.

Cada paquete de fuente origina su propia trama; los fragmentos de una misma trama no incorporan nuevas cabeceras ni CRC. En el último nivel de la figura sólo se desarrolla el primer fragmento, con sus pilotos y guardas. Las barras tienen escalas independientes entre niveles; las cifras indican las longitudes reales. El anexo desarrolla otro ejemplo, sin compresión, para comprobar el balance completo de duración.

![Transformación de bytes de fuente en paquetes, tramas, palabras de código y fragmentos](docs/unidades_proyecto_final.svg)

## Parámetros de diseño y opciones de configuración
Cada apartado describe una función del diagrama, su entrada, su salida y las decisiones disponibles. Los valores se seleccionan en Configuración del sistema. Los casos fijan parte de ellos. Los bloques inversos utilizan las elecciones correspondientes del transmisor y los elementos de formato fijo no tienen un control independiente.

### Fuente de información (T1)
La entrada es un texto, una imagen o una tabla de telemetría. La salida es una **cadena de bytes**, todavía sin dividir en paquetes. El texto y el CSV se representan en UTF-8. Una imagen se convierte en píxeles RGB de un byte por componente, en orden R, G, B y por filas; se transmiten sus píxeles, no el contenedor PNG o JPEG. El tipo y las dimensiones de la fuente se conservan para representarla en el destino.

Se puede seleccionar Texto, Imagen de ejemplo, Telemetría de ejemplo, Cargar imagen o la fuente de un ensayo cargado. Para el caso A, abrid `quijote_prueba.txt`, copiad su contenido completo en **Texto a transmitir** y seleccionad Texto. Comprobad los 1424 bytes. En B, Imagen de ejemplo reproduce la carta RGB proporcionada; en C, Telemetría de ejemplo carga los 1668 bytes del CSV. Las fuentes impuestas en cada caso deben conservarse.

### Paquetización (T2)
La entrada es la secuencia completa de N bytes. La salida es una **colección ordenada de paquetes** P_0,…,P_(K−1), con K=ceil(N/B). Cada paquete contiene B bytes originales, salvo el último cuando queda un resto. Por ejemplo, 1424 bytes y B=128 producen once paquetes de 128 bytes y uno de 16.

El diseñador elige **Bytes originales por paquete**, entre 8 y 1024. Esta decisión se aplica antes de comprimir: una imagen puede quedar dividida en medio de un píxel. No determina directamente el número de bits protegidos ni de símbolos transmitidos. El procesamiento posterior se aplica por separado a cada paquete, conservando su orden.

### Codificación de fuente (T3)
La entrada es un paquete original P_i. La salida es su representación comprimida C_i, su longitud útil en bits y, cuando corresponde, información auxiliar A_i que permitirá decodificarla. La operación se aplica **independientemente a cada paquete**, no al archivo completo ni a una lista concatenada. La tabla siguiente resume las elecciones disponibles.

Huffman y aritmética producen secuencias de bits que se almacenan en bytes, completando el último cuando es necesario. Se conserva la longitud útil para retirar ese relleno. La información auxiliar contiene los símbolos presentes y sus frecuencias. LZ77 produce literales y referencias, sin una tabla adicional de frecuencias. La información auxiliar y los rellenos se contabilizan; comprimir no garantiza reducir la longitud total.

| Parámetro | Opciones y significado |
|---|---|
| Algoritmo | Sin compresión, Huffman, aritmética o LZ77. Sin compresión, el contenido coincide con el paquete original y no hay información auxiliar adicional. |
| Ventana LZ77 | Entre 1 y 65535 bytes de distancia máxima de búsqueda dentro del paquete. Sólo actúa con LZ77; no se conserva diccionario entre paquetes. |

### Inserción de cabecera (T4)
La entrada es el contenido C_i, su información auxiliar A_i y las longitudes necesarias para interpretarlos. La salida es un **cuerpo de trama en bytes**, formado en este orden por cabecera, información auxiliar y contenido. Este bloque reúne los campos; no comprime ni añade capacidad de corrección.

La cabecera tiene **13 bytes y formato fijo**: identificador de formato, codificador de fuente utilizado, longitud original del paquete, longitud de la información auxiliar en bytes y longitud útil del contenido en bits. La información auxiliar puede tener longitud cero. No contiene un número de secuencia ni las dimensiones de la imagen. El panel no permite editar sus campos ni su longitud.

### Adición del control de integridad (T5)
La entrada es el cuerpo de trama. La salida es la **trama completa** F_i: se calcula CRC32 sobre todos los bytes del cuerpo y se añaden sus cuatro bytes al final. Por tanto,
`F_i = cabecera | A_i | C_i | CRC32`,
donde | indica concatenación. El cálculo incluye también la cabecera y la información auxiliar; el CRC permite detectar errores en esos campos, pero no corregirlos. Su algoritmo y sus 4 bytes son fijos y se mantienen al cambiar el código corrector de canal.

### Codificación de canal (T6)
La entrada son los bits que representan los bytes de una trama completa, incluido el CRC. La salida es una secuencia de **bits codificados para esa trama**. Con un código por bloques, la trama se divide en las palabras que requiera el código, añadiendo relleno al final. Con un código convolucional se procesa su secuencia de bits y se añaden los bits de terminación necesarios. El estado se inicia para cada trama; no se codifican varios paquetes como una única secuencia continua. La tabla siguiente resume los parámetros del codificador.

| Parámetro | Opciones y significado |
|---|---|
| Código | Hamming, Reed–Solomon y convolucional. Sin código corrector sirve como referencia. |
| Paridad Hamming | Entero r entre 2 y 8: n=2^r-1 y k=n-r. SECDED añade paridad global. Sólo actúa con Hamming o SECDED. |
| Paridad Reed–Solomon | Entre 2 y 64 bytes por palabra sobre GF(256). Corrige hasta la mitad redondeada hacia abajo de bytes erróneos por palabra. |
| Generadores | Dos polinomios binarios de igual longitud, entre 2 y 10 coeficientes. Determinan el código convolucional y su memoria; sus propiedades deben justificarse. |

Reed–Solomon toma hasta 255 − r bytes por palabra y añade r bytes de paridad. La última palabra puede ser más corta. El CRC comprueba la trama recuperada. Se pueden repetir ensayos antiguos con SECDED cargando su configuración.

### Entrelazado (T7)
La entrada son los bits codificados de una trama. La salida contiene **los mismos bits en otro orden**, sin aumentar su número. La permutación se aplica por trama y se invierte antes de decodificar el código de canal.

El diseñador elige entre 1 y 64 filas. Una fila desactiva el entrelazado. Su objetivo es repartir errores próximos entre distintas palabras de código; no añade redundancia ni corrige errores por sí mismo.

### Aleatorización (T8)
La entrada son los bits entrelazados. La salida tiene igual longitud y resulta de aplicar una operación XOR con una secuencia binaria compartida. Así se evitan patrones de bits muy sesgados antes de modular. No cifra, comprime ni protege contra errores.

No tiene un control independiente en el panel. La secuencia queda determinada por la semilla y el índice de paquete y se mantiene al repetir la misma trama. En recepción se invierte antes de deshacer el entrelazado.

### Modulación (T9)
La entrada es la secuencia binaria aleatorizada de una trama. La salida es una **secuencia de símbolos complejos de datos** s_i. Si el número de bits no completa el último grupo de modulación, se añade relleno y se registra su longitud para retirarlo en recepción. Aquí todavía no se insertan pilotos ni guardas.

La tabla siguiente resume las modulaciones. Todas tienen energía media de símbolo E_s=1. Se comparan a igual E_s/N_0; cambiar la modulación cambia la duración y la energía total necesarias para transportar la misma fuente.

| Parámetro | Opciones y significado |
|---|---|
| BPSK | Un bit por símbolo; dos puntos de constelación. |
| QPSK | Dos bits por símbolo; cuatro puntos, con etiquetado Gray. |
| 16-QAM | Cuatro bits por símbolo; dieciséis puntos, con etiquetado Gray. |

### Fragmentación de símbolos (T10)
La entrada es s_i, con todos los símbolos de datos de una trama. La salida es una colección ordenada de fragmentos s_(i,0),s_(i,1),…, con un máximo de L símbolos cada uno. El último puede ser menor. Esta división **no crea nuevos paquetes de fuente ni nuevas cabeceras, CRC o palabras de código**.

El diseñador fija el **Máximo de símbolos de datos entre entrenamientos**, entre 8 y 65536. Una trama de 1015 símbolos y L=256 produce fragmentos de 256, 256, 256 y 247 símbolos. La codificación de canal abarca la trama completa y no se reinicia al pasar de un fragmento al siguiente.

### Inserción de pilotos y guardas (T11)
La entrada es un fragmento de símbolos de datos. La salida es el vector complejo que se aplica al canal, en el orden **guarda inicial, pilotos, datos y guarda final**. La tabla siguiente distingue las cantidades elegidas de las calculadas automáticamente. Los pilotos son símbolos QPSK conocidos de energía unitaria, también cuando los datos usan otra modulación. Las guardas contienen ceros.

Los pilotos de calibración blanda son una parte del presupuesto total de pilotos; no se suman a él. El programa comprueba que queden suficientes observaciones para ajustar y calibrar. Cada retransmisión genera pilotos nuevos.

| Parámetro | Opciones y significado |
|---|---|
| Pilotos por entrenamiento | Entre 8 y 4096 símbolos antes de cada fragmento. Incluyen la reserva de calibración cuando hay decisión blanda. |
| Reserva de calibración | Entre 8 y 512 pilotos dentro del total, sólo para decisión blanda. Se utiliza en R13. |
| Longitud de guarda | Automática: g=max(16,M+Lh+D) períodos en cada extremo. M es la longitud del ecualizador, Lh la memoria estimada y D el retardo. No se selecciona directamente. |

### Canal de comunicaciones
La entrada es el vector de símbolos transmitidos, incluidos pilotos y guardas. La salida es un **vector de observaciones complejas** de la misma longitud, afectado por el modelo de canal y el ruido seleccionado. Los escenarios con memoria conservan su estado entre fragmentos e intentos. La tabla siguiente resume las condiciones configurables; cada caso impone parte de ellas.

| Parámetro | Opciones y significado |
|---|---|
| Modelo | Conocido plano o multitrayecto; oculto fijo, lento, con salto o extendido; EPA, EVA o EVA móvil. |
| Coeficientes propios | Entre 1 y 16 coeficientes complejos como pares [I,Q]. El plano usa el primero. Perfiles y ocultos ignoran esta lista. |
| Desplazamiento | Valor complejo aditivo [I,Q]. Se estima a partir de pilotos; no representa un error de frecuencia de portadora. |
| Ruido y E_s/N_0 | Ruido activable; relación entre -20 y 80 dB en el panel, definida antes del canal, no una SNR medida tras él. |
| Período en perfiles | Entre 200 y 2000 ns para discretizar retardos de perfiles y su reloj físico. No cambia la dinámica del oculto lento o con salto. |
| Doppler máximo | Entre 0 y 1000 Hz, sólo en EVA móvil. Controla las frecuencias aproximadas de variación de trayectos. |

### Separación de entrenamiento y datos (R1)
La entrada son las observaciones complejas recibidas de un fragmento. La salida identifica qué posiciones pertenecen a guardas, pilotos y datos, conservando las muestras de contexto necesarias para filtrar con memoria. Los pilotos recibidos y sus valores transmitidos conocidos alimentan el ajuste del receptor; las posiciones de datos se utilizan después para recuperar la información.

No hay un control de adquisición o sincronización: sus límites se suponen conocidos. Este bloque **no elimina físicamente todo el contexto antes de ecualizar**, pues las ventanas del filtro pueden incluir muestras de las regiones adyacentes.

### Estimación del canal (R12)
Las entradas son las muestras de entrenamiento recibidas y los pilotos transmitidos conocidos. Las salidas son los coeficientes estimados del canal, un desplazamiento aditivo estimado y la potencia residual del ajuste. Son **parámetros del receptor**, no una nueva secuencia de datos. Por eso R12 aparece como una rama auxiliar del diagrama, separada de la ecualización. La tabla siguiente resume sus opciones.

| Parámetro | Opciones y significado |
|---|---|
| Estimador | Mínimos cuadrados (LS), MAP con previa gaussiana (LS regularizado) o Kalman. |
| Memoria del modelo | Entre 1 y 16 coeficientes estimados. Es el número de coeficientes, no el orden del filtro ni la longitud del ecualizador. |
| Peso MAP λ | Entre 0 y 10000. Cociente entre la varianza del ruido y la varianza previa común de los taps. El desplazamiento se ajusta libremente. Con λ = 0 se recupera LS. |
| Variación de Kalman | Q/R, entre 0 y 1 por período de símbolo. |

Kalman conserva la estimación y su incertidumbre entre entrenamientos. Arranca con LS, predice los taps como un paseo aleatorio y corrige con pilotos. El desplazamiento se supone constante. Q/R = 0 supone taps fijos. Aumentarlo da más peso a los pilotos recientes.

### Ecualización (R2)
La entrada principal son las observaciones complejas; la salida es una estimación compleja de cada símbolo de datos. El ecualizador utiliza pilotos para ajustar sus pesos. Además recibe el desplazamiento estimado por R12 y, en los métodos que lo requieren, el modelo de canal y su potencia residual. LS ajusta sus pesos directamente con pilotos; no construye su filtro a partir de los coeficientes estimados del canal.

La tabla siguiente resume las elecciones. LMS y NLMS conservan los pesos entre entrenamientos. Durante los datos se puede mantener el filtro fijo o adaptarlo mediante decisiones. El retardo de decisión determina la alineación de los símbolos recuperados.

| Parámetro | Opciones y significado |
|---|---|
| Método | Directo sin cancelación de ecos, LS, ZF estimado, MMSE estimado, LMS o NLMS. Wiener ideal sólo es una referencia para canales públicos fijos y no puede resolver ocultos. |
| Longitud | Entre 1 y 64 coeficientes M. |
| Retardo | Entero D con 0≤ D<M; afecta a la alineación y a las guardas. |
| Paso | Entre 0.00001 y 1.99 en la interfaz. Actúa en LMS o NLMS; no garantiza estabilidad por estar admitido en el panel. |
| Seguimiento durante datos | Con LMS o NLMS y decisión dura. Actualiza con los símbolos decididos después de ecualizar. |

ZF aproxima una respuesta de impulso usando el canal estimado y el retardo elegido. Puede amplificar el ruido. Los errores de decisión pueden desplazar el filtro si se activa el seguimiento durante datos.

### Calibración para decisión blanda (R13)
Las entradas son pilotos ecualizados reservados y sus valores conocidos. Las salidas son una ganancia compleja, un desplazamiento y una potencia efectiva de perturbación para calcular las LLR. Se emplean observaciones separadas de las usadas para ajustar el ecualizador; no se consultan los datos originales.

Sólo actúa con decisión blanda. Su reserva de pilotos se fija en T11 y se descuenta del total disponible. No debe confundirse la potencia de calibración con el residuo del propio ajuste del canal; con interferencia residual, el modelo gaussiano de las LLR es aproximado.

### Demodulación (R3)
La entrada son los símbolos complejos ecualizados, más los parámetros de R13 cuando corresponde. La salida son **bits decididos** en modo duro o **razones logarítmicas de probabilidades (LLR)** en modo blando. Se concatenan las salidas de los fragmentos de una misma trama y se retira el relleno de modulación registrado por el simulador.

La constelación debe coincidir con la seleccionada en T9. El control Decisión de Viterbi elige dura o blanda; la opción blanda sólo se admite con código convolucional. Aunque el nombre del campo menciona Viterbi, esa elección determina también la salida que debe producir este bloque. La decisión final del código se realiza en R6.

### Desaleatorización (R4)
La entrada son los bits o LLR de una trama en el orden de transmisión. La salida invierte la secuencia compartida de T8, conservando longitud y orden. En modo duro se utiliza XOR; en modo blando se cambia el signo de las LLR en las posiciones correspondientes. No tiene un parámetro independiente.

### Desentrelazado (R5)
La entrada son los bits o LLR desaleatorizados. La salida restituye el orden de los bits codificados anterior a T7. Utiliza la misma permutación y número de filas del transmisor. No vuelve a tomar decisiones ni añade bits; prepara la secuencia completa para la decodificación de canal.

### Decodificación de canal (R6)
La entrada son los bits o LLR en el orden del código. La salida son los bits estimados de la trama original, una vez retirados el relleno y la terminación. Se agrupan en bytes para la verificación posterior. Con Reed–Solomon, un fallo detectado por el decodificador impide el ACK incluso si los bytes sistemáticos conservan un CRC válido.

El decodificador corresponde al código, paridad y generadores de T6. Para Viterbi se elige una **profundidad entre 1 y 128 pasos del trellis**. Esta opción afecta también a la terminación añadida por el codificador para recuperar los últimos bits. Decisión dura o blanda se fija en R3. No se reinicia la decodificación por cada fragmento de entrenamiento.

### Verificación de integridad (R7)
La entrada son los bytes estimados de una trama, incluido su CRC. Se calcula de nuevo CRC32 sobre el cuerpo recibido y se compara con el valor final. La salida contiene el **cuerpo recibido y el resultado de la comprobación**; el contenido no se corrige con esta operación. Si la trama es demasiado corta, la comprobación falla.

No hay un umbral de CRC configurable. Este resultado se envía al control de entrega. En Visualizar errores se permite intentar la interpretación y descompresión aunque falle el CRC. En entrega con retransmisiones, un CRC incorrecto impide aceptar el paquete. Un CRC válido tampoco demuestra exactitud absoluta: un error no detectado sólo se reconocería al comparar con la fuente en el evaluador.

### Lectura de cabecera (R8)
La entrada es el cuerpo recibido. La salida separa el identificador de codificador, la información auxiliar de compresión y el contenido comprimido, junto con sus longitudes. Se comprueban el identificador de formato, los límites y la coherencia de las longitudes. Una cabecera inválida impide interpretar el paquete aunque el CRC resultase válido.

No hay una elección independiente: utiliza el formato fijo de T4. La longitud útil en bits permite retirar el relleno con el que se almacenó el contenido comprimido en bytes.

### Decodificación de fuente (R9)
La entrada es el contenido comprimido de **un único paquete**, su información auxiliar y las longitudes leídas de la cabecera. La salida es el paquete de bytes reconstruido, o una indicación de que no se ha podido decodificar. La longitud debe coincidir con la longitud original esperada del paquete.

El algoritmo se obtiene de la cabecera; no se elige un segundo compresor independiente en el receptor. El bloque no puede consultar los bytes originales para corregir contenido dañado. Si la estructura permite descomprimirlo, el modo Visualizar errores puede mostrar un paquete incorrecto; si no lo permite, se marca como no entregado.

### Reensamblado (R10)
Las entradas son los paquetes que el modo de entrega permite presentar y sus posiciones, conocidas por el simulador. La salida es una **secuencia reconstruida de la misma longitud que la fuente**, acompañada por una máscara de bytes entregados. Se conservan las posiciones de paquetes ausentes; no se eliminan huecos ni se desplaza el contenido posterior.

No tiene un parámetro independiente. En entrega fiable sólo se incorporan paquetes aceptados; al agotarse los intentos, se conserva su pérdida. Los marcadores de visualización se aplican después y no sustituyen a una máscara de entrega.

### Destino de información (R11)
Las entradas son la secuencia reconstruida, la máscara de entrega y el tipo y dimensiones de fuente conocidos en el escenario. La salida es el texto, la imagen o la telemetría mostrados al usuario. Las secuencias UTF-8 dañadas se representan con el carácter de sustitución del visor y los paquetes ausentes con signos ?. En una imagen, si falta cualquier componente de un píxel, se muestran sus tres componentes en gris.

No hay una decisión de diseño independiente en este bloque. Se consultan la reconstrucción y la máscara conjuntamente: un píxel gris marcado como perdido no es información recuperada correctamente.

### Control de entrega y retransmisiones
Las entradas de control son el resultado de R7 y las comprobaciones de estructura, decodificación y estado del receptor. La salida es una confirmación o solicitud de repetición y la decisión de entregar o abandonar el paquete. La tabla siguiente resume las opciones. El control actúa sobre la trama pendiente situada junto a T5. En el código se conservan también sus símbolos de datos para repetirlos desde T10 con nuevos pilotos; cada intento se decodifica de forma independiente, sin combinar copias.

El retorno se modela ideal, sin errores ni pérdidas. Su duración y espera se contabilizan tras cada intento, incluido el último, y hacen avanzar el reloj del canal. La política no utiliza la comparación con la fuente original.

| Parámetro | Opciones y significado |
|---|---|
| Modo | Visualizar errores: un intento, sin retorno, mostrando contenido decodificable. CRC y retransmisiones: sólo entrega paquetes aceptados y repite los demás hasta el límite. |
| Retransmisiones | De 0 a 10 reenvíos después del primero. El valor 3 permite hasta cuatro intentos; los casos pueden restringir este rango. |
| Confirmación | Entre 1 y 4096 períodos por ACK/NACK, sólo en el modo con validación y retransmisiones. |
| Espera | Entre 0 y 4096 períodos adicionales por intento. Representa espera de retorno o procesamiento. |

### Control de la simulación
La semilla es un entero entre 0 y 2^32-1 que determina ruido, pilotos, secuencia de aleatorización y, cuando corresponde, realización del canal. Debe conservarse con la fuente y la configuración.

Indicad el **Nombre de la simulación** y el número de **Repeticiones**, de 1 a 20.
**Simular** ejecuta los ajustes visibles y guarda las salidas bajo ese nombre.
Con una repetición se usa la semilla inicial. Con varias se usan también
las semillas consecutivas. Cada ejecución recalcula el enlace con su semilla.

## Interfaz de usuario

Los comandos de inicio se ejecutan en una consola. Después se abre un navegador
y se introduce `http://127.0.0.1:8501/` en la barra de direcciones. La consola
mantiene el programa en ejecución y el navegador muestra la interfaz.

**Configuración del sistema** muestra transmisor, canal y receptor en filas.
Las etapas del transmisor y el receptor avanzan de izquierda a derecha. Los
campos específicos se habilitan según los algoritmos elegidos. El botón
**Restablecer parámetros** recupera los ajustes iniciales, la fuente de texto
de ejemplo, la semilla inicial y el número de repeticiones.

**Resultados** abre la simulación recién guardada y permite elegir otra por su
nombre. El botón **Ver configuración** abre los ajustes utilizados. En una serie,
**Alcance de los resultados** permite consultar **Todas las semillas** o elegir una.
La vista conjunta muestra la BER, la PER y el coste por semilla, además de las
métricas del conjunto. La vista individual incluye la reconstrucción, la
constelación, la distribución de amplitud, el aprendizaje y la entrega. El signo
**?** junto a cada gráfica explica cómo interpretarla.
Las gráficas del panel son los PNG guardados en la carpeta de la simulación.
El ZIP incluye esos PNG y sus versiones PDF. Al consultar una simulación
anterior, el panel completa las figuras que faltan a partir de sus datos guardados.

En **Simulaciones realizadas**, pulsa un nombre para abrir sus resultados.
Usa las casillas para cargar ajustes, descargar un ZIP o eliminar
simulaciones. **Guía** muestra el manual completo y cada campo tiene una
ayuda **?**.

## Métricas de evaluación

La **tasa útil de transferencia G**, denominada goodput en los CSV, es el número
de bits originales de paquetes recuperados completamente dividido por los
períodos de símbolo consumidos en toda la transferencia. El panel la muestra
como **Bits útiles por símbolo**, junto con el numerador (**Bits útiles**) y el
denominador (**Símbolos totales**). Se cuentan todos los períodos consumidos,
incluidas las esperas.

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
Las cabeceras, la información auxiliar y la redundancia pueden producir una trama mucho mayor.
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

En los ensayos guardados con SECDED, la paridad global amplía Hamming: corrige un bit y detecta dos por palabra.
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
- ZF estimado: obtiene un FIR que aproxima la inversión del canal estimado.
- LMS/NLMS: adaptan con pilotos y conservan pesos entre entrenamientos. Pueden
  mantener los pesos durante los datos o actualizarlos con decisiones duras.
- Wiener ideal: referencia que conoce el canal, disponible sólo en canales
  conocidos, con el modelo de símbolos blancos de media cero.

El estimador MAP supone ruido gaussiano blanco y una previa gaussiana de media
cero con varianza común para los taps independientes. Maximizar la posterior
equivale a minimizar el error cuadrático de los pilotos más λ veces la energía
de los taps. Esa solución es el LS regularizado. El peso λ controla cuánto se
aproximan los taps a cero. El desplazamiento se ajusta libremente. El residuo de ese ajuste es un proxy de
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
| `amplitud.*`, `ber_etapas.*`, `per_intentos.*` | Distribución de amplitud, BER antes y después de FEC y error de paquete antes y después de retransmitir |
| `ber_semillas.*`, `per_semillas.*`, `coste_semillas.*` | Figuras de la serie por semilla, en la carpeta principal de la simulación |
| `codigo/`, `entorno.json` | Instantánea del código, hashes, commit y versiones |
| `experimento.json` | Estado completo, fecha, etiqueta y supuestos |

Las carpetas `.pendiente_*` identifican guardados interrumpidos y no aparecen
en el historial. No se sobrescriben ensayos. La descarga ZIP contiene lo mismo
que la carpeta local. La variable `TDI_RESULTS_DIR` permite cambiar el directorio
del historial antes de arrancar la app.

Desde **Simulaciones realizadas** se puede cargar la fuente y la configuración
para volver a simular.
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

## Gestión de simulaciones

Con semilla inicial 101 y tres repeticiones, **Simular** usa 101, 102 y 103.
En **Resultados** se puede descargar el desglose por semilla como CSV y
consultar las medias y la dispersión de la BER, la PER, la tasa útil y la
latencia. La BER conjunta divide los errores acumulados entre todos los bits
comparados. La media por semilla asigna el mismo peso a cada repetición.
Contrastad las medidas con los objetivos de vuestro caso.

Cada clic en **Simular** guarda una simulación con el nombre indicado. En una
serie, el ZIP incluye el resumen y las salidas de cada semilla. Las carpetas de
versiones anteriores pueden aparecer como «Repetición de una serie anterior».
En **Simulaciones realizadas**, **Eliminar seleccionadas** mueve las filas
marcadas a la carpeta `.papelera` dentro del directorio de resultados.
**Deshacer eliminación** restaura el último conjunto eliminado.

La herramienta de línea de comandos guarda cada ejecución y el resumen
en `resultados/proyecto_final/evaluaciones/`.

```text
python -m experiments.evaluar_diseno CARPETA_DEL_ENSAYO --trials 3 --packet-error-max 0.1 --goodput-min 0.1 --latency-max 10000
```

## Interpretación de métricas

- BER antes/después de FEC: bits incorrectos y total comparado en el evaluador,
  acumulados sobre **todos los intentos**, incluidos los fallidos.
- Error de paquete: bloque original no entregado exactamente al acabar. Leer
  junto con `first_attempt_packet_error_rate`, que mide el resultado inicial.
- Goodput: bits originales de bloques exactamente recuperados / usos totales.
- Ratio neto de fuente: bits de trama **del primer envío**, incluida la información auxiliar,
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
