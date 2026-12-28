# inti-blender / foto_em_3d.py
# Uma foto (ou frame aprovado) + o mapa de profundidade dela viram geometria em
# escala, com a foto projetada: fundo com paralaxe para camera de movimento
# curto e para tela de virtual production.
#
#   Z = ler_profundidade('prof.png')               # linha 0 = topo da imagem
#   Z, erro = profundidade_relativa(Z, [(u, v, metros), ...])   # se for relativa
#   o = malha_de_profundidade('Fundo', Z, fov_da_camera(cam)); o.matrix_world = cam.matrix_world
#   vestir_com_foto(o, 'foto.png')
#
# (u, v) em pixels da profundidade, do canto de cima a esquerda, como em
# camera_de_ref.py. Profundidade = distancia ao PLANO da camera, em metros.

import math

import bpy
import numpy as np


def ler_profundidade(caminho, canal=0):
    """.npy, EXR, ou PNG/TIFF de 8/16 bits (0 a 1, sem curva de cor)."""
    if caminho.lower().endswith(".npy"):
        return np.load(caminho, allow_pickle=False).astype(np.float64)
    i = bpy.data.images.load(bpy.path.abspath(caminho), check_existing=False)
    try:
        i.colorspace_settings.name = "Non-Color"
        a = np.empty(len(i.pixels), np.float32)
        i.pixels.foreach_get(a)
        return a.reshape(i.size[1], i.size[0], -1)[::-1, :, canal].astype(np.float64)
    finally:
        bpy.data.images.remove(i)


def fov_da_camera(cam):
    """Abertura horizontal em radianos (a de camera_de_ref tambem serve)."""
    scn = bpy.context.scene
    f = cam.data.view_frame(scene=scn)
    return 2 * math.atan(max(v.x for v in f) / -f[0].z)


def _direcoes(H, W, fov):
    f = W / 2 / math.tan(fov / 2)
    v, u = np.mgrid[0:H, 0:W]
    return (u + .5 - W / 2) / f, (H / 2 - v - .5) / f


def profundidade_relativa(D, pontos, inversa="auto"):
    """Mapa relativo (o que a maioria dos modelos entrega) -> metros.
    pontos: [(u, v, metros ate o plano da camera)], 2 ou mais, a distancias bem
    diferentes; 3 ou mais para o erro significar algo. Pontos do chao saem de
    camera_de_ref. inversa: True se claro = perto (o comum). Devolve (Z em
    metros, erro relativo medio nos pontos)."""
    if len(pontos) < 2:
        raise ValueError("precisa de 2 pontos com distancia conhecida, melhor 3 ou mais")
    d = np.array([np.median(D[max(0, int(v) - 1):int(v) + 2, max(0, int(u) - 1):int(u) + 2]) for u, v, _z in pontos])
    z = np.array([p[2] for p in pontos], float)
    if np.ptp(d) < 1e-6 or np.ptp(z) < 1e-6:
        raise ValueError("os pontos estao todos a mesma distancia")
    R = []
    for inv in ((True, False) if inversa == "auto" else (bool(inversa),)):
        y = 1 / z if inv else z
        w = z if inv else 1 / z                               # erro relativo, nao absoluto
        A = np.column_stack([d, np.ones_like(d)])
        a, b = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0]
        e = a * d + b
        if inv and (e <= 0).any():
            continue
        R.append((float(np.mean(np.abs((1 / e if inv else e) / z - 1))), inv, a, b))
    if inversa == "auto" and len(pontos) == 2:
        R = [r for r in R if (r[2] > 0) == r[1]] or R          # so 2 pontos: decide pelo sinal
    if not R:
        raise ValueError("os pontos nao combinam com este mapa")
    erro, inv, a, b = min(R, key=lambda r: r[0])
    e = a * D + b
    with np.errstate(divide="ignore", invalid="ignore"):
        Z = np.where(e > 1e-6, 1 / e, np.inf) if inv else np.where(e > 1e-6, e, np.inf)
    return Z, erro


def escala_por_medida(Z, fov, p1, p2, metros):
    """Profundidade metrica com escala errada: uma medida conhecida entre dois
    pixels acerta tudo. Devolve Z corrigido."""
    X, Y = _direcoes(*Z.shape, fov)
    P = [np.array([X[int(v), int(u)], Y[int(v), int(u)], -1.0]) * Z[int(v), int(u)] for u, v in (p1, p2)]
    return Z * (metros / np.linalg.norm(P[0] - P[1]))


def malha_de_profundidade(nome, Z, fov, corte=.06, passo=1, longe=1000.0):
    """Malha no espaco da camera (por a matrix_world da camera nela). Corta
    onde a profundidade pula mais que `corte` (fracao): sem isso o contorno dos
    objetos vira borracha esticada. passo=2 usa 1 pixel em cada 2."""
    H, W = Z.shape
    X, Y = _direcoes(H, W, fov)
    s = np.s_[::passo, ::passo]
    z = Z[s]
    h, w = z.shape
    bom = np.isfinite(z) & (z > 0) & (z < longe)
    P = np.dstack([X[s] * z, Y[s] * z, -z]).reshape(-1, 3)
    k = np.arange(h * w).reshape(h, w)
    q = np.dstack([k[1:, :-1], k[1:, 1:], k[:-1, 1:], k[:-1, :-1]]).reshape(-1, 4)
    q = q[bom.ravel()[q].all(1)]
    zq = z.ravel()[q]
    q = q[(zq.max(1) - zq.min(1)) < corte * zq.min(1)]
    if not len(q):
        raise ValueError("nada sobrou: profundidade invalida ou corte pequeno demais")
    u = np.unique(q)
    m = np.full(h * w, -1)
    m[u] = np.arange(len(u))
    f = m[q].ravel().astype(np.int32)
    me = bpy.data.meshes.new(nome)
    me.vertices.add(len(u))
    me.vertices.foreach_set("co", P[u].astype(np.float32).ravel())
    me.loops.add(len(f))
    me.loops.foreach_set("vertex_index", f)
    me.polygons.add(len(f) // 4)
    me.polygons.foreach_set("loop_start", np.arange(0, len(f), 4, dtype=np.int32))
    me.update(calc_edges=True)
    vv, uu = np.mgrid[0:H, 0:W]
    U, T = ((uu + .5) / W)[s].ravel()[u], (1 - (vv + .5) / H)[s].ravel()[u]
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.column_stack([U[f], T[f]]).astype(np.float32).ravel())
    o = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(o)
    o["evidencia"], o["fonte"] = "estimado", "profundidade de uma foto"
    return o


def vestir_com_foto(o, foto):
    """A foto como luz propria: ja traz a luz dela, a cena nao ilumina de novo."""
    m = bpy.data.materials.new(o.name + "_foto")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    i, e, s = (t.nodes.new(n) for n in ("ShaderNodeTexImage", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    i.image, i.extension = bpy.data.images.load(bpy.path.abspath(foto), check_existing=True), "EXTEND"
    t.links.new(i.outputs[0], e.inputs[0])
    t.links.new(e.outputs[0], s.inputs[0])
    o.data.materials.clear()
    o.data.materials.append(m)
    return m
