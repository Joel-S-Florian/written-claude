---
description: Importa material (p. ej. lo extraído de un proyecto de Claude) al universo
argument-hint: <archivo o texto pegado>
---
Material a importar: $ARGUMENTS

1. Léelo (archivo o texto pegado) y propón un **plan** en tabla: qué irá a `personajes/*.md`, `datos/sucesos.json`, `datos/relaciones.json`, `datos/lugares.json`, `universo/documentos/` o `referencias/importado/` (lo que no encaje, textual).
2. Respeta los formatos de la skill `written` (formatos.md). Asigna ids estables y marca como pendiente lo "inferido" o dudoso.
3. Espera el visto bueno del usuario; luego escribe los archivos (cada edición mostrará su diff).
4. Al terminar ejecuta `WRITTEN auditar --todos` y reporta.
