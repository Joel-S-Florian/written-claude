# Formatos de datos

El autor **nunca escribe ni lee números internos**: el tiempo se expresa con el orden del archivo, fechas y referencias a otros sucesos; las relaciones, con palabras.

## written.json
```json
{ "nombre": "Mi universo", "libro_activo": "L1", "radio": 2 }
```

## datos/sucesos.json (lista)
```json
{ "id": "s_041", "libros": ["L1", "L2"], "escena": "4.5", "fecha": "2012-06",
  "cuando": "durante el torneo", "etiquetas": ["guerra", "romance-mara"],
  "lugar": "observatorio", "espacio": "Torre norte",
  "titulo": "Llegada de Mara", "descripcion": "…",
  "personajes": ["mara", "kael"], "muere": ["kael"],
  "despues_de": "s_040", "a_la_vez": "s_039" }
```
**Orden (la línea maestra la calcula el código):**
1. **El orden del archivo es el orden de la historia.** Para insertar un suceso, ponlo justo después de su predecesor en el archivo.
2. `fecha` (opcional): `"1975"`, `"2012-06"` o `"2013-03-14"`. Una fecha reordena respecto a otras fechas; una fecha con día igual a otra las vuelve simultáneas. Cualquier otro formato (`"Año 413"`) solo se muestra; para eso usa `cuando` (texto libre).
3. `despues_de` (opcional): suceso (id, escena o título) que debe ir antes, aunque esté en otro libro.
4. `a_la_vez` (opcional): suceso con el que ocurre al mismo tiempo. Solo los simultáneos pueden dar "ubicuidad imposible" (mismo personaje en dos lugares).
- Si el archivo, las fechas y los "después de" se contradicen, `auditar` avisa "Orden contradictorio".

**Otros campos:** `id` único y estable; `escena` = etiqueta legible para el autor (`"4.5"`, `"C7a"`); `libros` es lista (un hecho puede pertenecer a varios libros); `etiquetas` = hilos o conceptos (`flashback`/`recuerdo` eximen de "no aparece tras morir"); `lugar` = id de `lugares.json` (opcional) y `espacio` = texto libre (obligatorio si no hay `lugar`); `muere` = ids que mueren aquí. Habla siempre de un suceso por su escena y título, nunca por id.

## datos/relaciones.json (lista de aristas dirigidas)
```json
{ "de": "mara", "a": "kael", "tipo": "hermanos", "mutua": true,
  "cercania": "íntimo", "actitud": "aliado", "estado": "activa", "visible": true,
  "desde_libro": "L1", "desde": "4.2", "hasta": "5.3", "contexto": "…" }
```
- `cercania`: íntimo · cercano · conocido · distante · de oídas.
- `actitud`: aliado · amistoso · neutral · hostil · enemigo.
- `mutua: true` vale en ambos sentidos; sin ella A→B y B→A son aristas distintas (Mara adora a Kael, Kael la desprecia).
- `visible: false` = secreta (no sale en el índice).
- `desde` / `hasta` (opcionales) = suceso (escena, título o id) o fecha. `desde` **incluye** ese suceso; `hasta` es el suceso que **termina** la relación (ya no rige en él). Se consulta con `--en`.

## datos/lugares.json (lista)
`{ "id": "faro", "nombre": "El Faro", "tipo": "Enclave", "parent": "costa-norte", "nota": "distancias o coordenadas", "descripcion": "…" }`

## personajes/<id>.md
Cabecera con `nombre`, `arquetipo`, `alias` (separados por comas) entre `---`, y secciones `## Ficha base`, `## Detalle`, `## Secretos`, `## Estado en L1` (una `## Estado en Lx` por libro). Plantilla: `personajes/_plantilla.md`. El id es el nombre del archivo.

## Carpetas
`universo/` (README y documentos) · `libros/Lx/` (README.md + RESUMEN.md) · `datos/` · `personajes/` · `referencias/` (material importado) · `escritos/` (prosa).
