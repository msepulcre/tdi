# Proyecto final: dos encargos de ingeniería

Se entrega una base completa común para diseñar, medir y defender dos enlaces.
El guion LaTeX/PDF proporcionado por el profesor contiene los contratos y la
explicación resuelta de la cadena y su contabilidad, con un diagrama de bloques.
El trabajo se organiza como una memoria de diseño, sin un cuestionario por temas.

## Repositorio y puesta en marcha

Este curso, un integrante crea un único repositorio privado desde la plantilla
`msepulcre/tdi` en la versión completa que confirme el profesor. Invita a los
otros dos integrantes y al profesor (`msepulcre`); todos clonan ese repositorio.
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

## Evidencia y entrega

Usar semillas 101–103 para explorar y 901–905 para comprobar los diseños
congelados. Justificar cada decisión con hipótesis, comparación, resultados y
alternativa descartada; no es necesario un barrido exhaustivo de todos los bloques.
El informe tiene dos capítulos de diseño y una comparación entre encargos.
Conservar configuraciones, fuentes, CSV, figuras y versiones; los resultados
locales se excluyen de Git por defecto, por lo que también se entregan los ZIP
por el medio indicado por el profesor. Los tres integrantes deben poder reproducir
la solución y preparar su posible defensa oral.
