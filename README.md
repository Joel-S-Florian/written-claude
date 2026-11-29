# Written para Claude Code

Plugin para escribir novelas y sagas con **control determinista**: la verdad del universo vive en archivos (sucesos, personajes, relaciones, lugares), no en la memoria de la IA. En cada mensaje un hook inyecta la línea temporal del libro activo, el grafo de personajes y los documentos relevantes; unas herramientas (`written.py`) consultan y auditan los datos por código.

![Cómo funciona Written](docs/flujo.svg)

## Requisitos
- Claude Code (terminal o pestaña Code de Claude Desktop) con un plan que lo incluya.
- Python 3 en el PATH (`python --version`). Solo usa la biblioteca estándar.

## Instalación
```
/plugin marketplace add Joel-S-Florian/written-claude
/plugin install written@written
```
(También sirve una ruta local: `/plugin marketplace add C:\ruta\written-claude`.)

## Uso
1. `/nuevo-universo C:\ruta\MiUniverso Mi Universo` crea la estructura.
2. Abre Claude Code **dentro** de esa carpeta. Fuera de un universo el hook no hace nada.
3. Escribe normal. Comandos: `/libro L2`, `/escribir cap-03`, `/auditar`, `/compactar`, `/importar`.

Ejemplo real sobre el universo de `example/` (que trae dos errores plantados, y el auditor los encuentra):

![Ejemplo de uso](docs/ejemplo.svg)

## Estructura de un universo
```
MiUniverso/
├── written.json            # nombre, libro activo, radio de ventana
├── universo/README.md      # sinopsis, reglas, sistemas de poder, tono
├── universo/documentos/    # plantillas y notas (índice por secciones en cada turno)
├── libros/L1/README.md     # un libro = una sesión de trabajo
├── libros/L1/RESUMEN.md    # memoria compactada del libro
├── datos/                  # sucesos.json · relaciones.json · lugares.json
├── personajes/*.md         # ficha base, detalle, secretos, estado por libro
├── referencias/            # material importado
└── escritos/               # prosa
```
Formatos en `skills/written/formatos.md`. Un universo de ejemplo (con dos errores plantados) está en `example/`.

## Exportar e importar
- `exportar` empaqueta todo el universo en un `.zip` (o `--json`, un único `.written.json` portable, imágenes incluidas en base64).
- `importar ARCHIVO --destino CARPETA` lo restaura; no sobrescribe archivos existentes salvo con `--forzar` y rechaza rutas que se salgan de la carpeta destino.
- Para material suelto (notas, texto extraído de otros sitios) usa `/importar` dentro de Claude.

## Prueba
`python tests/test_written.py`

## Límites conocidos
- El aislamiento entre libros es por contexto y reglas, no por permisos duros.
- La detección de muertes usa el campo `muere`, no texto libre.
- Las plantillas de `templates/` son notas del autor: revisa su origen y licencia antes de redistribuirlas.
