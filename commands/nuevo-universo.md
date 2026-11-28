---
description: Crea un universo Written (carpetas, plantillas y datos vacíos)
argument-hint: <carpeta> [nombre del universo]
---
Crea un universo Written con estos argumentos: $ARGUMENTS

1. Si falta la carpeta o el nombre, pregúntalos.
2. Ejecuta: `python "${CLAUDE_PLUGIN_ROOT}/scripts/written.py" init "<carpeta>" --nombre "<nombre>"`
   (si `${CLAUDE_PLUGIN_ROOT}` aparece sin sustituir, localiza `scripts/written.py` del plugin `written` con Glob bajo `~/.claude/plugins`).
3. Cuéntale al usuario qué se creó y que debe abrir Claude Code **dentro** de esa carpeta.
