# inti-blender / lugar_real.py
# Entorno de um lugar que existe: relevo e predios em metros, com a origem no
# ponto do set. So LE arquivos; quem baixa e a pessoa (ou o agente, se ela
# deixar). Ideia: BlenderGIS (GPL-3). Codigo proprio.
#
#   C = centro_do_lugar('mapa.osm', 'Museu de Arte')       # ou (lat, lon) conferido
#   terra = relevo('Terreno', *ler_hgt('S24W047.hgt.gz', C, 400))
#   P = predios('mapa.osm', C, raio=250, terreno=terra)
#   print(P['relatorio'])
#
# Convencao: X = leste, Y = norte, Z = cima; (0, 0) = centro dado em lat, lon.
# Dados do OpenStreetMap (ODbL): creditar "(c) OpenStreetMap contributors".

import gzip
import math
import os
import re
import xml.etree.ElementTree as ET

import bpy
import numpy as np

RAIO_TERRA = 6378137.0


def ll_para_m(lat, lon, centro):
    """lat, lon -> (x, y) em metros a partir do centro. Erro < 10 cm ate 3 km."""
    return (math.radians(lon - centro[1]) * RAIO_TERRA * math.cos(math.radians(centro[0])),
            math.radians(lat - centro[0]) * RAIO_TERRA)


def centro_do_lugar(osm, nome):
    """(lat, lon) do meio de um lugar pelo nome no mapa. Preferir a isto a
    digitar coordenada de memoria: 0,0005 grau ja sao 50 m."""
    r = ET.parse(osm).getroot()
    N = {n.get("id"): (float(n.get("lat")), float(n.get("lon"))) for n in r.iter("node")}
    W = {w.get("id"): [N[x.get("ref")] for x in w.iter("nd") if x.get("ref") in N] for w in r.iter("way")}
    A = {}
    for e in [*r.iter("way"), *r.iter("relation")]:
        n = next((t.get("v") for t in e.findall("tag") if t.get("k") == "name"), "")
        p = W[e.get("id")] if e.tag == "way" else [q for m in e.iter("member") for q in W.get(m.get("ref"), [])]
        if nome.lower() in n.lower() and p:
            A.setdefault(n, []).extend(p)
    if len(A) != 1:
        raise ValueError(f"'{nome}': {'nada com esse nome' if not A else 'mais de um: ' + ', '.join(sorted(A)[:8])}")
    p = np.array(next(iter(A.values())))
    return tuple(float(v) for v in (p.min(0) + p.max(0)) / 2)


def ler_hgt(caminho, centro, raio):
    """Ladrilho SRTM (.hgt ou .hgt.gz, nome tipo S24W047). Devolve (alturas em
    m com linha 0 = norte, passo x, passo y, x0, y0) para passar a relevo().
    A altura e a da SUPERFICIE: em cidade densa inclui predio e arvore."""
    m = re.search(r"([NS])(\d+)([EW])(\d+)", os.path.basename(caminho).upper())
    if not m:
        raise ValueError("o nome do arquivo tem de dizer o ladrilho: S24W047.hgt")
    lat0 = int(m[2]) * (1 if m[1] == "N" else -1)
    lon0 = int(m[4]) * (1 if m[3] == "E" else -1)
    with (gzip.open if caminho.lower().endswith(".gz") else open)(caminho, "rb") as f:
        a = np.frombuffer(f.read(), ">i2").astype(np.float32)
    n = int(round(math.sqrt(len(a))))
    if n * n != len(a):
        raise ValueError("tamanho nao e de um .hgt")
    a = a.reshape(n, n)
    g = 1.0 / (n - 1)
    dlat = math.degrees(raio / RAIO_TERRA)
    dlon = dlat / math.cos(math.radians(centro[0]))
    i0, i1 = math.floor((lat0 + 1 - centro[0] - dlat) / g), math.ceil((lat0 + 1 - centro[0] + dlat) / g)
    j0, j1 = math.floor((centro[1] - dlon - lon0) / g), math.ceil((centro[1] + dlon - lon0) / g)
    if i0 < 0 or j0 < 0 or i1 >= n or j1 >= n:
        raise ValueError("a area sai deste ladrilho: usar outro centro ou raio menor")
    r = a[i0:i1 + 1, j0:j1 + 1].copy()
    x0, y0 = ll_para_m(lat0 + 1 - i0 * g, lon0 + j0 * g, centro)
    px = math.radians(g) * RAIO_TERRA * math.cos(math.radians(centro[0]))
    return _tapar_furos(r), px, math.radians(g) * RAIO_TERRA, x0, y0


def ler_asc(caminho, centro):
    """Grade ESRI ASCII em graus (OpenTopography: outputFormat=AAIGrid)."""
    with open(caminho, encoding="ascii") as f:
        L = f.read().split()
    c, i = {}, 0
    while re.match(r"[A-Za-z_]+$", L[i]):
        c[L[i].lower()] = float(L[i + 1])
        i += 2
    h, w, g = int(c["nrows"]), int(c["ncols"]), c["cellsize"]
    a = np.array(L[i:], np.float32).reshape(h, w)
    a[a == c.get("nodata_value", -9999)] = -32768
    meio = 0.0 if "xllcenter" in c else .5
    lon, lat = c.get("xllcorner", c.get("xllcenter")) + g * meio, c.get("yllcorner", c.get("yllcenter")) + g * (h - 1 + meio)
    if abs(lon) > 180 or abs(lat) > 90:
        raise ValueError("a grade esta em metros projetados; pedir em graus (WGS84)")
    x0, y0 = ll_para_m(lat, lon, centro)
    return _tapar_furos(a), math.radians(g) * RAIO_TERRA * math.cos(math.radians(centro[0])), math.radians(g) * RAIO_TERRA, x0, y0


def _tapar_furos(a):
    ruim = a <= -1000
    if ruim.all():
        raise ValueError("a area nao tem dado de altura")
    while ruim.any():
        p, q = np.pad(np.where(ruim, 0, a), 1), np.pad((~ruim).astype(np.float32), 1)
        s = sum(np.roll(p, d, e) for d in (1, -1) for e in (0, 1))[1:-1, 1:-1]
        k = sum(np.roll(q, d, e) for d in (1, -1) for e in (0, 1))[1:-1, 1:-1]
        novo = ruim & (k > 0)
        a[novo] = s[novo] / k[novo]
        ruim = ruim & ~novo
    return a


def relevo(nome, alt, passo_x, passo_y=None, x0=None, y0=None, zerar_no_centro=True):
    """Malha do terreno. alt: linha 0 = norte. Sem x0/y0, centrado na origem.
    zerar_no_centro: Z = 0 no ponto do set; a altitude vai em obj['altitude_m']."""
    h, w = alt.shape
    passo_y = passo_y or passo_x
    x0 = -(w - 1) * passo_x / 2 if x0 is None else x0
    y0 = (h - 1) * passo_y / 2 if y0 is None else y0
    X, Y = np.meshgrid(x0 + np.arange(w) * passo_x, y0 - np.arange(h) * passo_y)
    z0 = _bilinear(alt, x0, y0, passo_x, passo_y, 0.0, 0.0) if zerar_no_centro else 0.0
    k = np.arange(h * w).reshape(h, w)
    f = np.dstack([k[1:, :-1], k[1:, 1:], k[:-1, 1:], k[:-1, :-1]]).reshape(-1).astype(np.int32)
    me = bpy.data.meshes.new(nome)
    me.vertices.add(h * w)
    me.vertices.foreach_set("co", np.dstack([X, Y, alt - z0]).astype(np.float32).ravel())
    me.loops.add(len(f))
    me.loops.foreach_set("vertex_index", f)
    me.polygons.add(len(f) // 4)
    me.polygons.foreach_set("loop_start", np.arange(0, len(f), 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    for v, s in (("use_smooth", True),):
        me.polygons.foreach_set(v, np.full(len(me.polygons), s))
    o = bpy.data.objects.new(nome, me)
    _guardar(o)
    o["altitude_m"] = float(z0)
    o["grade"] = [float(v) for v in (x0, y0, passo_x, passo_y, w, h)]
    return o


def _guardar(o):
    c = bpy.data.collections.get("LUGAR")
    if c is None:
        c = bpy.data.collections.new("LUGAR")
        bpy.context.scene.collection.children.link(c)
    c.objects.link(o)


def _bilinear(a, x0, y0, px, py, x, y):
    h, w = a.shape
    j, i = min(max((x - x0) / px, 0), w - 1.001), min(max((y0 - y) / py, 0), h - 1.001)
    J, I = int(j), int(i)
    u, v = j - J, i - I
    return float((a[I, J] * (1 - u) + a[I, J + 1] * u) * (1 - v) + (a[I + 1, J] * (1 - u) + a[I + 1, J + 1] * u) * v)


def altura_do_terreno(o):
    """Funcao (x, y) -> z no terreno feito por relevo()."""
    x0, y0, px, py, w, h = o["grade"]
    co = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", co)
    a = co.reshape(int(h), int(w), 3)[..., 2]
    return lambda x, y: _bilinear(a, x0, y0, px, py, x, y)


def _metros(t):
    """'35 m' -> (35, True); '4,95' -> (4.95, True); \"30'\" -> (9.14, True);
    '70;3.006' -> (70, False): dado duvidoso; lixo -> (None, False)."""
    if t is None:
        return None, True
    t = str(t).strip().lower()
    certo = ";" not in t
    m = re.match(r"([\d]+(?:[.,]\d+)?)\s*(m|metros|meters|ft|feet|')?", t.split(";")[0].strip())
    if not m:
        return None, False
    v = float(m[1].replace(",", "."))
    return (v * .3048 if m[2] in ("ft", "feet", "'") else v), certo


def _dentro(p, x, y):
    d = False
    for i in range(len(p)):
        (x1, y1), (x2, y2) = p[i - 1], p[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            d = not d
    return d


def predios(osm, centro, raio=300.0, terreno=None, andar=3.0, padrao=6.0, juntar="Entorno"):
    """Predios de um .osm (export do openstreetmap.org), como volumes.

    juntar: nome do objeto unico, ja no contrato de cor como 'arquitetura' (se
    paleta.py estiver na sessao). None = um objeto por predio, fora do contrato.
    Altura: tag height; senao andares x `andar`; senao `padrao`. O relatorio
    diz quantos de cada e quais tags vieram estranhas. Patio interno e telhado
    inclinado nao sao feitos.
    """
    r = ET.parse(osm).getroot()
    N = {n.get("id"): ll_para_m(float(n.get("lat")), float(n.get("lon")), centro) for n in r.iter("node")}
    W = {w.get("id"): [N[x.get("ref")] for x in w.iter("nd") if x.get("ref") in N] for w in r.iter("way")}
    tags = lambda e: {t.get("k"): t.get("v") for t in e.findall("tag")}  # noqa: E731
    B, patios = [], 0
    for w in r.iter("way"):
        t = tags(w)
        if "building" in t or "building:part" in t:
            B.append((w.get("id"), t, W[w.get("id")]))
    for rel in r.iter("relation"):
        t = tags(rel)
        if t.get("type") != "multipolygon" or not ("building" in t or "building:part" in t):
            continue
        soltos = [list(W[m.get("ref")]) for m in rel.iter("member") if m.get("type") == "way" and m.get("role") in ("outer", "") and m.get("ref") in W]
        patios += sum(m.get("role") == "inner" for m in rel.iter("member"))
        while soltos:                                    # costura os trechos do contorno
            p = soltos.pop(0)
            while p and p[0] != p[-1]:
                k = next((k for k, q in enumerate(soltos) if q and p[-1] in (q[0], q[-1])), None)
                if k is None:
                    break
                q = soltos.pop(k)
                p += q[1:] if q[0] == p[-1] else q[::-1][1:]
            B.append(("r" + rel.get("id"), t, p))
    partes = [p for _i, t, p in B if "building:part" in t and len(p) > 3]
    meios = [(sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)) for p in partes]
    z_em = altura_do_terreno(terreno) if terreno is not None else (lambda x, y: 0.0)
    conta = {"altura": 0, "andares": 0, "sem": 0}
    estranhos, objs, V, F = [], [], [], []
    for i, t, p in B:
        if len(p) > 1 and p[0] == p[-1]:
            p = p[:-1]
        if len(p) < 3 or not any(math.hypot(x, y) <= raio for x, y in p):
            continue
        if "building" in t and "building:part" not in t and any(_dentro(p, *c) for c in meios):
            continue                                     # as partes detalham este contorno
        nome = t.get("name") or f"predio_{i}"
        h, certo = _metros(t.get("height"))
        base, certo2 = _metros(t.get("min_height"))
        niv, _c = _metros(t.get("building:levels"))
        nmin, _c = _metros(t.get("building:min_level"))
        de = "altura"                                    # tag de mapa nao e trena: nunca 'medido'
        if h is None and niv is not None:
            h, de = niv * andar, "andares"
        if h is None:
            h, de = padrao, "sem"
        if not certo or not certo2:
            aviso = f"{nome}: height={t.get('height')!r} min_height={t.get('min_height')!r}"
            if aviso not in estranhos:
                estranhos.append(aviso)
            de = "sem"
        base = base if base is not None else (nmin or 0) * andar
        if base >= h:
            estranhos.append(f"{nome}: base {base} m acima do topo {h} m")
            base = 0.0
        conta[de] += 1
        if sum(p[k - 1][0] * p[k][1] - p[k][0] * p[k - 1][1] for k in range(len(p))) < 0:
            p = p[::-1]
        zs = [z_em(x, y) for x, y in p]
        z0 = min(zs) + base if base else min(zs)
        z1, n, b = max(zs) + h, len(p), len(V)
        v = [(x, y, z0) for x, y in p] + [(x, y, z1) for x, y in p]
        f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)]
        if juntar:
            V += v
            F += [tuple(k + b for k in q) for q in f]
        else:
            me = bpy.data.meshes.new(nome)
            me.from_pydata(v, [], f)
            o = bpy.data.objects.new(nome, me)
            o["evidencia"] = "chutado" if de == "sem" else "estimado"
            o["fonte"] = f"OpenStreetMap ({de})"
            _guardar(o)
            objs.append(o)
    total = sum(conta.values())
    if not total:
        raise ValueError("nenhum predio no raio: conferir centro (lat, lon) e o arquivo")
    if juntar:
        me = bpy.data.meshes.new(juntar)
        me.from_pydata(V, [], F)
        o = bpy.data.objects.new(juntar, me)
        _guardar(o)
        objs = [o]
        fonte = f"OpenStreetMap: {conta['altura']} com altura, {conta['andares']} por andares, {conta['sem']} sem dado confiavel"
        if "registrar" in globals():
            registrar(o, "arquitetura", evidencia_nivel="estimado", fonte=fonte)  # noqa: F821
    rel = [f"{total} predios em {raio:g} m: {conta['altura']} com altura no mapa, {conta['andares']} por andares x {andar:g} m, {conta['sem']} sem dado confiavel"]
    if estranhos:
        rel.append("Altura a conferir na mao: " + "; ".join(estranhos))
    if patios:
        rel.append(f"{patios} patios internos ignorados (o volume sai cheio)")
    rel.append("Creditar: (c) OpenStreetMap contributors")
    return {"objetos": objs, "conta": conta, "estranhos": estranhos, "relatorio": "\n".join(rel)}
