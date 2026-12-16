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

La tasa útil G, llamada goodput en los archivos, es el número de bits originales
de paquetes recuperados completamente dividido por los períodos de símbolo
consumidos en toda la transferencia. Un paquete retransmitido sólo aporta una
copia útil al numerador; todos sus intentos cuentan en la duración.

Se estudian también errores de bit, paquetes incorrectos o perdidos, latencia,
error de entrenamiento y reconstrucción de imagen. El guion define cada métrica
y su anexo desarrolla un cálculo numérico completo. Para comprobar los límites
se usan las medias de **Medias y dispersión entre semillas** en **Resultados**.
El resumen conjunto calcula los cocientes a partir de los totales.

## Casos de estudio

- **A. Transmisión de mensajes mediante un enlace satelital.** Seleccionad
  **Quijote de prueba**. **Multitrayecto** con los cuatro coeficientes del guion
  y **Desconocido · caso A**,
  ambos a 10 dB.
  PER media ≤0.10, tasa útil media ≥0.55 bits originales/período y latencia
  media por paquete ≤6000 períodos en cada condición.
- **B. Transmisión de imágenes desde una unidad móvil.** Seleccionad
  **Imagen de ejemplo**, carta RGB de 64×64.
  **EVA · perfil publicado** (500 ns preconfigurados) y **Desconocido · caso B**,
  ambos a 20 dB. Ajustad el entrenamiento para seguir la variación del segundo canal.
  PER media ≤0.02,
  tasa útil media ≥0.45 y latencia media ≤3000.
- **C. Transmisión de telemetría con retorno retardado:** tabla de 96 registros,
  1668 bytes, seleccionable como **Telemetría de ejemplo**.
  **EPA · perfil publicado** (250 ns preconfigurados) y
  **Desconocido · caso C**, ambos a 15 dB. Confirmación de 16 períodos y espera de
  2048 para validar; comparación con 32 en EPA.
  En cada condición: PER media ≤0.05, tasa útil media ≥0.45 y latencia media ≤6500.

**DFE con pilotos** es una opción de recepción en los tres casos. Seleccionad la
longitud del filtro directo con **Longitud M** y el número de decisiones
anteriores usadas para cancelar ecos con **Taps DFE**. Podéis incluirlo como
alternativa a un ecualizador lineal en una de las comparaciones del receptor.

Los tres casos utilizan CRC/ARQ con hasta tres retransmisiones permitidas.
En A y B se cobra un ACK/NACK de 16 períodos y una espera de 32 por intento.

Las fuentes, modelos y valores impuestos por cada caso se mantienen durante la
comparación. Las fuentes comunes están en `datos/proyecto_final/`.

## Evaluación experimental

Por caso se ejecutan ocho series de exploración. En el canal de referencia
se hacen cuatro combinaciones de dos parámetros y una comparación controlada
adicional. En el canal desconocido se prueba primero el diseño sin alterar sus ajustes y
luego se comparan dos ajustes basados en las medidas de recepción.

Se usan 101–103 para el estudio de configuraciones y 901–905 para validar la
selección final en cada una de las dos condiciones. Un cambio posterior requiere declarar el
rediseño y utilizar semillas nuevas. Se conserva fuente, configuración,
recuentos, semillas y archivos de resultados.

## Informe y presentación

El informe técnico presenta los requisitos, configuraciones, estudios, resultados,
decisiones y validación de cada caso, además de una comparación entre los tres.
Se entregan el PDF, el enlace al repositorio, los ensayos completos de las
configuraciones principales y un resumen del resto de simulaciones. Los
resultados están excluidos de Git por defecto. Conservad las carpetas locales y
los CSV que respaldan el informe. El ZIP del panel es opcional y contiene las
gráficas y el JSON de las simulaciones marcadas.
Todos los integrantes deben poder reproducirlos y preparar su presentación oral.
