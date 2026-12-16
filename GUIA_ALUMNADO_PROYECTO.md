# Proyecto final. Diseño de un sistema de comunicaciones

El proyecto comprende el diseño, la simulación y la evaluación de tres sistemas
extremo a extremo. Se proporciona una implementación completa y un panel de
configuración. El guion en PDF describe la arquitectura, los parámetros
seleccionables, las métricas y los casos de estudio.

## Repositorio y ejecución

Cada equipo creará un repositorio privado desde la plantilla `msepulcre/tdi`
proporcionada por el profesor. Un integrante lo crea e invita al resto de
miembros y al profesor (`msepulcre`) como colaboradores. Todos clonan ese mismo
repositorio y utilizan el código de la plantilla.

En Windows, haced doble clic en `Abrir_simulador.cmd` desde la carpeta del
repositorio. El script prepara `.venv` si hace falta y abre el simulador.
Para el arranque manual, seguid las instrucciones del [README](README.md#preparación-manual).
Después de iniciar Streamlit, se abre un navegador web y se introduce
`http://127.0.0.1:8501/` en la barra de direcciones. La consola mantiene la
aplicación en ejecución; el navegador muestra el panel.

## Arquitectura y configuración

El transmisor convierte la fuente en bytes, los divide en paquetes y comprime
cada paquete por separado. Añade cabecera y CRC para formar una trama, la
codifica, entrelaza, aleatoriza y modula. Divide los símbolos de cada trama en
fragmentos de transmisión con pilotos y guardas. Un fragmento no es un nuevo
paquete ni una nueva trama.

El receptor estima el canal con pilotos, ecualiza, demodula e invierte
aleatorización, entrelazado y codificación de canal. Verifica la integridad,
interpreta la cabecera, decodifica la fuente y reensambla los paquetes. El
control de entrega utiliza CRC y validez de recepción para solicitar reenvíos.
El guion y el manual describen la entrada y salida de cada bloque por separado.

La sección 3.2 del guion especifica las opciones de fuente, tamaño de paquete,
compresión, código corrector, modulación, canal, receptor, pilotos y retransmisiones.
La cabecera y la comprobación CRC32 tienen formato fijo; el código corrector se
selecciona de manera independiente. La información auxiliar de compresión permite reconstruir el diccionario o las
frecuencias necesarias para decodificar. Se genera automáticamente y su coste
se transmite y contabiliza. El retorno actúa sobre la trama pendiente de confirmación.

En **Configuración del sistema**, indica la semilla inicial, el número de
repeticiones y un nombre. **Simular** ejecuta y guarda la simulación.
Elige su nombre en **Resultados** para consultar la reconstrucción, las
métricas y las gráficas. En **Simulaciones realizadas** puedes abrir, descargar
o eliminar simulaciones guardadas. El signo **?** explica cada campo y
**Guía** muestra el manual completo.

## Métricas

La tasa bruta es la capacidad de la modulación en Mbit/s durante los símbolos
de datos. La tasa útil de aplicación divide los bits originales de paquetes
recuperados íntegramente por el tiempo total de transferencia. Un paquete
retransmitido aporta una sola copia útil. Todos sus intentos cuentan en la
duración. La latencia media por paquete y la duración de la transferencia
se muestran en ms.

Se estudian también errores de bit, paquetes incorrectos o perdidos, latencia,
error de entrenamiento y reconstrucción de imagen. El guion define cada métrica
y su anexo desarrolla un cálculo numérico completo. Para comprobar los límites
se usan las medias de **Medias y dispersión entre semillas** en **Resultados**.
El resumen conjunto calcula los cocientes a partir de los totales.

## Casos de estudio

- **A. Distribución de textos por un enlace de radio.** Seleccionad
  **Quijote de prueba**, extracto continuo de 5056 bytes. **Multitrayecto** con los cuatro coeficientes del guion
  y **Desconocido · caso A**,
  ambos a 10 dB.
  Velocidad fija de 4 Msímbolos/s. PER media ≤0.10, tasa útil media ≥2,20 Mbit/s
  y latencia media por paquete ≤1,50 ms en cada condición.
- **B. Transmisión de imágenes desde una unidad móvil.** Seleccionad
  **Imagen de ejemplo**, carta RGB de 64×64.
  **EVA · perfil publicado** y **Desconocido · caso B**, ambos a 20 dB.
  Comparad dos velocidades entre 1, 2 y 4 Msímbolos/s con el mismo intervalo de
  entrenamiento. Probad otro intervalo a la velocidad elegida y mantened esa
  velocidad al pasar al segundo canal.
  PER media ≤0.02, tasa útil media ≥1,20 Mbit/s y latencia media ≤0,90 ms.
- **C. Transmisión de telemetría con retorno retardado:** tabla de 96 registros,
  1668 bytes, seleccionable como **Telemetría de ejemplo**.
  **EPA · perfil publicado** (250 ns preconfigurados) y
  **Desconocido · caso C**, ambos a 15 dB y 4 Msímbolos/s. Confirmación de
  0,004 ms (16 períodos) y espera de 0,512 ms (2048 períodos) para validar.
  Comparación con 0,008 ms (32 períodos) en EPA. En cada condición, PER media
  ≤0.05, tasa útil media ≥1,80 Mbit/s y latencia media ≤1,625 ms.

**DFE con pilotos** es una opción de recepción en los tres casos. Seleccionad la
longitud del filtro directo con **Longitud M** y el número de decisiones
anteriores usadas para cancelar ecos con **Taps DFE**. Podéis incluirlo como
alternativa a un ecualizador lineal en una de las comparaciones del receptor.

Los tres casos utilizan CRC/ARQ con hasta tres retransmisiones permitidas.
En A se introducen 16 períodos de ACK/NACK y 32 de espera por intento.
En B el panel fija esos tiempos en 0,008 y 0,016 ms a cualquier velocidad.

Las fuentes, modelos y valores impuestos por cada caso se mantienen durante la
comparación. Las fuentes comunes están en `datos/proyecto_final/`.

## Evaluación experimental

En cada caso encontrad una configuración completa para el primer canal. Para
justificarla, seguid las comparaciones del guion. Cambiad un parámetro por
comparación y mantened los demás. Cuando estudiéis el transmisor, conservad
el estimador y el ecualizador. Los límites se aplican al diseño final. Las
pruebas que incumplan un límite también sirven para decidir qué cambiar.

Probad sólo el diseño seleccionado en el segundo canal. Si cumple, podéis
conservar una configuración común. Si hace falta, ajustad la recepción a
partir de las medidas, manteniendo el transmisor y respetando las
condiciones del caso. Usad las semillas 101–103 para elegir y 901–905 para
validar en ambos canales. Guardad la fuente, la configuración y los resultados.

## Informe y presentación

El informe técnico presenta los requisitos, configuraciones, estudios, resultados,
decisiones y validación de cada caso, además de una comparación entre los tres.
Se entregan el PDF, el enlace al repositorio, los ensayos completos de las
configuraciones principales y un resumen del resto de simulaciones. Los
resultados están excluidos de Git por defecto. Conservad las carpetas locales y
los CSV que respaldan el informe. El ZIP del panel es opcional y contiene las
gráficas y el JSON de las simulaciones marcadas.
Todos los integrantes deben poder reproducirlos y preparar su presentación oral.
