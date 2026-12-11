# Laboratorio de diseño extremo a extremo

## Funcionamiento

El motor de `tdi/final_project/` se ejecuta igual desde el GUI y desde el programa
de consola. La interfaz prepara una configuración; sólo **Transmitir** realiza
una nueva transmisión. Los resultados permanecen ligados a la configuración
ejecutada aunque se modifiquen después los controles.

La cadena es:

fuente de bytes → bloques independientes → compresión → cabecera/modelo/CRC32
→ FEC → scrambler conocido → modulación → guardas/pilotos/canal → estimación
y ecualización → decisión → descrambler → FEC → CRC/descompresión → destino.

El scrambler es una secuencia pseudoaleatoria compartida que se aplica por XOR
después de FEC y se invierte antes de decodificar. Reduce el sesgo y las largas
rachas del flujo modulado; no se usa el original para corregir datos recibidos.

## Fuentes y compresión

- Texto UTF-8: bytes reales, incluidos caracteres acentuados. Una secuencia UTF-8
  dañada se representa con el carácter de sustitución del visor.
- Imagen: se carga PNG/JPEG/BMP y se transmiten los píxeles grises uint8, no el
  contenedor del archivo. Siempre puede representarse el resultado.
- Ejemplos integrados: fragmento inicial normalizado del Quijote e imagen sintética.

El tamaño configurable es el número de bytes originales por paquete (8–1024).
Las cabeceras, modelos y redundancia pueden producir una trama mucho mayor.
Huffman y aritmética envían por bloque su alfabeto y frecuencias; LZ77 envía
literales y referencias, sin una segunda etapa de Huffman. Las longitudes reales
de todos estos datos cuentan en el rendimiento. Es posible que no compriman.

Un bloque que no se puede descomprimir se considera borrado: '?' en texto y gris
128 en imagen. Se conserva su posición y longitud. `bytes_decodificables.npy` y
`bloques_perdidos.png` distinguen esos marcadores de información recibida.
Un CRC incorrecto se registra, pero el modo de visualización intenta descomprimir
y mostrar los datos dañados si su estructura lo permite. No hay retransmisiones
en esta versión; tampoco se sustituye información dañada por el original.

## Modulación y contabilidad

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
se contabiliza ese relleno. Esta versión del enlace usa Viterbi de decisión dura.
Las funciones blandas/no cuantificadas están disponibles y contrastadas, pero
para integrarlas en QAM se requieren métricas de fiabilidad calibradas.

## Canales y receptores

Los escenarios actuales son **modelos didácticos equivalentes**, no una
implementación de un estándar vehicular o satelital ni un sistema de RF completo.

- Conocido sin memoria: usa el primer tap configurado.
- Conocido multitrayecto: usa todos los taps configurados.
- Oculto fijo: realización de tres taps reproducible con la semilla.
- Oculto lento: fases que varían con el reloj de símbolos.
- Oculto con salto: modificación de los taps a partir del uso 4096.

El reloj cuenta también pilotos y guardas. El estado del canal persiste entre
llamadas; las guardas separan los bloques para las memorias contempladas.
Los ocultos son **ocultos por convenio**, puesto que el código completo se entrega.
No se muestran los taps verdaderos en el panel o en los resultados del receptor.

Antes de cada fragmento de datos se envía un bloque de pilotos. El intervalo de
entrenamiento limita los símbolos de datos entre esos bloques. Se estima un FIR
de la longitud elegida junto a un offset complejo. Los pilotos son pseudoaleatorios
para permitir identificar varios taps; una secuencia alternante no bastaría.

Receptores:

- Calibrado sin ecualización: compensa ganancia y offset, ignorando los ecos.
- LS: ajusta un ecualizador FIR con los pilotos de cada entrenamiento.
- LMS/NLMS: adaptan con pilotos y conservan pesos entre entrenamientos. Durante
  los datos se congelan; no utilizan sus etiquetas verdaderas.
- Wiener ideal: referencia que conoce el canal, disponible sólo en canales
  conocidos, con el modelo de símbolos blancos de media cero.

El MSE mostrado es **de entrenamiento**: residuo tras ajustar LS o error anterior
a cada actualización LMS/NLMS. No es una estimación independiente del error de
generalización. Los taps estimados se exportan en `entrenamiento.csv`.

Se supone sincronización de símbolo y límites/longitud de trama conocidos. Los
metadatos de fuente sí se transmiten por el canal. No se simulan adquisición de
trama, CFO, pulsos de conformación, retardos fraccionarios ni sincronización RF.

## Resultados y reproducción

Cada guardado crea una carpeta nueva bajo `resultados/proyecto_final/`:

| Archivo | Contenido |
|---|---|
| `configuracion.json` | Todos los parámetros de la ejecución |
| `fuente.json`, `fuente.bin` | Metadatos, dimensiones, SHA256 y fuente exacta |
| `metricas.json`, `metricas.csv` | Métricas globales y sus denominadores |
| `paquetes.csv` | Errores, relleno, CRC, decodificabilidad y coste por paquete |
| `entrenamiento.csv` | Coste, MSE y parámetros estimados por entrenamiento |
| `constelacion.csv` | Hasta 10000 muestras iniciales TX/RX/ecualizadas |
| `pilotos.csv` | Errores cuadrados de entrenamiento, sin suavizar |
| `*.png`, `*.pdf` | Figuras; el suavizado usa una media móvil de hasta 32 muestras |
| `original.txt`, `recibido.txt` o imágenes | Visualización de fuente y destino |
| `recibido.bin`, máscara de validez | Datos reconstruidos y bloques decodificables |
| `codigo/`, `entorno.json` | Instantánea del código, hashes, commit y versiones |
| `experimento.json` | Estado completo, fecha, etiqueta y supuestos |

Las carpetas `.pendiente_*` identifican guardados interrumpidos y no aparecen
en el historial. No se sobrescriben ensayos. La descarga ZIP contiene lo mismo
que la carpeta local. La variable `TDI_RESULTS_DIR` permite cambiar el directorio
del historial antes de arrancar la app.

Desde la barra lateral se puede cargar fuente y configuración y retransmitir.
Para repetir desde consola:

```text
python -m experiments.proyecto_final --load-experiment CARPETA_DEL_ENSAYO --label repeticion
```

También se admite `--config archivo.json`, `--text archivo.txt`, `--image archivo.png`
y `--output carpeta`. `--config` acepta el JSON exportado o directamente los
campos de configuración. Fuera del GUI puede usarse la instantánea de `codigo/`
con las versiones indicadas en el ensayo para conservar el comportamiento antiguo.

## Interpretación de métricas

- BER antes/después de FEC: bits incorrectos y total comparado en el evaluador.
- Error de paquete: bloque original no recuperado exactamente, con independencia
  de si el CRC detectó el fallo.
- Goodput: bits originales de bloques exactamente recuperados / usos totales.
- Ratio neto de fuente: bits de trama, incluidos modelos/cabeceras/CRC, divididos
  por bits originales; mayor que uno significa expansión.
- BER de fuente y MSE de imagen condicionados a bloques decodificables: leerlos
  junto con la tasa de borrados para evitar el sesgo de ignorar bloques perdidos.
- Reconstrucción exacta: exige todos los bytes correctos y ningún borrado.

Cero errores observados no demuestra probabilidad de error nula. Los CSV conservan
los recuentos para justificar la muestra y repetir con otras semillas.

## Misiones sugeridas para el grupo

1. Verificar el enlace sin ruido y explicar todas las sobrecargas.
2. Elegir compresión para texto e imagen considerando su coste neto.
3. Comparar modulaciones y protección a igual Es/N0 y ritmo de símbolos.
4. Sondear el canal oculto fijo y justificar memoria, longitud y retardo.
5. Explorar el coste de pilotos y el seguimiento en los canales variables.
6. Guardar evidencia, repetir con otras semillas y defender una configuración
   recomendada, otra descartada y los límites de las conclusiones.
