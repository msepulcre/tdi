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

Los comandos del README se ejecutan en una consola desde la raíz del repositorio.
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
y su anexo desarrolla un cálculo numérico completo.

## Casos de estudio

- **A. Transmisión de mensajes mediante un enlace satelital:** texto común,
  canal `[1, 0.35+0.15j]`, Es/N0=8, 10 y 12 dB. En cada condición:
  PER media ≤0.10, tasa útil ≥0.20 bits originales/período y latencia media
  por paquete ≤6000 períodos. Confirmación 16; espera 32.
- **B. Transmisión de imágenes en un canal desconocido:** carta RGB de 64×64,
  canales oculto fijo y lento a 10 dB. En cada condición: PER media ≤0.10,
  tasa útil ≥0.25 y latencia media ≤6000. Confirmación 16; espera 32.
  Se caracteriza el receptor y se realiza un ensayo adicional con EPA o EVA.
- **C. Transmisión de telemetría con retorno retardado:** tabla de 96 registros,
  1668 bytes, seleccionable como **Telemetría de ejemplo**. Canal plano a 8 dB;
  confirmación 16 y espera de 32 o 2048. CRC y 0–3 retransmisiones.
  En cada condición: PER media ≤0.05, tasa útil ≥0.35 y latencia media ≤6500.

Las fuentes, modelos y valores impuestos por cada caso se mantienen durante la
comparación. Las fuentes comunes están en `datos/proyecto_final/`.

## Evaluación experimental

Se comparan al menos tres configuraciones completas por caso. Se realiza una
comparación controlada de dos parámetros, un análisis de la aportación de un
bloque y el dimensionado de un parámetro de coste. Se estudian como mínimo
8 configuraciones distintas en A, 10 en B y 8 en C, reutilizables entre análisis.
Los cambios de semilla o de campos inactivos no aumentan el recuento.

Se usan 101–103 para el estudio de configuraciones y 901–905 para validar la
selección final en cada condición. Un cambio posterior requiere declarar el
rediseño y utilizar semillas nuevas. Se conserva fuente, configuración,
recuentos, semillas y archivos de resultados.

## Informe y presentación

El informe técnico presenta los requisitos, configuraciones, estudios, resultados,
decisiones y validación de cada caso, además de una comparación entre los tres.
Se entregan el PDF, el enlace al repositorio, los ensayos completos de las
configuraciones principales y un resumen del resto de simulaciones. Los
resultados están excluidos de Git por defecto; se conservan los ZIP y CSV.
Todos los integrantes deben poder reproducirlos y preparar su presentación oral.
