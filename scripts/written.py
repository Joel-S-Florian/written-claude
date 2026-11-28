#!/usr/bin/env python3
"""Written: herramientas deterministas para universos narrativos. Solo biblioteca estandar."""
import argparse, base64, datetime, heapq, json, os, re, sys, unicodedata, zipfile
from pathlib import Path

SELF = Path(__file__).resolve()
PLUGIN = SELF.parent.parent
WRITTEN = f'python "{SELF.as_posix()}"'
CERC = {'íntimo': 5, 'cercano': 4, 'conocido': 3, 'distante': 2, 'de oídas': 1}
ACT = {'aliado': 2, 'amistoso': 1, 'neutral': 0, 'hostil': -1, 'enemigo': -2}
INF = float('inf')


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def norm(s):
    return unicodedata.normalize('NFD', str(s).lower()).encode('ascii', 'ignore').decode().strip()


def natkey(s):
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', s)]


def rj(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as e:
        raise ValueError(f'JSON inválido en {path.name}: {e}')


def find_root(start):
    for d in [start, *start.parents]:
        if (d / 'written.json').is_file():
            return d
    return None


def scale(v, table, default):
    """Palabra de la escala (o número ya dado) -> número interno."""
    if isinstance(v, int):
        return v
    return {norm(k): n for k, n in table.items()}.get(norm(v), default)


def word(n, table):
    return next((k for k, x in table.items() if x == n), str(n))


FECHA = re.compile(r'\s*(-?\d{3,4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?\s*$')


def parse_fecha(s):
    """'1975' / '2012-06' / '2013-03-14' -> (inicio, fin, precisa_al_dia). Otro formato -> None (solo texto)."""
    m = FECHA.match(str(s))
    if not m:
        return None
    y, mo, d = int(m[1]), m[2] and int(m[2]), m[3] and int(m[3])
    return (y, mo or 1, d or 1), (y, mo or 12, d or 31), bool(d)


def parse_pj(f):
    """Personaje en markdown: cabecera `---` con clave: valor y secciones `## `."""
    txt = f.read_text(encoding='utf-8')
    meta, body = {}, txt
    m = re.match(r'\s*---\n(.*?)\n---\n?(.*)', txt, re.S)
    if m:
        for ln in m.group(1).splitlines():
            if ':' in ln:
                k, v = ln.split(':', 1)
                meta[k.strip().lower()] = v.strip()
        body = m.group(2)
    secs = {}
    for part in re.split(r'^## ', body, flags=re.M)[1:]:
        h, _, c = part.partition('\n')
        secs[norm(h)] = c.strip()
    return {'id': f.stem, 'nombre': meta.get('nombre', f.stem), 'arquetipo': meta.get('arquetipo', ''),
            'alias': [a.strip() for a in meta.get('alias', '').split(',') if a.strip()], 'secs': secs}


class U:
    def __init__(s, root):
        s.root, s.problems = root, []
        s.cfg = rj(root / 'written.json', {})
        ld = root / 'libros'
        s.libros = sorted((p.name for p in ld.iterdir() if p.is_dir()), key=natkey) if ld.is_dir() else []
        s.sucesos = rj(root / 'datos/sucesos.json', [])
        s.rels = rj(root / 'datos/relaciones.json', [])
        s.lugares = {l['id']: l for l in rj(root / 'datos/lugares.json', [])}
        s.pj = {}
        pd = root / 'personajes'
        if pd.is_dir():
            for f in sorted(pd.glob('*.md')):
                if not f.name.startswith('_'):
                    s.pj[f.stem] = parse_pj(f)
        s._order()
        s.master = sorted(s.sucesos, key=lambda e: (e['_g'], e['_i']))
        for r in s.rels:
            r['_c'], r['_a'] = scale(r.get('cercania'), CERC, 3), scale(r.get('actitud', r.get('polaridad')), ACT, 0)
            for k in ('desde', 'hasta'):
                r['_' + k] = None
                if r.get(k):
                    try:
                        r['_' + k] = s.pos(r[k])
                    except ValueError as ex:
                        s.problems.append(('media', 'Referencia inválida en una relación', f"{r.get('de')}→{r.get('a')} ({k}): {ex}", ''))

    # --- orden de la línea maestra: el orden del archivo manda; fechas y "después de" lo ajustan ---
    def find_ev(s, ref):
        n = norm(ref)
        for key in ('id', 'escena'):
            hit = [e for e in s.sucesos if norm(e.get(key, '')) == n]
            if len(hit) == 1:
                return hit[0]
        hit = [e for e in s.sucesos if n and n in norm(e.get('titulo', ''))]
        if len(hit) == 1:
            return hit[0]
        raise ValueError(f'Suceso "{ref}": ' + ('ambiguo: ' + ', '.join(e['id'] for e in hit) if hit else 'no encontrado'))

    def _order(s):
        ev, n = s.sucesos, len(s.sucesos)
        for i, e in enumerate(ev):
            e['libros'] = [e['libros']] if isinstance(e.get('libros'), str) else e.get('libros', [])
            e['_i'], e['_f'] = i, parse_fecha(e['fecha']) if e.get('fecha') else None
            if e.get('fecha') and not e['_f']:
                s.problems.append(('baja', 'Fecha no reconocida (solo se muestra, no ordena)', f"[{e['id']}] {e['fecha']}", 'usa AAAA, AAAA-MM o AAAA-MM-DD'))
        par = list(range(n))

        def find(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                par[max(ra, rb)] = min(ra, rb)

        def ref(e, key):
            try:
                return s.find_ev(e[key])['_i']
            except ValueError as ex:
                s.problems.append(('media', f'Referencia inválida en "{key}"', f"[{e['id']}]: {ex}", ''))

        for e in ev:
            if e.get('a_la_vez') and (j := ref(e, 'a_la_vez')) is not None:
                union(e['_i'], j)
        day = {}
        for e in ev:
            if e['_f'] and e['_f'][2]:
                union(e['_i'], day.setdefault(e['_f'][0], e['_i']))
        edges = set()
        for e in ev:
            if e.get('despues_de') and (j := ref(e, 'despues_de')) is not None:
                edges.add((find(j), find(e['_i'])))
        dated = [e for e in ev if e['_f']]
        edges |= {(find(a['_i']), find(b['_i'])) for a in dated for b in dated if a['_f'][1] < b['_f'][0]}
        edges = {(a, b) for a, b in edges if a != b}
        nodes = sorted({find(i) for i in range(n)})
        indeg, succ = {g: 0 for g in nodes}, {g: [] for g in nodes}
        for a, b in edges:
            succ[a].append(b)
            indeg[b] += 1
        heap, order = [g for g in nodes if not indeg[g]], []
        heapq.heapify(heap)
        while heap:
            g = heapq.heappop(heap)
            order.append(g)
            for h in succ[g]:
                indeg[h] -= 1
                if not indeg[h]:
                    heapq.heappush(heap, h)
        if len(order) < len(nodes):
            left = sorted(set(nodes) - set(order))
            s.problems.append(('alta', 'Orden contradictorio', 'El orden del archivo, las fechas o los "después de" se contradicen',
                               'sucesos implicados: ' + ', '.join(ev[g]['id'] for g in left)))
            order += left
        rank = {g: k for k, g in enumerate(order)}
        for e in ev:
            e['_g'] = rank[find(e['_i'])]

    def pos(s, ref):
        """Posición en la línea maestra de un suceso (id, escena, título) o de una fecha (AAAA[-MM[-DD]])."""
        f = parse_fecha(ref) if re.fullmatch(r'\s*-?\d{3,4}(-\d{1,2}){0,2}\s*', str(ref)) else None
        if f:
            before = [e['_g'] for e in s.sucesos if e['_f'] and e['_f'][1] < f[0]]
            return max(before) + 0.5 if before else -0.5
        return s.find_ev(ref)['_g']

    def book(s):
        return s.cfg.get('libro_activo') or (s.libros[0] if s.libros else '')

    def name(s, pid):
        return s.pj[pid]['nombre'] if pid in s.pj else pid

    def find_pj(s, q):
        n = norm(q)
        if q in s.pj:
            return s.pj[q]
        exact = [p for p in s.pj.values() if n in [norm(p['nombre'])] + [norm(a) for a in p['alias']]]
        part = [p for p in s.pj.values() if n and (n in norm(p['nombre']) or any(n in norm(a) for a in p['alias']))]
        hit = exact or part
        if len(hit) == 1:
            return hit[0]
        die(f'Personaje "{q}": ' + ('ambiguo: ' + ', '.join(p['id'] for p in hit) if hit else 'no encontrado. Disponibles: ' + ', '.join(s.pj)))

    def edges(s, pid, pos=None, secretas=True):
        out = []
        for r in s.rels:
            if pos is not None and ((r['_desde'] is not None and pos < r['_desde']) or (r['_hasta'] is not None and pos >= r['_hasta'])):
                continue
            if not secretas and r.get('visible') is False:
                continue
            if r.get('mutua') and pid in (r['de'], r['a']):
                out.append((r['a'] if r['de'] == pid else r['de'], r, '↔'))
            elif r['de'] == pid:
                out.append((r['a'], r, '→'))
            elif r['a'] == pid:
                out.append((r['de'], r, '←'))
        return out

    def place(s, e):
        if e.get('lugar') in s.lugares:
            return s.lugares[e['lugar']]['nombre']
        return e.get('espacio', '') or e.get('lugar') or '(sin espacio)'


# ---------- formato ----------
def fmt_ev(u, e):
    when = ' · '.join(x for x in (e.get('escena', ''), str(e.get('fecha', '')), e.get('cuando', '')) if x) or e['id']
    et = ' #' + ' #'.join(e['etiquetas']) if e.get('etiquetas') else ''
    pj = ', '.join(u.name(p) for p in e.get('personajes', []))
    return f"[{e['id']}] {when} | {'+'.join(e['libros'])} | {u.place(e)} | {e.get('titulo', '')}: {e.get('descripcion', '')} | Pj: {pj}{et}"


def fmt_edge(u, other, r, d):
    extra = (' (secreta)' if r.get('visible') is False else '') + (f" [{r['estado']}]" if r.get('estado') not in (None, 'activa') else '')
    return f"{u.name(other)}[{other}] — {r.get('tipo', '?')} {d}, {word(r['_c'], CERC)}, {word(r['_a'], ACT)}{extra}"


def relation_groups(u, pid, pos=None, secretas=True):
    names = ('Cercanas (íntimo, cercano)', 'Conocidas', 'Lejanas (distante, de oídas)', 'Hostiles (hostil, enemigo)')
    direct, g = {}, {k: [] for k in names}
    for o, r, d in u.edges(pid, pos, secretas):
        direct.setdefault(o, []).append(r)
        g[names[0] if r['_c'] >= 4 else names[1] if r['_c'] == 3 else names[2]].append(fmt_edge(u, o, r, d))
        if r['_a'] < 0:
            g[names[3]].append(fmt_edge(u, o, r, d))
    ind = []
    for o, rs in direct.items():
        if max(r['_c'] for r in rs) < 3:
            continue
        for o2, r2, _ in u.edges(o, pos, secretas):
            if o2 != pid and o2 not in direct and not any(o2 in x for x in ind):
                ind.append(f"{u.name(o2)}[{o2}] vía {u.name(o)}[{o}] ({r2.get('tipo', '?')}, {word(r2['_a'], ACT)})")
    g['Indirectas (2 saltos, vía vínculos conocidos o más)'] = ind
    out = []
    for k, v in g.items():
        if v:
            out += [f'{k}:'] + [f'  - {x}' for x in v]
    return out or ['(sin relaciones registradas)']


# ---------- comandos de consulta ----------
def sec(p, k):
    return p['secs'].get(norm(k), '')


def cmd_personaje(u, a):
    p, book = u.find_pj(a.q), a.libro or u.book()
    out = [f"== {p['nombre']} [{p['id']}] — {p['arquetipo']}"]
    if p['alias']:
        out.append('Alias: ' + ', '.join(p['alias']))
    out += ['', '### Ficha base', sec(p, 'Ficha base') or '(vacía)', '', f'### Estado en {book}',
            sec(p, f'Estado en {book}') or '(sin registro en este libro)']
    if a.completo:
        for k in ('Detalle', 'Secretos'):
            out += ['', f'### {k}', sec(p, k) or '(vacío)']
        for k, v in p['secs'].items():
            if k.startswith('estado en ') and k != norm(f'Estado en {book}'):
                out += ['', f'### {k}', v]
        out += ['', '### Relaciones'] + relation_groups(u, p['id'])
        evs = [fmt_ev(u, e) for e in u.master if p['id'] in e.get('personajes', [])]
        out += ['', '### Sucesos'] + (evs or ['(ninguno)'])
    else:
        out += ['', '### Relaciones cercanas'] + relation_groups(u, p['id'], secretas=False)[:6]
        out.append('(usa --completo para detalle, secretos, evolución y sucesos)')
    print('\n'.join(out))


def cmd_relaciones(u, a):
    pid = u.find_pj(a.q)['id']
    pos = u.pos(a.en) if a.en else None
    seen, front, printed = {pid}, [pid], set()
    for hop in range(1, a.saltos + 1):
        lines, nxt = [], []
        for x in front:
            for o, r, d in u.edges(x, pos):
                if (a.actitud == '+' and r['_a'] <= 0) or (a.actitud == '-' and r['_a'] >= 0) or r['_c'] < scale(a.min_cercania, CERC, 1):
                    continue
                if id(r) in printed:
                    continue
                printed.add(id(r))
                lines.append(f'  desde {u.name(x)}: ' + fmt_edge(u, o, r, d))
                if o not in seen:
                    seen.add(o)
                    nxt.append(o)
        print(f'-- Salto {hop}:')
        print('\n'.join(lines) or '  (nada)')
        front = nxt


def cmd_camino(u, a):
    s, t = u.find_pj(a.a)['id'], u.find_pj(a.b)['id']
    pos = u.pos(a.en) if a.en else None
    dist, prev, pq = {s: 0}, {}, [(0, s)]
    while pq:
        dd, x = heapq.heappop(pq)
        if x == t:
            break
        if dd > dist.get(x, INF):
            continue
        for o, r, d in u.edges(x, pos, secretas=a.secretas):
            nd = dd + 6 - r['_c']
            if nd < dist.get(o, INF):
                dist[o], prev[o] = nd, (x, r, d)
                heapq.heappush(pq, (nd, o))
    if t not in prev and s != t:
        print(f'Sin conexión conocida entre {u.name(s)} y {u.name(t)}.')
        return
    path, x = [], t
    while x != s:
        p, r, d = prev[x]
        path.append(f"{u.name(p)}: {fmt_edge(u, x, r, d)}")
        x = p
    print(f'Camino {u.name(s)} → {u.name(t)} ({len(path)} saltos):')
    print('\n'.join('  ' + l for l in reversed(path)))


def cmd_suceso(u, a):
    e, r = u.find_ev(a.q), a.ventana
    i, book = u.master.index(e), a.libro or u.book()
    print('ANCLA:', fmt_ev(u, e))
    be = [x for x in u.master if book in x['libros']]
    if e in be:
        j = be.index(e)
        print(f'\nVecinos en el libro {book} (±{r}):')
        for x in be[max(0, j - r):j] + be[j + 1:j + 1 + r]:
            print('  ', fmt_ev(u, x))
    print(f'\nVecinos en la línea maestra (±{r}, todos los libros):')
    for x in u.master[max(0, i - r):i] + u.master[i + 1:i + 1 + r]:
        print('  ', fmt_ev(u, x))


def cmd_sucesos(u, a):
    pid = u.find_pj(a.personaje)['id'] if a.personaje else None
    lo, hi = (u.pos(a.desde) if a.desde else -INF), (u.pos(a.hasta) if a.hasta else INF)
    res = [e for e in u.master
           if (not a.libro or a.libro in e['libros']) and (not pid or pid in e.get('personajes', []))
           and (not a.etiqueta or a.etiqueta in e.get('etiquetas', [])) and (not a.lugar or e.get('lugar') == a.lugar)
           and lo <= e['_g'] <= hi]
    print(f'{len(res)} sucesos')
    print('\n'.join(fmt_ev(u, e) for e in res))


def cmd_donde(u, a):
    pid, p = u.find_pj(a.q)['id'], None
    p = u.pos(a.en)
    evs = [e for e in u.master if pid in e.get('personajes', [])]
    before, after = [e for e in evs if e['_g'] <= p], [e for e in evs if e['_g'] > p]
    print(f'{u.name(pid)} en «{a.en}»:')
    print('  último registrado:', fmt_ev(u, before[-1]) if before else '(ninguno antes de este momento)')
    print('  siguiente:', fmt_ev(u, after[0]) if after else '(ninguno después)')
    dead = [e for e in u.master if pid in e.get('muere', []) and e['_g'] <= p]
    if dead:
        print(f"  ⚠ Constaba como fallecido desde [{dead[0]['id']}] {dead[0].get('titulo', '')}")


def cmd_lugar(u, a):
    n = norm(a.q)
    lid = next((k for k, l in u.lugares.items() if k == a.q or n in norm(l['nombre'])), None)
    if not lid:
        die('Lugar no encontrado. Disponibles: ' + ', '.join(u.lugares))
    l = u.lugares[lid]
    print(f"== {l['nombre']} [{lid}] ({l.get('tipo', '')}) · {l.get('nota', '')}\n{l.get('descripcion', '')}")
    evs = [e for e in u.master if e.get('lugar') == lid]
    print(f'\nSucesos aquí ({len(evs)}):')
    print('\n'.join(fmt_ev(u, e) for e in evs))
    print('\nPersonajes que pasan por aquí:', ', '.join(sorted({u.name(p) for e in evs for p in e.get('personajes', [])})) or '(ninguno)')


def cmd_linea(u, a):
    for e in u.master:
        if not a.libro or a.libro in e['libros']:
            print(fmt_ev(u, e))


def headings(text):
    return [(len(m.group(1)), m.group(2).strip(), m.start()) for m in re.finditer(r'^(#{1,6})\s+(.+)$', text, re.M)]


def doc_files(u):
    return [f for d in ('universo', 'referencias', 'libros', 'escritos') if (u.root / d).is_dir()
            for f in sorted((u.root / d).rglob('*.md'))]


def cmd_doc(u, a):
    n = norm(a.q)
    hits = [f for f in doc_files(u) if n in norm(f.stem) or n in norm(f.relative_to(u.root).as_posix())]
    if len(hits) != 1:
        die('Documento ' + ('ambiguo: ' if hits else 'no encontrado. Disponibles: ') + ', '.join(f.relative_to(u.root).as_posix() for f in (hits or doc_files(u))))
    text = hits[0].read_text(encoding='utf-8')
    hs = headings(text)
    if not a.seccion:
        print(f'{hits[0].relative_to(u.root).as_posix()} — secciones:')
        print('\n'.join('  ' * (lv - 1) + '- ' + t for lv, t, _ in hs) or '(sin encabezados)')
        return
    for i, (lv, t, pos) in enumerate(hs):
        if norm(a.seccion) in norm(t):
            end = next((p for l2, _, p in hs[i + 1:] if l2 <= lv), len(text))
            print(text[pos:end].strip())
            return
    die(f'Sección "{a.seccion}" no encontrada.')


def cmd_buscar(u, a):
    terms, n = [norm(t) for t in a.texto], 0
    for f in sorted(u.root.rglob('*')):
        if not f.is_file() or f.suffix not in ('.md', '.json') or any(x.startswith('.') for x in f.relative_to(u.root).parts):
            continue
        for i, ln in enumerate(f.read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
            if all(t in norm(ln) for t in terms):
                print(f'{f.relative_to(u.root).as_posix()}:{i}: {ln.strip()[:200]}')
                n += 1
                if n >= 40:
                    return


# ---------- auditoria determinista ----------
def audit(u, libro=None):
    A, seen = list(u.problems), set()
    add = lambda sev, tipo, tit, desc='': A.append((sev, tipo, tit, desc))
    for e in u.master:
        if e['id'] in seen:
            add('alta', 'Id duplicado', e['id'])
        seen.add(e['id'])
        for p in e.get('personajes', []) + e.get('muere', []):
            if p not in u.pj:
                add('media', 'Personaje inexistente', f"{p} en [{e['id']}]")
        if e.get('lugar') and e['lugar'] not in u.lugares:
            add('media', 'Lugar inexistente', f"{e['lugar']} en [{e['id']}]")
        if not e.get('lugar') and not e.get('espacio', '').strip():
            add('baja', 'Coordenada incompleta', f"[{e['id']}] sin espacio")
    inv = lambda e: libro is None or libro in e['libros']
    key = lambda e: e.get('lugar') or norm(e.get('espacio', ''))
    groups = {}
    for e in u.master:
        groups.setdefault(e['_g'], []).append(e)
    for es in groups.values():  # simultáneos: "a la vez que" o misma fecha exacta
        for i, a in enumerate(es):
            for b in es[i + 1:]:
                if not (inv(a) or inv(b)) or not key(a) or not key(b) or key(a) == key(b):
                    continue
                for p in set(a.get('personajes', [])) & set(b.get('personajes', [])):
                    add('alta', 'Ubicuidad imposible', f"{u.name(p)} a la vez en {u.place(a)} y {u.place(b)}", f"[{a['id']}] vs [{b['id']}]")
    deaths = {}
    for e in u.master:
        for p in e.get('muere', []):
            deaths.setdefault(p, e)
    for e in u.master:
        for p in e.get('personajes', []):
            d = deaths.get(p)
            if d and e['_g'] > d['_g'] and not {'flashback', 'recuerdo'} & set(e.get('etiquetas', [])) and (inv(e) or inv(d)):
                add('alta', 'Continuidad vital', f"{u.name(p)} aparece tras morir", f"muerte [{d['id']}], aparición [{e['id']}]")
    for r in u.rels:
        for k in ('de', 'a'):
            if r[k] not in u.pj:
                add('media', 'Relación con personaje inexistente', f"{r[k]}")
        if r['de'] == r['a']:
            add('baja', 'Relación consigo mismo', r['de'])
    act = [r for r in u.rels if r.get('estado', 'activa') == 'activa']
    dirs = lambda r: {(r['de'], r['a'])} | ({(r['a'], r['de'])} if r.get('mutua') else set())
    lo = lambda r: -INF if r['_desde'] is None else r['_desde']
    hi = lambda r: INF if r['_hasta'] is None else r['_hasta']
    for i, r in enumerate(act):
        for s in act[i + 1:]:
            # misma dirección: A→B "enemigo" y A→B "aliado" chocan; A→B y B→A pueden diferir
            if dirs(r) & dirs(s) and r['_a'] * s['_a'] < 0 and max(lo(r), lo(s)) < min(hi(r), hi(s)):
                add('media', 'Relaciones contradictorias', f"{u.name(r['de'])}/{u.name(r['a'])}: {r.get('tipo')} vs {s.get('tipo')}")
    return sorted(A, key=lambda x: ['alta', 'media', 'baja'].index(x[0]))


def cmd_auditar(u, a):
    res = audit(u, None if a.todos else (a.libro or u.book()))
    print('Sin inconsistencias deterministas.' if not res else '\n'.join(f'[{s}] {t}: {ti}' + (f'  ({d})' if d else '') for s, t, ti, d in res))


# ---------- libros / init ----------
def cmd_libro(u, a):
    if not a.id:
        print('Libros: ' + ', '.join(u.libros) + f'\nActivo: {u.book()}')
        return
    d = u.root / 'libros' / a.id
    if a.crear:
        d.mkdir(parents=True, exist_ok=True)
        if not (d / 'README.md').exists():
            (d / 'README.md').write_text(BOOK_README.format(titulo=a.crear), encoding='utf-8')
        if not (d / 'RESUMEN.md').exists():
            (d / 'RESUMEN.md').write_text('# Resumen compactado\n(vacío)\n', encoding='utf-8')
    if not d.is_dir():
        die(f'No existe el libro {a.id}. Usa --crear "Título" o elige: ' + ', '.join(u.libros))
    u.cfg['libro_activo'] = a.id
    (u.root / 'written.json').write_text(json.dumps(u.cfg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Libro activo: {a.id}')


UNIV_README = '# {nombre}\n\n## Sinopsis\n\n## Reglas del mundo\n\n## Sistemas de poder\n\n## Tono y estilo\n'
BOOK_README = '# {titulo}\n\n## Sinopsis\n\n## Tono y enfoque\n\n## Estado actual\n'
PJ_TEMPLATE = ('---\nnombre: Nombre completo\narquetipo: Rol literario\nalias: \n---\n\n## Ficha base\nResumen fundamental (lo que se lee siempre).\n\n'
               '## Detalle\nHistoria, psicología, motivaciones (solo con --completo).\n\n## Secretos\nLo que el lector aún no sabe.\n\n'
               '## Estado en L1\nDónde está, cómo está y qué papel juega en este libro.\n')
CLAUDE_MD = ('# Universo Written\n\nEl contexto de este universo lo inyecta el plugin `written` en cada mensaje (bloque `=== WRITTEN`).\n'
             'Si no ves ese bloque, el plugin no está activo: instálalo y reinicia la sesión.\n'
             'Estructura y reglas: ver la skill `written`.\n')


def cmd_init(a):
    root = Path(a.carpeta).resolve()
    files = {
        'written.json': json.dumps({'nombre': a.nombre, 'libro_activo': 'L1', 'radio': 2}, ensure_ascii=False, indent=2) + '\n',
        'CLAUDE.md': CLAUDE_MD,
        '.claude/settings.json': json.dumps({'permissions': {'allow': ['Bash(python *written.py*)']}}, indent=2) + '\n',
        'universo/README.md': UNIV_README.format(nombre=a.nombre),
        'datos/sucesos.json': '[]\n', 'datos/relaciones.json': '[]\n', 'datos/lugares.json': '[]\n',
        'personajes/_plantilla.md': PJ_TEMPLATE,
        'libros/L1/README.md': BOOK_README.format(titulo='Libro 1'),
        'libros/L1/RESUMEN.md': '# Resumen compactado\n(vacío)\n',
    }
    for t in sorted((PLUGIN / 'templates').glob('*.md')):
        files[f'universo/documentos/{t.name}'] = t.read_text(encoding='utf-8')
    for d in ('referencias', 'escritos'):
        (root / d).mkdir(parents=True, exist_ok=True)
    made = []
    for rel, txt in files.items():
        p = root / rel
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding='utf-8')
            made.append(rel)
    print(f'Universo «{a.nombre}» en {root}\nCreados {len(made)} archivos (los existentes no se tocan).')


# ---------- exportar / importar paquetes ----------
def pack_files(root, skip=None):
    return [f for f in sorted(root.rglob('*')) if f.is_file() and f != skip
            and not {'__pycache__', '.git'} & set(f.relative_to(root).parts)]


def cmd_exportar(a):
    root = find_root(Path.cwd()) or die('No estás dentro de un universo Written.')
    slug = re.sub(r'\W+', '-', norm(U(root).cfg.get('nombre', root.name))).strip('-') or 'universo'
    ext = 'written.json' if a.json else 'zip'
    out = Path(a.salida) if a.salida else root.parent / f'{slug}-{datetime.date.today()}.{ext}'
    out = out.resolve()
    files = pack_files(root, skip=out)
    if a.json:
        bundle = {'formato': 'written-bundle', 'version': 1, 'archivos': {}}
        for f in files:
            raw = f.read_bytes()
            try:
                bundle['archivos'][f.relative_to(root).as_posix()] = {'t': raw.decode('utf-8')}
            except UnicodeDecodeError:
                bundle['archivos'][f.relative_to(root).as_posix()] = {'b64': base64.b64encode(raw).decode()}
        out.write_text(json.dumps(bundle, ensure_ascii=False, indent=1), encoding='utf-8')
    else:
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, f.relative_to(root).as_posix())
    print(f'Exportados {len(files)} archivos → {out}')


def cmd_importar(a):
    src, dest = Path(a.archivo), Path(a.destino).resolve()
    if src.suffix == '.zip':
        with zipfile.ZipFile(src) as z:
            items = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    else:
        b = json.loads(src.read_text(encoding='utf-8'))
        if b.get('formato') != 'written-bundle':
            die('El archivo no es un paquete Written (.zip o .written.json).')
        items = {n: (v['t'].encode('utf-8') if 't' in v else base64.b64decode(v['b64'])) for n, v in b['archivos'].items()}
    if 'written.json' not in items:
        die('El paquete no contiene written.json: no parece un universo Written.')
    done = skipped = 0
    for rel, raw in items.items():
        p = (dest / rel).resolve()
        if dest not in p.parents:
            die(f'Ruta insegura en el paquete (se aborta, nada más se escribió): {rel}')
        if p.exists() and not a.forzar:
            skipped += 1
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
        done += 1
    print(f'Importados {done} archivos en {dest}' + (f'; {skipped} ya existían (usa --forzar para sobrescribir)' if skipped else ''))


# ---------- contexto por turno (hook) ----------
def build_context(u, prompt):
    book, radio = u.book(), int(u.cfg.get('radio', 2))
    S = [f"=== WRITTEN · universo «{u.cfg.get('nombre', u.root.name)}» · libro activo: {book} ===\n"
         f"WRITTEN = {WRITTEN}\n"
         "Subcomandos (úsalos con Bash/PowerShell): personaje [--completo] · relaciones · camino · suceso · sucesos · donde_esta · lugar · doc · buscar · auditar · linea_maestra · libro\n"
         "La verdad está en los archivos de esta carpeta, no en tu memoria: no inventes. Cambios al canon: muestra los datos y pregunta «¿Agrego esto?» antes de editar. "
         "Habla de los sucesos por su escena y título, nunca por números internos."]
    if u.problems:
        S.append('=== ⚠ PROBLEMAS EN LOS DATOS (avisa al autor) ===\n' + '\n'.join(f'- [{s}] {t}: {ti} {d}'.strip() for s, t, ti, d in u.problems))
    rd = u.root / 'universo/README.md'
    if rd.is_file():
        t = rd.read_text(encoding='utf-8')
        S.append('=== README DEL UNIVERSO ===\n' + t[:8000] + ('\n[truncado: usa doc README]' if len(t) > 8000 else ''))
    if u.lugares:
        S.append('=== ATLAS ===\n' + '\n'.join(f"- [{k}] {l['nombre']} ({l.get('tipo', '')}) · {l.get('nota', '')}" for k, l in u.lugares.items()))
    idx = []
    for pid, p in u.pj.items():
        es = sorted(u.edges(pid, secretas=False), key=lambda x: -x[1]['_c'])
        close = ', '.join(f"{u.name(o)}[{o}]({r.get('tipo', '?')}, {word(r['_a'], ACT)})" for o, r, _ in es[:3])
        hos = ', '.join(u.name(o) for o, r, _ in es if r['_a'] < 0)
        idx.append(f"- [{pid}] {p['nombre']} ({p['arquetipo']})" + (f" — cercanos: {close}" if close else '') + (f" · hostiles: {hos}" if hos else ''))
    S.append('=== ÍNDICE DE PERSONAJES (detalle: personaje X --completo; conexiones: camino A B) ===\n' + ('\n'.join(idx) or '(ninguno)'))
    S.append('=== LIBROS ===\n' + '\n'.join(f"- {b}: " + ('LIBRO ACTIVO' if b == book else 'no cargado (si lo necesitas, avísame y lee su RESUMEN.md primero)') for b in u.libros))
    bd = u.root / 'libros' / book
    if (bd / 'README.md').is_file():
        S.append(f'=== README DEL LIBRO {book} ===\n' + (bd / 'README.md').read_text(encoding='utf-8'))
    if (bd / 'RESUMEN.md').is_file():
        rs = (bd / 'RESUMEN.md').read_text(encoding='utf-8').strip()
        if '(vacío)' not in rs:
            S.append('=== MEMORIA COMPACTADA DEL LIBRO ===\n' + rs)
    be = [e for e in u.master if book in e['libros']]
    S.append(f'=== SUCESOS DEL LIBRO {book}: {len(be)} (el universo tiene {len(u.master)}) · orden de la historia: escena, fecha, espacio, suceso ===\n' + ('\n'.join(fmt_ev(u, e) for e in be) or '(ninguno aún)'))
    low, near, shown = norm(prompt), [], {e['id'] for e in be}
    for e in u.master:
        if norm(e['id']) in low or (e.get('titulo') and norm(e['titulo']) in low):
            i = u.master.index(e)
            for x in u.master[max(0, i - radio):i + radio + 1]:
                if x['id'] not in shown and x not in near:
                    near.append(x)
    if near:
        S.append(f'=== VENTANA EN LA LÍNEA MAESTRA (±{radio}, sucesos de otros libros) ===\n' + '\n'.join(fmt_ev(u, e) for e in near))
    docs = []
    for f in doc_files(u):
        if f.parent.name != book and f.parent.parent.name == 'libros':
            continue
        if f.name in ('README.md', 'RESUMEN.md') and 'libros' in f.parts:
            continue
        hs = [t for lv, t, _ in headings(f.read_text(encoding='utf-8')) if lv <= 2][:12]
        docs.append(f"- {f.relative_to(u.root).as_posix()}: " + ' | '.join(hs))
    if docs:
        S.append('=== ÍNDICE DE DOCUMENTOS (lee una sección con: doc NOMBRE --seccion X) ===\n' + '\n'.join(docs))
    out = '\n\n'.join(S)
    return out + f'\n\n[contexto Written ≈ {len(out) // 4} tokens]'


def cmd_contexto(_):
    for st in (sys.stdin, sys.stdout):
        try:
            st.reconfigure(encoding='utf-8')
        except Exception:
            pass
    prompt, cwd = '', os.getcwd()
    if not sys.stdin.isatty():
        try:
            d = json.loads(sys.stdin.read() or '{}')
            prompt, cwd = d.get('prompt', ''), d.get('cwd') or cwd
        except Exception:
            pass
    root = find_root(Path(cwd))
    if not root:
        return  # fuera de un universo Written: no aporta nada
    try:
        print(build_context(U(root), prompt))
    except Exception as e:
        print(f'[Written] No pude cargar el universo: {e}')


def main():
    P = argparse.ArgumentParser(prog='written')
    sp = P.add_subparsers(dest='cmd', required=True)
    add = lambda n, f, *args: (lambda p: ([p.add_argument(*x[0], **x[1]) for x in args], p.set_defaults(fn=f)))(sp.add_parser(n))
    arg = lambda *n, **k: (n, k)
    add('contexto', cmd_contexto)
    add('init', cmd_init, arg('carpeta'), arg('--nombre', default='Mi universo'))
    add('personaje', cmd_personaje, arg('q'), arg('--completo', action='store_true'), arg('--libro'))
    add('relaciones', cmd_relaciones, arg('q'), arg('--saltos', type=int, default=1), arg('--actitud', choices=['+', '-']),
        arg('--min-cercania', default='de oídas'), arg('--en', help='escena, título o fecha'))
    add('camino', cmd_camino, arg('a'), arg('b'), arg('--en'), arg('--secretas', action='store_true'))
    add('suceso', cmd_suceso, arg('q'), arg('--ventana', type=int, default=2), arg('--libro'))
    add('sucesos', cmd_sucesos, arg('--personaje'), arg('--etiqueta'), arg('--libro'), arg('--lugar'), arg('--desde'), arg('--hasta'))
    add('donde_esta', cmd_donde, arg('q'), arg('--en', required=True, help='escena, título o fecha'))
    add('lugar', cmd_lugar, arg('q'))
    add('linea_maestra', cmd_linea, arg('--libro'))
    add('doc', cmd_doc, arg('q'), arg('--seccion'))
    add('buscar', cmd_buscar, arg('texto', nargs='+'))
    add('auditar', cmd_auditar, arg('--libro'), arg('--todos', action='store_true'))
    add('libro', cmd_libro, arg('id', nargs='?'), arg('--crear'))
    add('exportar', cmd_exportar, arg('--json', action='store_true'), arg('--salida'))
    add('importar', cmd_importar, arg('archivo'), arg('--destino', required=True), arg('--forzar', action='store_true'))
    a = P.parse_args()
    for st in (sys.stdout, sys.stderr):
        st.reconfigure(encoding='utf-8')
    direct = {'contexto': cmd_contexto, 'init': cmd_init, 'exportar': cmd_exportar, 'importar': cmd_importar}
    if a.cmd in direct:
        return direct[a.cmd](a)
    root = find_root(Path.cwd())
    if not root:
        die('No estás dentro de un universo Written (falta written.json en esta carpeta o sus padres).')
    try:
        a.fn(U(root), a)
    except ValueError as e:
        die(str(e))


if __name__ == '__main__':
    main()
