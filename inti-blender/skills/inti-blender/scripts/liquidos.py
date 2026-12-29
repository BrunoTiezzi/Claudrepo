# inti-blender / liquidos.py
# Liquido servido em close: fio, nivel que sobe, espuma, bolhas, vapor.
# Forma calculada, NAO simulada: roda em segundos em qualquer maquina. Nao faz
# respingo, onda batendo na parede nem gota soltando. Metodo e limites em
# references/liquidos.md. Carregar: carregar('liquidos').
#
#   perfil = [(0, .007), (.015, .008), (.026, .062)]      # DENTRO do copo, raio e altura
#   torno('XICARA', perfil_de_fora_e_dentro, mat)          # peca de revolucao
#   E = encher('CAFE', perfil, (0, 0, .157), .0023, 3.2, 12, mat=mat_espuma('CREMA', (0, 0)))
#   bolhas('BOLHAS', perfil, E['nivel'], (0, 0), n=70, mat=...)
#   vapor('VAPOR', (0, 0, .06), .026)
#   camera_macro(cam, (0, 0, .05), fstop=8)
#
# Tudo em METROS (vazao em ml/s). Origem: centro da base do copo.
# Ideia do vapor, da bolha em tres pecas e da espuma: espresso-pour-sim (MIT).
# Codigo e calculo proprios.
#
# Testado no Blender 4.4, 4.5 e 5.3.

import bpy
import math

import numpy as np
from mathutils import Vector

GRAVIDADE = 9.81


# ---- conta: quanto cabe, ate onde sobe
def _denso(perfil, passo=.0008):
    P = [tuple(map(float, perfil[0]))]
    for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
        if z1 < z0: raise ValueError("perfil de DENTRO vai do centro do fundo ate a borda: altura nunca desce")
        n = max(1, int(math.hypot(r1 - r0, z1 - z0) / passo))
        P += [(r0 + (r1 - r0) * i / n, z0 + (z1 - z0) * i / n) for i in range(1, n + 1)]
    return np.array(P)


def volume_ml(perfil, z=None):
    """Volume ate a altura z (padrao: ate a borda)."""
    P = _denso(perfil); z = P[-1, 1] if z is None else z; r, h = P[:, 0], np.minimum(P[:, 1], z)
    return float((math.pi / 3 * (r[1:] ** 2 + r[1:] * r[:-1] + r[:-1] ** 2) * np.diff(h)).sum() * 1e6)


def nivel_do_volume(perfil, ml):
    """Altura do liquido para um volume. Recusa o que transborda."""
    P = _denso(perfil); r, h = P[:, 0], P[:, 1]
    V = np.concatenate([[0], np.cumsum(math.pi / 3 * (r[1:] ** 2 + r[1:] * r[:-1] + r[:-1] ** 2) * np.diff(h)) * 1e6])
    if ml > V[-1] + 1e-6: raise ValueError(f"transborda: {ml:.0f} ml num copo de {V[-1]:.0f} ml")
    k = np.concatenate([[True], np.diff(V) > 0]); return float(np.interp(ml, V[k], h[k]))


def raio_no_nivel(perfil, z):
    P = _denso(perfil); k = np.concatenate([np.diff(P[:, 1]) > 0, [True]]); return float(np.interp(z, P[k, 1], P[k, 0]))


# ---- malha
def _faces_torno(n, S, fecha0, fecha1):
    """n aneis de S pontos; fecha0/fecha1 = ponta com um ponto so no eixo."""
    F = [(S * i + j, S * i + (j + 1) % S, S * (i + 1) + (j + 1) % S, S * (i + 1) + j) for i in range(n - 1) for j in range(S)]; k = n * S
    if fecha0: F += [((j + 1) % S, j, k) for j in range(S)]; k += 1
    if fecha1: u = S * (n - 1); F += [(u + j, u + (j + 1) % S, k) for j in range(S)]
    return F


def _pontos_torno(P, S, fecha0, fecha1):
    a = np.arange(S) * 2 * math.pi / S; P = np.asarray(P, float); Q = P[(1 if fecha0 else 0):(-1 if fecha1 else None)]
    V = np.stack([Q[:, :1] * np.cos(a), Q[:, :1] * np.sin(a), np.repeat(Q[:, 1:2], S, 1)], -1).reshape(-1, 3)
    eixo = [(0, 0, P[i][1]) for i, f in ((0, fecha0), (-1, fecha1)) if f]; return np.vstack([V, eixo]) if eixo else V


def _liquido_livre(nome):
    if nome in bpy.data.objects or any(o.get("liquido") == nome for o in bpy.data.objects):
        raise ValueError(f"'{nome}' ja existe: apagar_liquido('{nome}') antes de refazer, ou outro nome")


def apagar_liquido(nome):
    """Apaga so o que torno, encher, bolhas ou vapor criou com este nome (o fio
    vai junto com o corpo). Devolve quantos objetos."""
    L = [o for o in bpy.data.objects if o.get("liquido") == nome]; malhas = {o.data for o in L}
    for o in L: bpy.data.objects.remove(o, do_unlink=True)
    for m in malhas:
        if not m.users: bpy.data.meshes.remove(m)
    return len(L)


def _objeto_malha(nome, V, F, mats=(), colecao="LIQUIDO", de=None):
    me = bpy.data.meshes.new(nome); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(nome, me); o["liquido"] = de or nome; _colecao(colecao).objects.link(o); return o  # noqa: F821


def torno(nome, perfil, mat=None, lados=128, colecao="LIQUIDO", quina_graus=32.0):
    """Peca de revolucao: [(raio, altura)...]. Copo macico: subir por FORA e
    descer por DENTRO na mesma lista, para o vidro ter espessura. Virada de
    mais de quina_graus fica viva: alisada, o vidro escurece como se fosse
    macico. Curva: um ponto a cada 3 a 5 mm, ou a silhueta mostra os cantos."""
    _liquido_livre(nome); f0, f1 = perfil[0][0] < 1e-7, perfil[-1][0] < 1e-7; V = _pontos_torno(perfil, lados, f0, f1)
    o = _objeto_malha(nome, V, _faces_torno(len(perfil) - f0 - f1, lados, f0, f1), [mat] if mat else [], colecao); P = np.asarray(perfil, float); d = np.diff(P, axis=0); a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    quina = {i + 1 - f0 for i in np.flatnonzero(np.abs((np.diff(a) + math.pi) % (2 * math.pi) - math.pi) > math.radians(quina_graus))}; me = o.data; e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2) // lados
    viva = (e[:, 0] == e[:, 1]) & np.isin(e[:, 0], list(quina)); (me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")).data.foreach_set("value", viva); me.update(); return o


def _chaves(o, formas, valores):
    """Formas absolutas: `valores` = {frame: indice, fracionario ou nao}."""
    for i, V in enumerate(formas):
        k = o.shape_key_add(name=f"F{i:03d}", from_mix=False); k.interpolation = "KEY_LINEAR"; k.data.foreach_set("co", np.asarray(V, np.float32).ravel())
    K = o.data.shape_keys; K.use_relative = False
    for f, v in valores.items(): K.eval_time = v * 10.0; K.keyframe_insert("eval_time", frame=f)
    for fc in _curvas_da_camera(K):  # noqa: F821
        for p in fc.keyframe_points: p.interpolation = "LINEAR"


def _corpo(D, z, menisco, dentro):
    """Contorno do liquido no nivel z: sobe pela parede, volta pela superficie."""
    topo = z + menisco; k = np.concatenate([np.diff(D[:, 1]) > 0, [True]]); rz = float(np.interp(topo, D[k, 1], D[k, 0]))
    lado = np.where((D[:, 1] > topo)[:, None], np.array([[rz, topo]]), D); lado = lado + np.array([[dentro, 0]]) * (D[:, :1] > 1e-6)
    R = rz + dentro; d = R * np.concatenate([np.linspace(0, .12, 10)[1:], np.linspace(.12, 1, 16)[1:]]); sup = np.stack([R - d, z + menisco * np.exp(-d / .0016)], 1); sup[-1, 0] = 0
    return np.vstack([lado, sup])


def encher(nome, perfil, saida, raio_saida, vazao_ml_s, segundos, inicio=1, inicial_ml=0.0, mat=None, mat_fio=None,
           menisco=.0006, dentro=.0001, balanco=.0005, semente=0, lados=128, rabo_s=.6):
    """Fio caindo e nivel subindo, animados. O fio afina porque acelera na
    queda; o nivel sai do volume servido. Devolve dict com 'nivel' (funcao do
    frame), 'chega' (frame em que toca), 'velocidade' e 'raio' na chegada.
    `dentro`: o liquido entra este tanto no copo; sem isso aparece um filete
    de ar entre o vidro e ele."""
    _liquido_livre(nome); scn = bpy.context.scene; fps = scn.render.fps / scn.render.fps_base; D = _denso(perfil); total = inicial_ml + vazao_ml_s * segundos; zf = nivel_do_volume(perfil, total); z0 = nivel_do_volume(perfil, inicial_ml)
    sx, sy, sz = saida; v0 = vazao_ml_s * 1e-6 / (math.pi * raio_saida ** 2)
    if zf + menisco > D[-1, 1]: raise ValueError("nivel final encosta na borda")
    if sz <= zf: raise ValueError("a saida esta abaixo do nivel final")
    if math.hypot(sx, sy) > raio_no_nivel(perfil, nivel_do_volume(perfil, max(inicial_ml, .1 * total))) - raio_saida: raise ValueError("o fio cai fora do liquido ou na parede do copo")
    queda = lambda d: (math.sqrt(v0 * v0 + 2 * GRAVIDADE * d) - v0) / GRAVIDADE; anda = lambda t: v0 * t + .5 * GRAVIDADE * t * t if t > 0 else 0.0; cai = queda(sz - z0)
    serv = lambda f: inicial_ml + vazao_ml_s * min(segundos, max(0.0, (f - inicio) / fps - cai)); nivel = lambda f: nivel_do_volume(perfil, serv(f)); fim = int(math.ceil(inicio + (segundos + cai + rabo_s) * fps))
    # corpo do liquido
    zmin = max(z0, D[0, 1] + 2e-4); Z = np.linspace(zmin, max(zf, zmin + 1e-5), max(2, int((zf - zmin) / .0015) + 2)); formas = [_pontos_torno(_corpo(D, z, menisco, dentro), lados, True, True) for z in Z]
    corpo = _objeto_malha(nome, formas[0], _faces_torno(len(_corpo(D, Z[0], menisco, dentro)) - 2, lados, True, True), [mat] if mat else [])
    _chaves(corpo, formas, {f: float(np.interp(nivel(f), Z, np.arange(len(Z)))) for f in range(inicio, fim + 1)})
    if inicial_ml <= 0:                                      # copo vazio ate o fio chegar
        ch = max(inicio + 1, int(math.ceil(inicio + cai * fps)))
        for f, h in ((inicio, True), (ch, False)): corpo.hide_render = corpo.hide_viewport = h; corpo.keyframe_insert("hide_render", frame=f); corpo.keyframe_insert("hide_viewport", frame=f)
    # fio
    S = 24; U = np.linspace(0, 1, max(24, int((sz - z0) / .002))); rg = np.random.default_rng(semente); w = rg.uniform(.35, 1.1, 4); q = rg.uniform(0, 6.28, 4); FF = []
    for f in range(inicio, fim + 1):
        t = (f - inicio) / fps; zn = nivel(f); H = sz - zn + .0015; frente = min(H, anda(t)); cauda = anda(t - segundos) if t > segundos else 0.0; cauda = min(cauda, frente); d = cauda + U * (frente - cauda)
        r = raio_saida * np.sqrt(v0 / np.sqrt(v0 * v0 + 2 * GRAVIDADE * d)) * (1 + .05 * math.sin(2 * math.pi * w[0] * t + q[0])) if v0 > 0 else d * 0
        if frente < H: r = r * np.sqrt(np.clip((frente - d) / (3 * raio_saida), 0, 1))
        else: r = r * (1 + .5 * np.exp(-(H - .0015 - d).clip(0) / raio_saida))
        if cauda > 0: r = r * np.sqrt(np.clip((d - cauda) / (3 * raio_saida), 0, 1))
        b = balanco * (d / (sz - z0)) ** 1.5; cx = sx + b * math.sin(2 * math.pi * w[1] * t + q[1]); cy = sy + b * math.sin(2 * math.pi * w[2] * t + q[2]); a = np.arange(S) * 2 * math.pi / S
        FF.append(np.stack([cx[:, None] + r[:, None] * np.cos(a), cy[:, None] + r[:, None] * np.sin(a), np.repeat((sz - d)[:, None], S, 1)], -1).reshape(-1, 3))
    fio = _objeto_malha(nome + "_FIO", FF[0], _faces_torno(len(U), S, False, False), [mat_fio or mat] if (mat_fio or mat) else [], de=nome)
    fio.data.flip_normals(); _chaves(fio, FF, {f: float(f - inicio) for f in range(inicio, fim + 1)})
    seco = int(math.ceil(inicio + (segundos + cai) * fps)) + 1
    for f, h in ((inicio, False), (seco, True)): fio.hide_render = fio.hide_viewport = h; fio.keyframe_insert("hide_render", frame=f); fio.keyframe_insert("hide_viewport", frame=f)
    v = math.sqrt(v0 * v0 + 2 * GRAVIDADE * (sz - z0)); scn.frame_set(scn.frame_current)
    return {"corpo": corpo, "fio": fio, "nivel": nivel, "chega": inicio + cai * fps, "fim": fim, "nivel_final": zf, "ml": total, "velocidade": v, "raio": raio_saida * math.sqrt(v0 / v)}


# ---- bolhas: aro de espuma, tigela molhada e pelicula. Esfera inteira brilhante parece bolinha de gude
def _malha_bolha(nome, mats, rg, S=28):
    A = [(1.30, -.10), (1.16, .035), (1.05, .085), (.98, .07), (.94, .05)]; T = [(.94, .05), (.80, .02), (.55, -.005), (.28, -.018), (0, -.02)]; q = np.radians([90, 75, 60, 45, 30, 15, 0]); C = [(.98 * math.sin(x), .06 + .50 * math.cos(x)) for x in q]; C[-1] = (0, .56)
    V, F, M = [], [], []
    for i, (P, f1) in enumerate(((A, False), (T, True), (C, True))):
        n = sum(len(v) for v in V); V.append(_pontos_torno(P, S, False, f1)); fs = _faces_torno(len(P) - f1, S, False, f1); F += [tuple(k + n for k in f) for f in fs]; M += [i] * len(fs)
    V = np.vstack(V); a = np.arctan2(V[:, 1], V[:, 0]); V[:, :2] *= (1 + rg.uniform(.02, .09) * np.cos(2 * a + rg.uniform(0, 6.28)))[:, None]
    me = bpy.data.meshes.new(nome); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.polygons.foreach_set("use_smooth", [True] * len(F))
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set("material_index", M); return me


def bolhas(nome, perfil, nivel, alvo=(0, 0), n=70, raio_mm=(.35, 2.2), frames=None, mats=None, semente=0, passo=3, vida_s=9.0, prontas=False):
    """Nascem onde o fio cai, vao para fora, juntam na parede, estouram. Cada
    uma e um objeto com keyframes: da para apagar ou empurrar na mao.
    nivel: E['nivel'] ou um numero. prontas=True ja comeca com todas (still)."""
    _liquido_livre(nome); scn = bpy.context.scene; fps = scn.render.fps / scn.render.fps_base; f0, f1 = frames or (scn.frame_start, scn.frame_end); niv = nivel if callable(nivel) else (lambda f: nivel); rg = np.random.default_rng(semente); alvo = np.array(alvo, float)
    R = np.clip(np.exp(rg.normal(math.log(.8), .6, n)), *raio_mm) * 1e-3; mats = mats or mats_bolha(nome); molde = [_malha_bolha(f"{nome}_{i}", mats, rg) for i in range(5)]; dur = max(1, f1 - f0) / fps
    nasce = np.zeros(n) if prontas else rg.uniform(.02, .7, n) * dur; morre = nasce + vida_s * (.3 + rg.exponential(1.0, n)); a = rg.uniform(0, 6.28, n); W = raio_no_nivel(perfil, niv(f0)); ini = np.sqrt(rg.uniform(.02, 1, n)) * W if prontas else rg.uniform(.003, .007, n)
    centro = np.zeros(2) if prontas else alvo; xy = centro + np.stack([np.cos(a), np.sin(a)], 1) * ini[:, None]; g_ = rg.uniform(0, 6.28, n); q_ = np.sqrt(rg.uniform(.10, 1, n)); O = []; r = np.zeros(n); vazio = D0 = _denso(perfil)[0, 1] + .0015
    for i in range(n):
        o = bpy.data.objects.new(f"{nome}_{i:03d}", molde[i % 5]); o["liquido"] = nome; o.rotation_euler[2] = float(a[i]); _colecao(nome).objects.link(o); O.append(o)  # noqa: F821
    def acomoda(z, voltas):
        W = raio_no_nivel(perfil, z)
        for _ in range(voltas):
            d = xy[:, None] - xy[None]; q = np.maximum(np.linalg.norm(d, axis=2), 1e-9) + np.eye(n); falta = np.clip((r[:, None] + r[None]) * 1.12 - q, 0, None) * ((r[:, None] > 0) & (r[None] > 0)); xy[:] += (d / q[..., None] * falta[..., None] * .5).sum(1)
            w = np.linalg.norm(xy, axis=1) + 1e-9; xy[:] *= np.minimum(1, np.maximum(W - r * 1.12, 0) / w)[:, None]
    if prontas: r[:] = R; acomoda(niv(f0), 120)
    antes = np.zeros(n)
    for f in range(f0, f1 + 1):
        t = (f - f0) / fps; z = niv(f); vivo = (t >= nasce) & (t < morre) & (z > D0); r = np.where(vivo, np.minimum(R, r + R * .25), 0.0)
        o_ = xy - alvo; q = np.linalg.norm(o_, axis=1) + 1e-9; w = np.linalg.norm(xy, axis=1) + 1e-9; W = max(raio_no_nivel(perfil, z), 1e-4); perto = np.clip((w - .55 * W) / (.4 * W), 0, 1)
        v = o_ / q[:, None] * (.020 * np.exp(-q / .009))[:, None] + xy / w[:, None] * (.003 * perto)[:, None] + np.clip((np.stack([np.cos(g_), np.sin(g_)], 1) * (q_ * W)[:, None] - xy) * .7, -.006, .006) + np.stack([-xy[:, 1], xy[:, 0]], 1) / w[:, None] * (.001 * np.sin(a * 5 + .4 * t))[:, None]; xy += v / fps * vivo[:, None]; acomoda(z, 14)
        for i in np.flatnonzero((f in (f0, f1)) | ((f - f0) % passo == 0) & ((r > 0) | (antes > 0)) | ((r > 0) != (antes > 0)) | ((r > 0) & (antes < .97 * R))):
            o = O[i]
            if f > f0 and (r[i] > 0) != (antes[i] > 0): o.scale = (max(float(antes[i]), 1e-7),) * 3; o.keyframe_insert("scale", frame=f - 1)   # nasce e estoura de um quadro para o outro
            o.location = (*map(float, xy[i]), float(z)); o.scale = (max(float(r[i]), 1e-7),) * 3; o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        antes = r.copy()
    return O


# ---- materiais
class _NosLiq:
    def __init__(s, nome):
        s.mat = bpy.data.materials.get(nome) or bpy.data.materials.new(nome); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.t.nodes.clear(); s.x = 0; s.saida = s.n("OutputMaterial")
    def n(s, tipo, ent=None, **p):
        a = s.t.nodes.new("ShaderNode" + tipo); s.x -= 40; a.location = (s.x, 0)
        for k, v in p.items(): setattr(a, k, v)
        for k, v in (ent or {}).items(): s.liga(v, a.inputs[k])
        return a
    def liga(s, v, soq):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, soq)
        else: soq.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and soq.type == "RGBA" else v
    def m(s, op, a, b=0.0): return s.n("Math", {0: a, 1: b}, operation=op).outputs[0]
    def faixa(s, v, a, b, x=0.0, y=1.0): return s.n("MapRange", {0: v, 1: a, 2: b, 3: x, 4: y}, interpolation_type="SMOOTHSTEP").outputs[0]
    def mist(s, f, a, b): k = s.n("Mix", data_type="RGBA"); s.liga(f, k.inputs[0]); s.liga(a, k.inputs[6]); s.liga(b, k.inputs[7]); return k.outputs[2]
    def tempo(s, vel):
        """Valor que anda com o tempo; expressao simples, roda com Auto Run desligado."""
        v = s.n("Value"); fps = bpy.context.scene.render.fps; v.outputs[0].driver_add("default_value").driver.expression = f"frame*{vel / fps:.6f}"; return v.outputs[0]


def mat_liquido(nome, cor, turvo=1.0, escurece_m=.02, ior=1.34):
    """turvo=1: leite, molho, tinta (a luz espalha logo abaixo da pele).
    turvo=0: agua, cha, refrigerante, cafe coado: transparente, e `cor` e o que se
    ve atraves de `escurece_m` metros dele."""
    k = _NosLiq(nome)
    if turvo > .5:
        p = k.n("BsdfPrincipled", {"Base Color": cor, "Roughness": .12, "IOR": ior, "Subsurface Weight": 1.0, "Subsurface Radius": (1, .62, .3), "Subsurface Scale": .0008}); k.liga(p.outputs[0], k.saida.inputs[0]); return k.mat
    p = k.n("BsdfPrincipled", {"Base Color": (1, 1, 1), "Roughness": 0.0, "IOR": ior, "Transmission Weight": 1.0}); k.liga(p.outputs[0], k.saida.inputs[0])
    c = [min(.999, max(1e-4, x)) for x in cor]; s = [-math.log(x) / escurece_m for x in c]; d = max(s); a = k.n("VolumeAbsorption", {"Color": tuple(1 - x / d for x in s), "Density": d}); k.liga(a.outputs[0], k.saida.inputs["Volume"]); return k.mat


def mat_espuma(nome, alvo=(0, 0), clara=(.56, .37, .19), escura=(.26, .100, .032), mancha_m=.009, brilho=.10, poros=1.0, mexe=1.0):
    """Creme de cafe, espuma de leite ou de cerveja (trocar as duas cores).
    `escura` e a mancha onde o fio cai; mancha_m=0 tira. poros: bolhinhas com
    menos de 1 mm, que sao desenho e nao malha. Coordenada do MUNDO: a espuma
    nao estica quando o nivel sobe."""
    k = _NosLiq(nome); pos = k.n("NewGeometry").outputs["Position"]; xy = k.n("VectorMath", {0: pos, 1: (1, 1, 0)}, operation="MULTIPLY").outputs[0]; ru = lambda e, d=3.0, v=xy: k.n("TexNoise", {"Vector": v, "Scale": e, "Detail": d}).outputs[0]
    torce = k.n("VectorMath", {0: k.n("TexNoise", {"Vector": xy, "Scale": 160.0, "Detail": 2.0}).outputs[1], 1: (.004, .004, 0), 2: xy}, operation="MULTIPLY_ADD").outputs[0]
    dist = k.n("VectorMath", {0: torce, 1: (alvo[0] + .002, alvo[1] + .002, 0)}, operation="DISTANCE").outputs["Value"]; f = k.faixa(dist, 0.0, max(mancha_m, 1e-5) * 2, 1.0 if mancha_m else 0.0, 0.0)
    cor = k.mist(f, clara, escura); cor = k.n("HueSaturation", {"Color": cor, "Value": k.faixa(ru(150.0, 5.0), .3, .7, .88, 1.08)}).outputs[0]; bordo = None; alt = None; onde = ru(130.0)
    for esc, lo, hi, dens in ((1000.0, .12, .34, .35), (2500.0, .14, .36, .55), (5600.0, .2, .42, .7)):
        vo = k.n("TexVoronoi", {"Vector": torce, "Scale": esc}, voronoi_dimensions="2D"); c = k.n("SeparateColor", {0: vo.outputs["Color"]}); r = k.m("ADD", lo, k.m("MULTIPLY", k.m("POWER", c.outputs[1], 2.0), hi - lo)); u = k.m("DIVIDE", vo.outputs["Distance"], r)
        tem = k.m("MULTIPLY", k.m("LESS_THAN", c.outputs[0], k.faixa(onde, .35, .65, dens * .3, dens)), k.m("LESS_THAN", u, 1.0)); fundo = k.m("MULTIPLY", tem, k.m("MULTIPLY", k.m("SQRT", k.m("MAXIMUM", k.m("SUBTRACT", 1.0, k.m("MULTIPLY", u, u)), 0.0)), .45 / esc)); aro = k.m("MULTIPLY", tem, k.faixa(u, .4, 1.0, 0.0, .5 * poros))
        alt = fundo if alt is None else k.m("ADD", alt, fundo); bordo = aro if bordo is None else k.m("MAXIMUM", bordo, aro)
    cor = k.mist(bordo, cor, tuple(.45 * x for x in escura)); b = k.n("Bump", {"Strength": .8 * poros, "Distance": 1.0, "Height": alt})
    if mexe:                                                 # pele que ferve so onde o fio bate
        n4 = k.n("TexNoise", {"Vector": pos, "W": k.tempo(2.4), "Scale": 420.0, "Detail": 3.0}, noise_dimensions="4D"); b = k.n("Bump", {"Strength": k.faixa(dist, 0.0, .010, .8 * mexe, 0.0), "Distance": .0010, "Height": n4.outputs[0], "Normal": b.outputs[0]})
    p = k.n("BsdfPrincipled", {"Base Color": cor, "Roughness": .22, "IOR": 1.34, "Subsurface Weight": 1.0, "Subsurface Radius": (1, .62, .3), "Subsurface Scale": .0004, "Emission Color": cor, "Emission Strength": brilho, "Normal": b.outputs[0]}); k.liga(p.outputs[0], k.saida.inputs[0]); return k.mat


def mats_bolha(nome, aro=(.56, .37, .19), tigela=(.27, .125, .048)):
    """Os tres materiais da bolha, na ordem da malha."""
    a = mat_liquido(nome + "_ARO", aro); t = mat_liquido(nome + "_TIGELA", tigela); k = _NosLiq(nome + "_PELICULA"); fr = k.n("Fresnel", {0: 1.5}).outputs[0]; tr = k.n("BsdfTransparent", {0: (.97, .95, .92)}); g = k.n("BsdfAnisotropic" if hasattr(bpy.types, "ShaderNodeBsdfAnisotropic") else "BsdfGlossy", {"Roughness": .06})
    m = k.n("MixShader", {0: k.m("MINIMUM", fr, .30), 1: tr.outputs[0], 2: g.outputs[0]}); k.liga(m.outputs[0], k.saida.inputs[0]); return [a, t, k.mat]


def vapor(nome, base, raio, altura=.10, forca=1.0, sobe_m_s=.09, transparente_m=.012):
    """Caixa de volume com vapor desenhado. Quase nada dentro do copo, branco
    acima da borda (`base` = centro da borda), some no topo. Nao desvia do que
    esta no caminho. Sem sombra: fino demais, e render mais rapido."""
    _liquido_livre(nome); R = raio * 1.5; V = [(x * R, y * R, z) for z in (-transparente_m, altura) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    k = _NosLiq("MAT_" + nome); o = _objeto_malha(nome, V, F, [k.mat]); o.data.polygons.foreach_set("use_smooth", [False] * 6); o.location = base; o.visible_shadow = False; o.display_type = "WIRE"
    p = k.n("TexCoord").outputs["Object"]; s = k.n("SeparateXYZ", {0: p}); z = s.outputs[2]; u = k.m("DIVIDE", z, altura)
    sob = k.n("CombineXYZ", {2: k.m("MULTIPLY", k.tempo(sobe_m_s), -1.0)}).outputs[0]; q = k.n("VectorMath", {0: k.n("VectorMath", {0: p, 1: (1, 1, .42)}, operation="MULTIPLY").outputs[0], 1: sob}, operation="ADD").outputs[0]
    dobra = k.n("TexNoise", {"Vector": q, "Scale": 28.0, "Detail": 1.0}).outputs[1]; q2 = k.n("VectorMath", {0: dobra, 1: (.035, .035, .02), 2: q}, operation="MULTIPLY_ADD").outputs[0]; n = k.n("TexNoise", {"Vector": q2, "Scale": 62.0, "Detail": 2.5, "Roughness": .5}).outputs[0]
    fiapo = k.m("POWER", k.faixa(k.m("ABSOLUTE", k.m("SUBTRACT", n, .5)), 0.0, .085, 1.0, 0.0), 1.6); r = k.n("VectorMath", {0: k.n("CombineXYZ", {0: s.outputs[0], 1: s.outputs[1]}).outputs[0]}, operation="LENGTH").outputs["Value"]
    larg = k.m("MULTIPLY", raio, k.faixa(u, 0.0, 1.0, .85, 1.35)); lado = k.faixa(k.m("DIVIDE", r, larg), .25, 1.0, 1.0, 0.0); alt = k.m("MULTIPLY", k.faixa(z, -transparente_m, .4 * altura), k.faixa(u, .35, 1.0, 1.0, 0.0)); lufa = k.faixa(k.n("TexNoise", {"W": k.tempo(.45)}, noise_dimensions="1D").outputs[0], .3, .7, .35, 1.0)
    d = k.m("MULTIPLY", k.m("MULTIPLY", k.m("MULTIPLY", fiapo, lado), k.m("MULTIPLY", alt, lufa)), 38.0 * forca); v = k.n("VolumePrincipled", {"Color": (.97, .97, .97), "Anisotropy": .2, "Density": d}); v.inputs["Density Attribute"].default_value = ""; k.liga(v.outputs[0], k.saida.inputs["Volume"]); return o


# ---- camera de perto
def profundidade_de_campo(lente_mm, fstop, dist_m, sensor_mm=24.89):
    """(perto, longe) em metros a partir da camera. Nitido = menos de 1/1500
    da largura do sensor."""
    f = lente_mm / 1000; c = sensor_mm / 1000 / 1500; H = f * f / (fstop * c) + f
    if dist_m <= f: raise ValueError("foco mais perto que a distancia focal")
    return dist_m * (H - f) / (H + dist_m - 2 * f), (dist_m * (H - f) / (H - dist_m) if dist_m < H else math.inf)


def camera_macro(cam, foco, fstop=8.0):
    """Liga o desfoque com f-stop REAL (a cena esta em metros) e aproxima o
    corte: o padrao de 10 cm apaga a xicara. foco = ponto ou funcao do frame.
    Devolve os milimetros em foco."""
    scn = bpy.context.scene; d = cam.data; d.clip_start = min(d.clip_start, .002); d.dof.use_dof = True; d.dof.focus_object = None; d.dof.aperture_fstop = fstop; fs = range(scn.frame_start, scn.frame_end + 1, 6) if callable(foco) else [None]; bpy.context.view_layer.update()
    for f in fs:
        if f is not None: scn.frame_set(f)
        p = Vector(foco(f) if f is not None else foco); M = cam.matrix_world; x = (p - M.translation).dot(-(M.to_3x3().normalized().col[2]))
        if x <= 0: raise ValueError("o foco esta atras da camera")
        d.dof.focus_distance = x
        if f is not None: d.dof.keyframe_insert("focus_distance", frame=f)
    a, b = profundidade_de_campo(d.lens, fstop, x, d.sensor_width); return round((b - a) * 1000, 1)
