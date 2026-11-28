"""Autoprueba sobre el universo de ejemplo (que trae 2 errores plantados). Ejecutar: python tests/test_written.py"""
import importlib.util, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('written', ROOT / 'scripts/written.py')
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)

u = w.U(ROOT / 'example')

# auditoria: exactamente los dos errores plantados
tipos = sorted((t, ti) for _, t, ti, _ in w.audit(u))
assert [t for t, _ in tipos] == ['Continuidad vital', 'Ubicuidad imposible'], tipos
assert 'Mara' in tipos[1][1] and 'Kael' in tipos[0][1], tipos

# L2 también ve la ubicuidad (s_03 está en L2); un libro sin sucesos implicados no
assert len(w.audit(u, 'L1')) == 2 and len(w.audit(u, 'L9')) == 0

# orden maestro determinista: a igual T, L1 antes que L2
assert [e['id'] for e in u.master][:3] == ['s_01', 's_02', 's_03']

# relaciones: mutua cuenta en ambos sentidos; secreta se oculta si se pide
assert any(o == 'mara' for o, _, _ in u.edges('kael'))
assert len(u.edges('orin', secretas=False)) == len(u.edges('orin')) - 1

# contexto: contiene sucesos del libro activo y ventana de otro libro al mencionar un id
ctx = w.build_context(u, 'qué pasa en s_02')
assert 'SUCESOS DEL LIBRO L1' in ctx and 's_03' in ctx and 'VENTANA' in ctx

# orden: fecha y "después de" reordenan; contradicciones y referencias rotas se reportan
import tempfile
def mini(sucesos, rels=()):
    d = Path(tempfile.mkdtemp())
    for sub in ('datos', 'personajes', 'libros/L1'):
        (d / sub).mkdir(parents=True)
    (d / 'written.json').write_text('{"nombre":"t"}')
    (d / 'datos/sucesos.json').write_text(json.dumps(sucesos))
    (d / 'datos/relaciones.json').write_text(json.dumps(list(rels)))
    for p in ('a', 'b'):
        (d / f'personajes/{p}.md').write_text(f'---\nnombre: {p}\n---\n')
    return w.U(d)
ev = lambda i, **k: dict(id=i, libros=['L1'], titulo='t' + i, espacio='x', personajes=['a'], **k)
ids = lambda m: [e['id'] for e in m.master]
assert ids(mini([ev('1'), ev('2'), ev('3')])) == ['1', '2', '3']                          # el archivo manda
assert ids(mini([ev('1', fecha='2012-06'), ev('2', fecha='1975')])) == ['2', '1']          # la fecha reordena
assert ids(mini([ev('1'), ev('2'), ev('3', despues_de='1')])) == ['1', '2', '3']
assert ids(mini([ev('1', despues_de='3'), ev('2'), ev('3')])) == ['2', '3', '1']           # "después de" mueve hacia atrás
m = mini([ev('1', fecha='2012-06'), ev('2', fecha='1975', despues_de='1')])
assert any(t == 'Orden contradictorio' for _, t, _, _ in m.problems)                      # fecha vs "después de"
assert any(t == 'Fecha no reconocida (solo se muestra, no ordena)' for _, t, _, _ in mini([ev('1', fecha='Año 413')]).problems)
m = mini([ev('1'), ev('2')], [dict(de='a', a='b', tipo='x', cercania='íntimo', actitud='aliado', desde='2', hasta='no existe')])
assert any('Referencia inválida' in t for _, t, _, _ in m.problems)
m = mini([ev('1'), ev('2'), ev('3')], [dict(de='a', a='b', tipo='x', cercania='íntimo', actitud='aliado', desde='t2', hasta='t3')])
assert [len(m.edges('a', m.pos(r))) for r in ('t1', 't2', 't3')] == [0, 1, 0]               # desde incluye, hasta excluye
assert m.pos('1975') == -0.5 and mini([ev('1', fecha='1975')]).pos('1980') == 0.5

# CLI de punta a punta + hook fuera de un universo = silencio
py = [sys.executable, str(ROOT / 'scripts/written.py')]
out = subprocess.run(py + ['camino', 'kael', 'orin'], cwd=ROOT / 'example', capture_output=True, text=True, encoding='utf-8')
assert out.returncode == 0 and 'Camino' in out.stdout, out
silent = subprocess.run(py + ['contexto'], cwd=ROOT, input='{"prompt":"hola"}', capture_output=True, text=True, encoding='utf-8')
assert silent.returncode == 0 and silent.stdout == '', silent
# exportar/importar: ida y vuelta (zip y json) idéntica, no sobrescribe, y bloquea zip-slip
import filecmp, tempfile, zipfile
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    for flag, name in (([], 'a.zip'), (['--json'], 'a.written.json')):
        r = subprocess.run(py + ['exportar', *flag, '--salida', str(t / name)], cwd=ROOT / 'example', capture_output=True, text=True, encoding='utf-8')
        assert r.returncode == 0, r
        dest = t / ('d_' + name)
        r = subprocess.run(py + ['importar', str(t / name), '--destino', str(dest)], capture_output=True, text=True, encoding='utf-8')
        assert r.returncode == 0, r
        src_files = sorted(p.relative_to(ROOT / 'example') for p in (ROOT / 'example').rglob('*') if p.is_file())
        assert src_files == sorted(p.relative_to(dest) for p in dest.rglob('*') if p.is_file()), name
        assert all(filecmp.cmp(ROOT / 'example' / f, dest / f, shallow=False) for f in src_files), name
        again = subprocess.run(py + ['importar', str(t / name), '--destino', str(dest)], capture_output=True, text=True, encoding='utf-8')
        assert 'ya existían' in again.stdout, again.stdout
    evil = t / 'evil.zip'
    with zipfile.ZipFile(evil, 'w') as z:
        z.writestr('written.json', '{}')
        z.writestr('../escapado.txt', 'x')
    bad = subprocess.run(py + ['importar', str(evil), '--destino', str(t / 'd_evil')], capture_output=True, text=True, encoding='utf-8')
    assert bad.returncode != 0 and not (t / 'escapado.txt').exists(), bad
print('OK')
