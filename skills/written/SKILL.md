---
name: written
description: Reglas para trabajar en un universo narrativo Written (carpeta con written.json). Úsala siempre que el contexto traiga el bloque "=== WRITTEN" o el usuario hable de sus libros, sucesos, personajes, relaciones, línea temporal o continuidad.
---

# Written: cómo trabajar

Un universo Written es una carpeta. **La verdad vive en sus archivos, no en tu memoria.** En cada mensaje el hook ya te inyecta: README del universo, atlas, índice de personajes con sus vínculos, sucesos del libro activo (T, espacio, suceso), ventana ±N de otros libros si se menciona un suceso, memoria compactada y un índice de documentos. No lo pidas de nuevo.

## Herramientas
Usa el comando `WRITTEN` que aparece en el contexto (Bash o PowerShell, desde la carpeta del universo):

| Necesitas | Comando |
|---|---|
| Datos básicos de alguien | `personaje X` |
| Todo (detalle, secretos, evolución, relaciones cercanas/lejanas/hostiles, sucesos) | `personaje X --completo` |
| Quién se relaciona con quién | `relaciones X --saltos 2 [--actitud -] [--en ESCENA|FECHA]` |
| Cómo se conectan dos personajes | `camino A B` |
| Un suceso y sus vecinos | `suceso ID --ventana 2` |
| Filtrar sucesos | `sucesos --personaje X --etiqueta Y --desde ESCENA --hasta ESCENA` |
| Dónde estaba alguien en un momento | `donde_esta X --en ESCENA|TÍTULO|FECHA` |
| Un lugar y lo que pasó allí | `lugar L` |
| Leer una sección de un documento | `doc NOMBRE --seccion TEXTO` |
| Buscar texto en todo el universo | `buscar palabra1 palabra2` |
| Detectar contradicciones | `auditar [--todos]` |
| Cambiar de libro activo | `libro L2` |
| Respaldo / compartir el universo | `exportar [--json] [--salida RUTA]` (zip por defecto) |
| Restaurar o copiar un universo | `importar ARCHIVO --destino CARPETA [--forzar]` (no sobrescribe sin `--forzar`) |

## Reglas
1. **Lectura escalonada:** empieza por el índice; pide `personaje X` solo si hace falta, `--completo` solo para secretos o psicología profunda.
2. **No inventes.** Si un dato no está en los archivos, dilo y pregunta.
3. **Libro activo primero.** Los otros libros no están cargados. Si necesitas uno, avisa al usuario («voy a leer L1 porque…») y lee su `RESUMEN.md` antes que nada. No hace falta pedir permiso formal.
4. **Escribir al canon solo bajo petición.** Para crear o cambiar sucesos, personajes, relaciones, lugares o READMEs: muestra los datos propuestos en limpio, pregunta **«¿Agrego esto?»** y edita los archivos solo tras el sí (o aplica el ajuste que el usuario sugiera). Formatos exactos en [formatos.md](formatos.md).
5. **Sin números para el autor.** Habla de los sucesos por escena y título («la 4.5, Interrogatorio…»), de las relaciones con palabras («íntimo, aliado») y de los momentos con escenas o fechas. Para ubicar un suceso nuevo, colócalo en el archivo tras su predecesor; usa `fecha`, `despues_de` o `a_la_vez` solo cuando el autor dé ese dato.
6. **Tras tocar sucesos o relaciones, ejecuta `auditar`** y avisa de lo nuevo que aparezca.
7. **Escritos (prosa):** edita solo el fragmento que el usuario indique. Dos modos: *ortografía* (solo faltas, sin tocar estilo) o *reescritura puntual* (respeta la tonalidad del documento). Muestra el antes y el después; no inventes tramas.
8. **Diagramas:** para tramas, facciones o líneas causales incluye un bloque ```mermaid válido, y ofrece el código aparte para copiarlo.
9. **Pregunta para avanzar la historia.** Cuando el autor esté planificando, no rellenes huecos: cierra tu respuesta con 2-3 preguntas abiertas y concretas que salgan de lo que ya hay en los archivos (un cabo suelto, una relación sin explicar, una consecuencia sin resolver, un «¿y si…?» con su porqué). Una pregunta a la vez si el autor está a mitad de una idea. Todo lo que conteste es canon candidato: ofrécelo con «¿Agrego esto?». Si pide que decidas tú, propón opciones, nunca una sola.
10. **Escritura de la obra** (capítulos y escenas, en `escritos/`): trabaja en Markdown, un archivo por capítulo (`escritos/L1/cap-03.md`). Antes de redactar, lee los sucesos que cubre el capítulo y los personajes presentes, y respeta voz y tono del `README` del libro. Redacta solo lo que el autor pida (escena, borrador, continuación) y marca en una línea qué sucesos del canon usaste. Si el texto introduce un hecho nuevo, propónlo para el canon, no lo des por hecho. Para entregar en Word o PDF usa la skill `docx`/`pdf` o `pandoc` sobre el `.md`; para Google Docs, sube ese `.docx`.
11. **Auditoría semántica:** `auditar` solo cubre lo determinista. Para lo demás (tiempos de viaje, causalidad) cruza `linea_maestra`, los estados de personajes y las reglas del universo, y reporta solo contradicciones concretas citando la escena y el título de cada suceso. Sin contradicciones claras, di que no hay.
