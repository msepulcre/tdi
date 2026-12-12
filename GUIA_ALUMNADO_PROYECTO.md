# Proyecto final: tres encargos de ingeniería

Se entrega una base completa común para diseñar, medir y defender tres enlaces.
El guion LaTeX/PDF proporcionado por el profesor contiene los contratos y la
explicación resuelta de la cadena y su contabilidad, con un diagrama de bloques.
El trabajo se organiza como una memoria de diseño, sin un cuestionario por temas.

## Repositorio y puesta en marcha

Este curso, un integrante de cada equipo crea un repositorio privado desde la plantilla
`msepulcre/tdi` en la versión completa que confirme el profesor. Invita a los
demás integrantes y al profesor (`msepulcre`); todos clonan ese repositorio.
Se conservan los repositorios anteriores sin copiar sus funciones encima de la
base común. Las invitaciones se aceptan antes de colaborar.

Comprobar el entorno y las pruebas según README; abrir el panel local y reproducir
el ejemplo resuelto de contabilidad en la sesión guiada. Los signos **?** explican
cada campo y métrica; **Guía** permite consultar y descargar el manual HTML.
Las fuentes comunes están en `datos/proyecto_final/`.

## Encargo A: archivo de una estación científica

Proponer un único perfil para descargar el texto de prueba por el enlace
satelital simplificado. Canal propio fijo `[1, 0.35+0.15j]`, offset cero y
Es/N0 de 8, 10 y 12 dB: en cada punto, PER media ≤0.10, goodput ≥0.20 y
latencia media por paquete ≤6000 símbolos. ACK/NACK 16; espera 32.
Comparar al menos tres diseños completos y elegir según eficiencia de ocupación,
integridad y latencia. El relato no añade órbita, propagación espacial ni un
estándar RF que el simulador no modele.

## Encargo B: inspección con imágenes

Transmitir la carta RGB de 64×64 por Oculto fijo y Oculto cambio lento,
a Es/N0=10 dB: en cada escenario, PER media ≤0.10, goodput ≥0.25 y latencia
media por paquete ≤6000 símbolos. ACK/NACK 16; espera 32.
Proponer un perfil común o dos modos previamente definidos, caracterizar el
receptor con observaciones y comparar al menos tres propuestas completas.
Mostrar una degradación y su recuperación, distinguiendo corrupción y borrados.
Emitir además un dictamen de transferencia a EPA o EVA, adaptando el diseño si
procede; no se exige allí cumplir el contrato de los ocultos.

## Encargo C: telemetría con confirmación tardía

Seleccionar **Telemetría de ejemplo** para transmitir `telemetria_prueba.csv`
(96 registros sintéticos, 1668 bytes) como texto,
por canal plano h=1, offset cero y Es/N0=8 dB. CRC/ARQ con 0–3 reintentos;
ACK/NACK 16 y espera impuesta de 32 o 2048 símbolos. En cada retorno:
PER media ≤0.05, goodput ≥0.35 y latencia media ≤6500 símbolos.
Diseñar la emisión y las políticas de reintento, relacionando compresión,
paquete, redundancia y coste de intentos fallidos. Comparar 0, 1 y 3 reintentos
con una protección que muestre pérdidas y contrastar otra más robusta.
Predecir el coste del retorno largo a partir de los intentos del corto.

## Expediente mínimo de diseño

Para cada caso: al menos tres arquitecturas plausibles, un estudio controlado
2×2 de decisiones relacionadas, retirada o simplificación de una función,
dimensionado con una frontera de prestaciones y aceptación independiente.
En A, estudiar compresión×bloque; en B, pilotos×intervalo; en C,
compresión×bloque bajo retorno caro. Una retirada que no perjudique exige
reconsiderar su necesidad, sin inventar beneficios.

Conservar al menos 8 configuraciones distintas en A, 10 en B y 8 en C;
pueden reutilizarse entre estudios, con tres semillas en comparaciones ruidosas.
Variar sólo una semilla, un campo inactivo o las condiciones obligatorias de
aceptación no aumenta el recuento. Un error de validación del formulario tampoco
es una frontera de prestaciones. Encontrar un preajuste que cumpla no sustituye
esta evidencia; un preajuste sí puede ser la solución final si se justifica.

## Evidencia y entrega

Usar semillas 101–103 para explorar y 901–905 para comprobar los diseños
congelados. Justificar cada decisión con hipótesis, comparación, resultados y
alternativa descartada; no es necesario un barrido exhaustivo de todos los bloques.
El informe tiene tres capítulos de diseño y una comparación entre encargos.
Conservar configuraciones, fuentes, CSV, figuras y versiones; los resultados
locales se excluyen de Git por defecto, por lo que también se entregan los ZIP
por el medio indicado por el profesor. Todos los integrantes deben poder reproducir
la solución y preparar su posible defensa oral.

Carga orientativa total: 18–24 horas por integrante además de la sesión, distribuidas entre los tres casos, el análisis, el informe y la defensa; no tres proyectos completos de esa duración. El guion detalla la planificación.
