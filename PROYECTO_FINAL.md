# Diseño de un sistema de comunicaciones

## Arquitectura de transmisión y recepción
La figura 1 presenta el recorrido de la información desde la fuente hasta el destino. El transmisor se organiza de arriba abajo en la columna izquierda; el canal conecta con el receptor, que se recorre de abajo arriba en la derecha. Se destacan las funciones de codificación y decodificación de fuente y canal, estimación y ecualización. Las etiquetas de las flechas identifican las representaciones que se intercambian entre las etapas principales. Las flechas discontinuas transportan información de ajuste o control.

### Transmisor.
La fuente de información (T1) convierte el texto, los píxeles de una imagen o la telemetría en una secuencia de fuente, es decir, una cadena de bytes. La paquetización (T2) la divide, manteniendo su orden, en paquetes de fuente P_i de hasta un número configurable de bytes; el último puede ser más corto. La codificación de fuente (T3) se aplica de forma independiente a cada paquete y produce su contenido comprimido C_i.

Algunos codificadores necesitan además **información auxiliar para la decodificación**, que se denota A_i. Son los datos que permiten al receptor interpretar el código de compresión utilizado en ese paquete. En Huffman, esta implementación transmite los símbolos y sus frecuencias, a partir de los cuales el receptor reconstruye el código o diccionario de palabras binarias. En codificación aritmética, las frecuencias permiten reproducir los intervalos de decodificación. LZ77 incluye literales y referencias dentro del contenido comprimido y reconstruye su diccionario al decodificar; no necesita una tabla adicional transmitida por separado. La información auxiliar A_i puede, por tanto, estar vacía y su longitud cuenta en el coste de transmisión.

La inserción de cabecera (T4) reúne la identificación del codificador, las longitudes necesarias, la información auxiliar y el contenido comprimido en un cuerpo de trama. T5 añade el control de integridad para que el receptor pueda detectar alteraciones del conjunto. Así se obtiene una trama F_i por paquete de fuente. En el modo con retransmisiones, la trama permanece pendiente hasta que el receptor confirma su aceptación o se agotan los intentos permitidos.

La codificación de canal (T6) transforma los bits de la trama en bits protegidos. En los códigos por bloques, se forman palabras de código y se completa la última si es necesario. El entrelazado (T7) cambia el orden de los bits y la aleatorización (T8) aplica una secuencia reversible; ninguna de estas dos operaciones añade redundancia. La modulación (T9) convierte los bits en símbolos de datos s_i. T10 divide esta secuencia en fragmentos de transmisión, también llamados segmentos de símbolos, para limitar la separación entre entrenamientos. T11 incorpora pilotos conocidos y guardas a cada fragmento. Los fragmentos pertenecen a la misma trama: no se vuelven a comprimir ni reciben nuevas cabeceras o comprobaciones de integridad.

### Receptor.
El canal transforma los símbolos transmitidos en observaciones complejas recibidas. R1 identifica las posiciones de pilotos y datos. La estimación del canal (R2) utiliza los pilotos recibidos y sus valores conocidos para obtener los coeficientes del canal y el desplazamiento aditivo. La ecualización (R3) utiliza el entrenamiento para ajustar un filtro y recuperar estimaciones de los símbolos de datos, compensando las distorsiones del canal. La estimación entrega parámetros al receptor; las muestras de datos siguen la conexión directa hacia el ecualizador.

La demodulación (R4) produce bits decididos a partir de los símbolos ecualizados. R5 deshace la aleatorización y R6 restituye el orden de los bits anterior al entrelazado. La decodificación de canal (R7) procesa la secuencia completa correspondiente a la trama, intenta corregir sus errores y devuelve los bits estimados de F_i. No se decodifica cada fragmento como si fuera una trama independiente.

R8 comprueba la integridad de la trama recibida. R9 interpreta su cabecera y separa el contenido comprimido C_i y la información auxiliar A_i, junto con sus longitudes. La decodificación de fuente (R10) reconstruye el paquete de fuente utilizando esos datos. R11 sitúa cada paquete reconstruido en su posición dentro de la secuencia de fuente, conservando los huecos de los paquetes no entregados. Finalmente, R12 representa la secuencia reconstruida como texto, imagen o telemetría e identifica las pérdidas mediante su máscara de entrega.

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

La figura 2 representa estas transformaciones siguiendo el primer paquete del texto de 5056 bytes, con paquetes de hasta 128 bytes. Se utiliza Huffman para mostrar tanto el contenido comprimido como la información auxiliar que debe acompañarlo. Sus longitudes se han obtenido con el codificador proporcionado: 539 bits de contenido, almacenados en 68 bytes, y 84 bytes de información auxiliar para reconstruir el diccionario. Con cabecera y CRC se forma una trama de 169 bytes. Hamming (7,4) y QPSK producen después 1183 símbolos de datos, que se dividen en cinco fragmentos.

Cada paquete de fuente origina su propia trama; los fragmentos de una misma trama no incorporan nuevas cabeceras ni CRC. En el último nivel de la figura sólo se desarrolla el primer fragmento, con sus pilotos y guardas. Las barras tienen escalas independientes entre niveles; las cifras indican las longitudes reales. El anexo desarrolla otro ejemplo, sin compresión, para comprobar el balance completo de duración.

![Transformación de bytes de fuente en paquetes, tramas, palabras de código y fragmentos](docs/unidades_proyecto_final.svg)

## Parámetros de diseño y opciones de configuración
Cada apartado describe una función del diagrama, su entrada, su salida y las decisiones disponibles. Los valores se seleccionan en Configuración del sistema. Los casos fijan parte de ellos. Los bloques inversos utilizan las elecciones correspondientes del transmisor y los elementos de formato fijo no tienen un control independiente.

### Fuente de información (T1)
La entrada es un texto, una imagen o una tabla de telemetría. La salida es una **cadena de bytes**, todavía sin dividir en paquetes. El texto y el CSV se representan en UTF-8. Una imagen se convierte en píxeles RGB de un byte por componente, en orden R, G, B y por filas; se transmiten sus píxeles, no el contenedor PNG o JPEG. El tipo y las dimensiones de la fuente se conservan para representarla en el destino.

Podéis seleccionar **Texto**, **Quijote de prueba**, **Imagen de ejemplo**, **Telemetría de ejemplo**, **Cargar imagen** o recuperar la fuente de una simulación guardada. **Quijote de prueba** carga los 5056 bytes del caso A. **Imagen de ejemplo** reproduce la carta RGB del caso B y **Telemetría de ejemplo** carga los 1668 bytes del CSV del caso C.

### Paquetización (T2)
La entrada es la secuencia completa de N bytes. La salida es una **colección ordenada de paquetes** P_0,…,P_(K−1), con K=ceil(N/B). Cada paquete contiene B bytes originales, salvo el último cuando queda un resto. Por ejemplo, 5056 bytes y B=128 producen 39 paquetes de 128 bytes y uno de 64.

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

El programa comprueba que haya suficientes pilotos para el ajuste. Cada retransmisión genera pilotos nuevos.

| Parámetro | Opciones y significado |
|---|---|
| Pilotos por entrenamiento | Entre 8 y 4096 símbolos antes de cada fragmento. |
| Longitud de guarda | Automática: g=max(16,M+Lh+D) períodos en cada extremo. M es la longitud del ecualizador, Lh la memoria estimada y D el retardo. No se selecciona directamente. |

### Canal de comunicaciones
La entrada es el vector de símbolos transmitidos, incluidos pilotos y guardas. La salida es un **vector de observaciones complejas** de la misma longitud, afectado por el modelo de canal y el ruido seleccionado. Los escenarios con memoria conservan su estado entre fragmentos e intentos. La tabla siguiente resume las condiciones configurables; cada caso impone parte de ellas.

| Parámetro | Opciones y significado |
|---|---|
| Escenario | Dos opciones por caso, una de referencia y otra Desconocido. Plano y Multitrayecto permiten configurar un canal propio. |
| Coeficientes propios | Entre 1 y 16 coeficientes complejos como pares [I,Q] en Multitrayecto. Plano usa el primero. |
| Desplazamiento | Valor complejo aditivo [I,Q]. Se estima a partir de pilotos; no representa un error de frecuencia de portadora. |
| Ruido y E_s/N_0 | En los escenarios de los casos se aplica automáticamente el valor de referencia y se muestra el efectivo a la velocidad seleccionada. En Plano y Multitrayecto se puede controlar el ruido y fijar E_s/N_0 entre −20 y 80 dB. La relación se define antes del canal. |
| Velocidad de símbolo | En los tres casos se elige de 1 a 5 Msímbolos/s. El período define la rejilla de retardos. |
| Doppler máximo | Fijado por el escenario. Los canales de referencia EPA y EVA tienen fases fijas (0 Hz) y **Desconocido · caso B** tiene una variación preconfigurada. |

En **Desconocido · caso B**, estudiad la variación del canal cambiando
el número de pilotos, el intervalo de entrenamiento o el seguimiento LMS.

### Separación de entrenamiento y datos (R1)
La entrada son las observaciones complejas recibidas de un fragmento. La salida identifica qué posiciones pertenecen a guardas, pilotos y datos, conservando las muestras de contexto necesarias para filtrar con memoria. Los pilotos recibidos y sus valores transmitidos conocidos alimentan el ajuste del receptor; las posiciones de datos se utilizan después para recuperar la información.

No hay un control de adquisición o sincronización: sus límites se suponen conocidos. Este bloque **no elimina físicamente todo el contexto antes de ecualizar**, pues las ventanas del filtro pueden incluir muestras de las regiones adyacentes.

### Estimación del canal (R2)
Las entradas son las muestras de entrenamiento recibidas y los pilotos transmitidos conocidos. Las salidas son los coeficientes estimados del canal, un desplazamiento aditivo estimado y la potencia residual del ajuste. Son **parámetros del receptor**, no una nueva secuencia de datos. Por eso R2 aparece como una rama auxiliar del diagrama, separada de la ecualización. La tabla siguiente resume sus opciones.

| Parámetro | Opciones y significado |
|---|---|
| Estimador | Mínimos cuadrados (LS), MAP con previa gaussiana (LS regularizado) o Kalman. |
| Memoria del modelo | Entre 1 y 16 coeficientes estimados. Es el número de coeficientes, no el orden del filtro ni la longitud del ecualizador. |
| Peso MAP λ | Entre 0 y 10000. Cociente entre la varianza del ruido y la varianza previa común de los taps. El desplazamiento se ajusta libremente. Con λ = 0 se recupera LS. |
| Variación de Kalman | Q/R, entre 0 y 1 por período de símbolo. |

Kalman conserva la estimación y su incertidumbre entre entrenamientos. Arranca con LS, predice los taps como un paseo aleatorio y corrige con pilotos. El desplazamiento se supone constante. Q/R = 0 supone taps fijos. Aumentarlo da más peso a los pilotos recientes.

### Ecualización (R3)
La entrada principal son las observaciones complejas. La salida es una estimación compleja de cada símbolo de datos. Según el método, el ecualizador ajusta sus pesos con los pilotos o utiliza el modelo de canal estimado por R2. LS ajusta sus pesos con pilotos y centra las muestras con el desplazamiento estimado por R2.

La tabla siguiente resume las elecciones. LMS conserva los pesos entre entrenamientos. Durante los datos se puede mantener el filtro fijo o adaptarlo mediante decisiones. El retardo de decisión determina la alineación de los símbolos recuperados.

**DFE con pilotos** ajusta por mínimos cuadrados el filtro directo, el de realimentación y un término constante. Utiliza las muestras recibidas y los pilotos conocidos, también como símbolos anteriores durante el entrenamiento. En el tramo de datos, los pesos se mantienen fijos y el filtro de realimentación usa las decisiones anteriores para cancelar sus ecos. Una decisión incorrecta puede afectar a las siguientes. Con DFE, R2 se ejecuta para el diagnóstico. Si faltan pilotos para estimar el canal o falla el cálculo, el DFE sigue procesando los datos siempre que pueda entrenar sus propios filtros. En `entrenamiento.csv`, `channel_estimation_failed` marca el fragmento y se dejan vacíos los campos de la estimación.

| Parámetro | Opciones y significado |
|---|---|
| Método | Directo sin cancelación de ecos, LS, ZF estimado, MMSE estimado, LMS y DFE con pilotos. Wiener ideal usa los coeficientes verdaderos como referencia en Plano, Multitrayecto y EPA/EVA fijos. |
| Longitud | Entre 1 y 64 coeficientes M. |
| Retardo | Entero D con 0≤ D<M; afecta a la alineación y a las guardas. |
| Paso | Entre 0.00001 y 1.99 en la interfaz. Actúa en LMS; no garantiza estabilidad por estar admitido en el panel. |
| Seguimiento durante datos | Con LMS. Actualiza con los símbolos decididos después de ecualizar. |
| Taps DFE | De 1 a 16 decisiones anteriores que usa el filtro de realimentación. Con DFE, la longitud M corresponde al filtro directo. Al aumentar ambas longitudes, puede ser necesario aumentar los pilotos por fragmento. |

ZF aproxima una respuesta de impulso usando el canal estimado y el retardo elegido. Puede amplificar el ruido. Los errores de decisión pueden desplazar el filtro si se activa el seguimiento durante datos.

### Demodulación (R4)
La entrada son los símbolos complejos ecualizados. La salida son los **bits decididos** según la constelación de T9. Se concatenan las salidas de los fragmentos de una misma trama y se retira el relleno de modulación registrado por el simulador.

### Desaleatorización (R5)
La entrada son los bits de una trama en el orden de transmisión. La salida invierte la secuencia compartida de T8, conservando longitud y orden. Se aplica XOR con la misma secuencia compartida. No tiene un parámetro independiente.

### Desentrelazado (R6)
La entrada son los bits desaleatorizados. La salida restituye el orden de los bits codificados anterior a T7. Utiliza la misma permutación y número de filas del transmisor. No vuelve a tomar decisiones ni añade bits; prepara la secuencia completa para la decodificación de canal.

### Decodificación de canal (R7)
La entrada son los bits en el orden del código. La salida son los bits estimados de la trama original, una vez retirados el relleno y la terminación. Se agrupan en bytes para la verificación posterior. Con Reed–Solomon, un fallo detectado por el decodificador impide el ACK incluso si los bytes sistemáticos conservan un CRC válido.

El decodificador corresponde al código, paridad y generadores de T6. Para Viterbi se elige una **profundidad entre 1 y 128 pasos del trellis**. Esta opción afecta también a la terminación añadida por el codificador para recuperar los últimos bits. No se reinicia la decodificación por cada fragmento de entrenamiento.

### Verificación de integridad (R8)
La entrada son los bytes estimados de una trama, incluido su CRC. Se calcula de nuevo CRC32 sobre el cuerpo recibido y se compara con el valor final. La salida contiene el **cuerpo recibido y el resultado de la comprobación**; el contenido no se corrige con esta operación. Si la trama es demasiado corta, la comprobación falla.

No hay un umbral de CRC configurable. Este resultado se envía al control de entrega. En Visualizar errores se permite intentar la interpretación y descompresión aunque falle el CRC. En entrega con retransmisiones, un CRC incorrecto impide aceptar el paquete. Un CRC válido tampoco demuestra exactitud absoluta: un error no detectado sólo se reconocería al comparar con la fuente en el evaluador.

### Lectura de cabecera (R9)
La entrada es el cuerpo recibido. La salida separa el identificador de codificador, la información auxiliar de compresión y el contenido comprimido, junto con sus longitudes. Se comprueban el identificador de formato, los límites y la coherencia de las longitudes. Una cabecera inválida impide interpretar el paquete aunque el CRC resultase válido.

No hay una elección independiente: utiliza el formato fijo de T4. La longitud útil en bits permite retirar el relleno con el que se almacenó el contenido comprimido en bytes.

### Decodificación de fuente (R10)
La entrada es el contenido comprimido de **un único paquete**, su información auxiliar y las longitudes leídas de la cabecera. La salida es el paquete de bytes reconstruido, o una indicación de que no se ha podido decodificar. La longitud debe coincidir con la longitud original esperada del paquete.

El algoritmo se obtiene de la cabecera; no se elige un segundo compresor independiente en el receptor. El bloque no puede consultar los bytes originales para corregir contenido dañado. Si la estructura permite descomprimirlo, el modo Visualizar errores puede mostrar un paquete incorrecto; si no lo permite, se marca como no entregado.

### Reensamblado (R11)
Las entradas son los paquetes que el modo de entrega permite presentar y sus posiciones, conocidas por el simulador. La salida es una **secuencia reconstruida de la misma longitud que la fuente**, acompañada por una máscara de bytes entregados. Se conservan las posiciones de paquetes ausentes; no se eliminan huecos ni se desplaza el contenido posterior.

No tiene un parámetro independiente. En entrega fiable sólo se incorporan paquetes aceptados; al agotarse los intentos, se conserva su pérdida. Los marcadores de visualización se aplican después y no sustituyen a una máscara de entrega.

### Destino de información (R12)
Las entradas son la secuencia reconstruida, la máscara de entrega y el tipo y dimensiones de fuente conocidos en el escenario. La salida es el texto, la imagen o la telemetría mostrados al usuario. Las secuencias UTF-8 dañadas se representan con el carácter de sustitución del visor y los paquetes ausentes con signos ?. En una imagen, si falta cualquier componente de un píxel, se muestran sus tres componentes en gris.

No hay una decisión de diseño independiente en este bloque. Se consultan la reconstrucción y la máscara conjuntamente: un píxel gris marcado como perdido no es información recuperada correctamente.

### Control de entrega y retransmisiones
Las entradas de control son el resultado de R8 y las comprobaciones de estructura, decodificación y estado del receptor. La salida es una confirmación o solicitud de repetición y la decisión de entregar o abandonar el paquete. La tabla siguiente resume las opciones. El control actúa sobre la trama pendiente situada junto a T5. En el código se conservan también sus símbolos de datos para repetirlos desde T10 con nuevos pilotos; cada intento se decodifica de forma independiente, sin combinar copias.

El retorno se modela ideal, sin errores ni pérdidas. Su duración y espera se contabilizan tras cada intento, incluido el último, y hacen avanzar el reloj del canal. La política no utiliza la comparación con la fuente original.

| Parámetro | Opciones y significado |
|---|---|
| Modo | Visualizar errores: un intento, sin retorno, mostrando contenido decodificable. CRC y retransmisiones: sólo entrega paquetes aceptados y repite los demás hasta el límite. |
| Retransmisiones | De 0 a 10 reenvíos después del primero. El valor 3 permite hasta cuatro intentos; los casos pueden restringir este rango. |
| Confirmación | Fijada en 0,004 ms en A y C y en 0,008 ms en B. |
| Espera | Fijada en 0,008 ms en A, 0,016 ms en B y 0,512 ms en C. |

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
Al consultar una simulación anterior, el panel completa las figuras que faltan
a partir de sus datos guardados.

En **Simulaciones realizadas**, pulsa un nombre para abrir sus resultados.
Marca una o varias filas y pulsa **Descargar ZIP** para guardar sus gráficas y
configuraciones en otra ubicación. El ZIP contiene una carpeta por simulación,
con `configuracion.json` y los PNG y PDF guardados. Las gráficas por semilla
conservan sus subcarpetas. **Guía** muestra el manual completo y cada campo tiene
una ayuda **?**.

## Métricas de evaluación

La **tasa bruta** en Mbit/s multiplica la velocidad de símbolo por los bits
de la constelación. Es la capacidad durante los símbolos de datos, que
transportan también cabeceras, redundancia y relleno. La **tasa útil de
aplicación** cuenta los bits originales de paquetes recuperados íntegramente
y divide por el tiempo total de transferencia. Pilotos, guardas, ACK/NACK,
esperas y reenvíos cuentan en el tiempo total.

El período Tₛ permite convertir N períodos en N × Tₛ segundos y la tasa
normalizada G en G / Tₛ bits/s. La latencia media por paquete y la duración
total se muestran en ms. Los objetivos del proyecto utilizan la tasa útil
en Mbit/s y la latencia en ms. Las métricas normalizadas se conservan en los CSV.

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
- **Quijote de prueba** carga los 5056 bytes de `quijote_prueba.txt` para el caso A, el comienzo del primer capítulo de la [edición digital de Project Gutenberg](https://www.gutenberg.org/ebooks/2000).
  La opción **Texto** permite editar libremente el contenido.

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
se contabiliza ese relleno. Viterbi recibe los bits decididos por el demodulador.

En los ensayos guardados con SECDED, la paridad global amplía Hamming: corrige un bit y detecta dos por palabra.
Una palabra con error doble detectado impide ACK en el modo fiable, además del CRC.
No se garantiza detección para tres o más errores. El entrelazado permuta los
bits codificados por bloques, sin añadir relleno transmitido, y se deshace antes
de la decodificación de canal. Una fila lo desactiva.

## Canales y receptores

Los escenarios actuales son **modelos didácticos equivalentes**, no una
implementación de un estándar vehicular o satelital ni un sistema de RF completo.

- **Plano** usa el primer tap introducido por el usuario.
- **Multitrayecto** usa todos los taps introducidos por el usuario.
- Las referencias de B y C usan los perfiles publicados EVA y EPA, respectivamente, con fases aleatorias fijas y retardos redondeados.
- **Desconocido** identifica un escenario cuyo modelo y coeficientes son
  desconocidos para quien maneja el simulador. Se caracterizan mediante pruebas.

EPA y EVA usan las tablas B.2-1 y B.2-2 del anexo B de
[3GPP TS 36.104](https://www.etsi.org/deliver/etsi_TS/136100_136199/136104/10.14.00_60/ts_136104v101400p.pdf).
Las tablas originales contienen 7 y 9 trayectos. Sus retardos se redondean al
múltiplo más cercano del período de símbolo del escenario. Varios trayectos pueden
contribuir al mismo tap y se suman como amplitudes complejas. Las potencias medias
se normalizan antes de generar las fases, sin renormalizar cada realización.
`canal.json` conserva el PDP, la rejilla y el error de cuantificación para los
perfiles publicados. En los escenarios **Desconocido**, indicará que el canal
se debe caracterizar mediante pilotos.

La variante móvil usa fases de trayectoria con frecuencias dentro del Doppler
máximo. No reproduce el espectro clásico completo de la especificación, ni
retardos fraccionarios, pulsos o adquisición RF. Es una **adaptación docente**,
no un simulador conforme a LTE ni una validación V2X. La referencia Wiener fija
no se ofrece en el canal móvil.

El reloj cuenta también pilotos y guardas. El estado del canal persiste entre
llamadas; las guardas separan los bloques para las memorias contempladas.
En ARQ también cuentan el retorno y la espera; el escenario variable sigue
evolucionando durante esos intervalos.
En los escenarios **Desconocido**, usad los coeficientes estimados que aparecen
en **Resultados** o en `entrenamiento.csv` para investigar los retardos y la
variación del canal. En todos los diseños candidatos, el receptor se entrena
con pilotos aunque el usuario haya introducido los coeficientes o disponga del
perfil de retardos y potencias.

Antes de cada fragmento de datos se envía un bloque de pilotos. El intervalo de
entrenamiento limita los símbolos de datos entre esos bloques. Se estima un FIR
de la longitud elegida junto a un offset complejo. Los pilotos son pseudoaleatorios
para permitir identificar varios taps; una secuencia alternante no bastaría.

Receptores:

- Compensación sin cancelar ecos: referencia que corrige ganancia y desplazamiento.
- LS: ajusta un ecualizador FIR con los pilotos de cada entrenamiento (tema 6, apartado 6.4).
- MMSE de canal estimado: diseña el FIR con los taps estimados y una potencia
  residual de modelado/ruido obtenida de pilotos.
- ZF estimado: obtiene un FIR que aproxima la inversión del canal estimado.
- LMS: adapta con pilotos y conserva los pesos entre entrenamientos. Puede
  mantener los pesos durante los datos o actualizarlos con decisiones duras.
- DFE con pilotos: ajusta un filtro directo y otro de realimentación en cada
  entrenamiento. Admite BPSK, QPSK y 16-QAM. Realimenta decisiones durante los
  datos con pesos fijos.
- Wiener ideal: referencia con los coeficientes verdaderos y el modelo de
  símbolos blancos de media cero, disponible en Plano, Multitrayecto y EPA/EVA fijos.

El estimador MAP supone ruido gaussiano blanco y una previa gaussiana de media
cero con varianza común para los taps independientes. Maximizar la posterior
equivale a minimizar el error cuadrático de los pilotos más λ veces la energía
de los taps. Esa solución es el LS regularizado. El peso λ controla cuánto se
aproximan los taps a cero. El desplazamiento se ajusta libremente. El residuo de ese ajuste es un proxy de
ruido/modelado, no una estimación insesgada garantizada. No se usa la potencia
verdadera de ruido para diseñar el MMSE de canal estimado.

El MSE mostrado es **de entrenamiento**: residuo tras ajustar LS o error anterior
a cada actualización LMS. No es una estimación independiente del error de
generalización. Los taps estimados se exportan en `entrenamiento.csv`.

Se supone sincronización de símbolo y límites/longitud de trama conocidos. El
tipo y las dimensiones de la fuente se fijan en el escenario. Los metadatos de
compresión y las longitudes de bloque sí se transmiten por el canal. No se simulan adquisición de
trama, CFO, pulsos de conformación, retardos fraccionarios ni sincronización RF.

## Resultados y reproducción

Cada guardado crea una carpeta nueva bajo `resultados/proyecto_final/`:

| Archivo | Contenido |
|---|---|
| `resultados.html` | Vista local de las métricas, la reconstrucción y las gráficas, con enlaces a los CSV y a las semillas de una serie |
| `configuracion.json` | Todos los parámetros de la ejecución |
| `canal.json` | Perfil publicado y discretización, o indicación de que el escenario se caracteriza mediante pilotos |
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
| `entorno.json` | Commit de Git, estado del repositorio y versiones del entorno |
| `experimento.json` | Estado completo, fecha, etiqueta y supuestos |

Las carpetas `.pendiente_*` identifican guardados interrumpidos y no aparecen
en el historial. La carpeta local conserva todos los archivos de la simulación.
Podéis abrir `resultados.html` con doble clic en el navegador. Si movéis la
vista, conservad toda la carpeta para que se encuentren las figuras y los CSV.
El ZIP del panel es una exportación opcional de figuras y configuración.
`TDI_RESULTS_DIR` permite cambiar el directorio del historial antes de arrancar
la aplicación.

Desde **Simulaciones realizadas** se puede cargar la fuente y la configuración
para volver a simular con los escenarios del panel. Para los canales archivados
se pueden consultar los resultados y exportar el JSON.
Para repetir desde consola:

```text
python -m experiments.proyecto_final --load-experiment CARPETA_DEL_ENSAYO --label repeticion
```

También se admite `--config archivo.json`, `--text archivo.txt`, `--image archivo.png`
y `--output carpeta`. `--config` acepta el JSON exportado o directamente los
campos de configuración. Para repetir una simulación de otra versión, consultad
el commit y las versiones de las dependencias en `entorno.json`. Si se cambió
el código de la plantilla, guardad esos cambios en un commit antes de simular.

Ejemplo de entrega con hasta tres retransmisiones por paquete:

```text
python -m experiments.proyecto_final --demo text --delivery-mode reliable --max-retransmissions 3 --feedback-symbols 16 --turnaround-symbols 32 --label arq
```

Los cuatro argumentos de entrega sobrescriben únicamente esos campos si se
proporcionan junto con un experimento cargado o un JSON. Las exportaciones nuevas
usan esquema 5. Se siguen cargando los ensayos de esquemas 1 a 4: los campos ausentes
se completan con el modo de visualización y sus valores predeterminados.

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

Cada clic en **Simular** guarda una simulación con el nombre indicado. Las
carpetas de versiones anteriores pueden aparecer como «Repetición de una serie
anterior».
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

El guion establece tres casos: distribución de textos por radio,
imágenes de inspección en un canal desconocido y telemetría con retorno retardado.
Las especificaciones se indican en el guion y se resumen en
`GUIA_ALUMNADO_PROYECTO.md`. Se emplean modelos equivalentes de banda base.

En cada caso se diseña por separado para los dos escenarios que llevan su nombre.
El panel fija la fuente, el retorno, el máximo de reenvíos y la referencia de
ruido. Se conserva la potencia transmitida al variar la velocidad, por lo que
cambian el Es/N₀ efectivo y la rejilla de retardos. Entre las alternativas
probadas que cumplen se prefiere la menor velocidad. A igualdad de velocidad,
preferid la menor latencia media por paquete. Comprobad los límites con las
semillas de validación en **Requisitos del caso**.

A utiliza un Es/N₀ de referencia de 10 dB en ambos canales a 4 Msímbolos/s.
El presupuesto es un máximo del 85 % de bits de trama antes de FEC respecto
al archivo. B utiliza 14 dB en EVA y 19 dB en el canal desconocido a
2 Msímbolos/s, con una PER media al primer intento de hasta el 7 %. C utiliza
15 dB en EPA y 13 dB en el canal desconocido a 4 Msímbolos/s. Todos los paquetes
de la validación de C deben entregarse en 2 ms como máximo, incluido el retorno.
Las fuentes comunes se conservan en `datos/proyecto_final/`.

## Ejemplo de duración y tasa útil

Se transmite `quijote_prueba.txt`, de 5056 bytes: 39 paquetes de 128 bytes y uno
de 64, porque 5056 = 39 × 128 + 64. Se usa sin compresión, Hamming (7,4),
QPSK, canal plano h=1, desplazamiento cero, ruido desactivado, modelo de un tap,
LS M=7, D=0, 160 pilotos e intervalo 256; entrega Visualizar y semilla 101.

Cada paquete completo añade 13 bytes de cabecera y 4 de CRC: 128 + 13 + 4 = 145
bytes, es decir, 1160 bits. Hamming forma 1160 / 4 = 290 palabras de 7 bits:
2030 bits codificados. QPSK necesita 2030 / 2 = 1015 símbolos por paquete completo.

El paquete final tiene 64 + 13 + 4 = 81 bytes, 648 bits. Hamming produce
(648 / 4) × 7 = 1134 bits codificados y QPSK 1134 / 2 = 567 símbolos.
Por eso el número total de símbolos de las tramas es 39 × 1015 + 567 = 40152.
No se requiere relleno adicional en esas divisiones.

Cada trama completa de 1015 símbolos se divide en fragmentos de 256, 256, 256
y 247, con entrenamiento antes de cada fragmento. La final de 567 utiliza tres
fragmentos: 256, 256 y 55. Hay 39 × 4 + 3 = 159 entrenamientos, cada uno con 160 pilotos y dos
guardas de 16 períodos.

| Componente | Cálculo | Períodos de símbolo |
|---|---|---|
| Símbolos de las tramas | 39 × 1015 + 567 | 40152 |
| Símbolos de entrenamiento | 159 × 160 | 25440 |
| Guardas | 159 × (16 + 16) | 5088 |
| Confirmación y espera | Modo Visualizar | 0 |
| Duración total | 40152 + 25440 + 5088 | 70680 |

Se recuperan 5056 × 8 = 40448 bits originales. La tasa útil es
G = 40448 / 70680 = 0.57227 bits originales por período de símbolo.
La latencia media es 70680 / 40 = 1767 períodos por paquete; la duración
completa es 70680 períodos. A 4 Msímbolos/s, son 0,442 ms por paquete y 17,67 ms para todo el archivo. La tasa útil es 2,289 Mbit/s. Las sumas están en paquetes.csv y entrenamiento.csv.
