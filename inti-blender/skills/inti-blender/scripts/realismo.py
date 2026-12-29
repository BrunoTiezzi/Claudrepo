# inti-blender / realismo.py
# Etapa OPCIONAL "cenario realista": so quando a cena vai ser vista como
# imagem final ou cenario, nunca para CLAY/ID. A camada que separa
# "renderizou" de "parece foto": uso, poeira, desalinho. Metodo e dosagem em
# references/realismo.md.
#
#   marcar_arestas(obj)              -> atributos "quina" (convexo) e "canto" (concavo)
#   vestir(mat, poeira=.3, ...)      -> camadas de uso na frente do Principled
#   trama_na_distancia(mat, fio, px)  -> fio menor que o pixel vira aspereza, nao serrilha
#   pelo(mat, ...)                   -> veludo, pelucia, tapete: escuro de frente, claro na borda
#   pixel_em_metros(cam, dist)       -> tamanho do pixel naquela distancia
#   desalinhar(objs, graus, mm)      -> ninguem alinha movel com regua
#   desalinhar_grupo(base, filhos)   -> o que esta em cima acompanha o movel
#   conferir_repouso(objs)           -> o que flutua ou afunda, em mm
#   conferir_realismo(objs)          -> o que denuncia CG e da para medir
#
# Regras fisicas (nao trocar uma pela outra):
#   poeira  -> so em face que olha para cima; clareia e tira brilho
#   dedo    -> so muda a RUGOSIDADE, nunca a cor; so onde a mao alcanca
#   risco   -> so aparece no reflexo: bump de 0,2 mm, nunca linha pintada
#   desgaste-> so na quina convexa; sujeira so no canto concavo
#   abrigo  -> po acumulado onde nada esfrega: vao, embaixo, atras (AO)
#
# Nao toca em object.color (contrato do PASS_ID) nem em camera. desalinhar
# MOVE objeto: nunca em peca com evidencia 'medido' sem avisar, e sempre
# antes do gate. As camadas sao nodes procedurais: funcionam em EEVEE e
# Cycles; para glTF/Unreal tem de ser assadas em textura antes.
#
# Testado no Blender 4.4, 4.5 e 5.3.

import bpy
import bmesh
import math
import random

import numpy as np
from mathutils import Matrix, Vector


def marcar_arestas(obj, cheio_graus=30.0, largura_max=.015):
    """Curvatura da propria malha. Precisa de chanfro NA malha: o de
    modificador nao conta. Devolve quantas faces receberam marca; 0 = avisa."""
    me = obj.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    q = np.zeros(len(bm.verts), np.float32); c = q.copy()
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a = e.calc_face_angle_signed(0.0); alvo = q if a > 0 else c
            for v in e.verts: alvo[v.index] = max(alvo[v.index], abs(a))
    # Por CANTO de face, nao por vertice: numa face grande o valor da quina se
    # espalharia ate o meio da porta. So a faixa do chanfro (< 15 mm) recebe.
    faixa = [min(e.calc_length() for e in f.edges) < largura_max for f in bm.faces]; bm.free()
    li = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", li); n = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get("loop_total", n)
    ok = np.repeat(np.array(faixa), n)
    for nome, d in (("quina", q), ("canto", c)):
        a = me.attributes.get(nome)
        if a: me.attributes.remove(a)
        at = me.attributes.new(nome, "FLOAT", "CORNER"); at.data.foreach_set("value", (np.clip(d / math.radians(cheio_graus), 0, 1)[li] * ok).astype(np.float32))
    if not any(faixa):
        print(f"AVISO: '{obj.name}' sem chanfro na malha: desgaste e sujeira nao vao aparecer. "
              + ("O chanfro esta num modificador: aplicar antes." if any(m.type == "BEVEL" for m in obj.modifiers) else "Chanfrar 1,5 a 2 mm."))
    return int(sum(faixa))


class _NosUso:
    def __init__(s, t): s.t = t; s.x = -1500
    def n(s, tipo, ent=None, **p):
        a = s.t.nodes.new("ShaderNode" + tipo); s.x += 40; a.location = (s.x, -700); a.label = "realismo"
        for k, v in p.items(): setattr(a, k, v)
        for k, v in (ent or {}).items(): s.liga(v, a.inputs[k])
        return a
    def liga(s, v, soq):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, soq)
        else: soq.default_value = v
    def m(s, op, a, b=0.0, lim=False): return s.n("Math", {0: a, 1: b}, operation=op, use_clamp=lim).outputs[0]
    def faixa(s, v, a, b, x=0.0, y=1.0): return s.n("MapRange", {0: v, 1: a, 2: b, 3: x, 4: y}, interpolation_type="SMOOTHSTEP").outputs[0]
    def ruido(s, vet, esc, det=3.0, rug=.55): return s.n("TexNoise", {"Vector": vet, "Scale": esc, "Detail": det, "Roughness": rug}).outputs[0]
    def mapa(s, vet, esc, rot=(0, 0, 0), pos=(0, 0, 0)): return s.n("Mapping", {0: vet, 1: pos, 2: rot, 3: esc}).outputs[0]
    def mist(s, f, a, b, modo="MIX"):
        a_ = s.n("Mix", data_type="RGBA", blend_type=modo); s.liga(f, a_.inputs[0]); s.liga(a, a_.inputs[6]); s.liga(b, a_.inputs[7]); return a_.outputs[2]


def vestir(mat, variacao=.25, poeira=0.0, dedos=0.0, riscos=0.0, desgaste=0.0, cor_desgaste=(.45, .27, .13),
           sujeira=0.0, rodape=0.0, semente=0.0, cor_poeira=(.42, .385, .33), abrigo=0.0, abrigo_m=.12):
    """Quantidades 0..1. Referencia: poeira .25 = limpo na semana passada,
    .6 = topo de estante; dedos .3 = mesa, .8 = controle remoto."""
    t = mat.node_tree; p = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if p is None or mat.get("realismo"): return mat
    mat["realismo"] = 1; k = _NosUso(t); obj = k.n("TexCoord").outputs["Object"]; geo = k.n("NewGeometry"); d = (semente * 1.7, semente * 3.1, semente * 2.3); co = k.mapa(obj, (1, 1, 1), pos=d)
    def atual(nome):
        s = p.inputs[nome]; return s.links[0].from_socket if s.is_linked else (tuple(s.default_value) if s.type == "RGBA" else s.default_value)
    cor, rug = atual("Base Color"), atual("Roughness"); grande = k.ruido(co, 2.3, 4); medio = k.ruido(co, 17, 3)
    if variacao:                                             # nenhuma cor e chapada: desbote largo + mancha media
        v = k.m("ADD", k.faixa(grande, .3, .7, 1 - .42 * variacao, 1 + .30 * variacao), k.faixa(medio, .3, .7, -.12 * variacao, .12 * variacao))
        cor = k.n("HueSaturation", {"Hue": k.faixa(medio, .3, .7, .5 - .014 * variacao, .5 + .014 * variacao), "Saturation": k.faixa(grande, .3, .7, 1.06, 1 - .22 * variacao), "Value": v, "Color": cor}).outputs[0]
        rug = k.m("ADD", rug, k.faixa(k.ruido(co, 7, 4), .3, .7, -.16 * variacao, .30 * variacao), True)
    if desgaste:
        q = k.n("Attribute", attribute_name="quina").outputs["Fac"]; f = k.m("MULTIPLY", k.faixa(k.m("ADD", k.m("MULTIPLY", q, .62), k.m("MULTIPLY", k.ruido(co, 42, 5, .7), .62)), .62, .84), k.m("MULTIPLY", k.faixa(q, .05, .4), k.faixa(k.ruido(co, 4.5, 2), .42, .60)))
        f = k.m("MULTIPLY", f, desgaste, True); cor = k.mist(f, cor, (*cor_desgaste, 1)); rug = k.m("ADD", rug, k.m("MULTIPLY", f, .22), True)
    if sujeira:
        f = k.m("MULTIPLY", k.m("MULTIPLY", k.n("Attribute", attribute_name="canto").outputs["Fac"], k.faixa(k.ruido(co, 30, 4), .3, .65, .25, 1)), sujeira, True); cor = k.mist(f, cor, (.05, .04, .03, 1))
    if abrigo:                                               # saldo: junta onde e fechado, sai onde se esfrega (quina)
        ao = k.n("AmbientOcclusion", {"Distance": abrigo_m}, samples=16).outputs["AO"]; f = k.m("MULTIPLY", k.faixa(ao, .80, .25), k.faixa(k.ruido(co, 19, 4), .25, .60, .45, 1)); f = k.m("MULTIPLY", f, k.m("SUBTRACT", 1.0, k.n("Attribute", attribute_name="quina").outputs["Fac"]))
        f = k.m("MULTIPLY", f, abrigo, True); cor = k.mist(k.m("MULTIPLY", f, .55), cor, (.13, .11, .09, 1)); rug = k.m("ADD", rug, k.m("MULTIPLY", f, .30), True)
    if rodape:                                               # chute, vassoura, pano: os 50 cm de baixo
        z = k.n("SeparateXYZ", {0: geo.outputs["Position"]}).outputs[2]; f = k.m("MULTIPLY", k.m("MULTIPLY", k.faixa(z, .50, .03), k.faixa(k.ruido(co, 23, 4, .7), .44, .74)), rodape, True); cor = k.mist(k.m("MULTIPLY", f, .5), cor, (.16, .135, .11, 1))
    if dedos:                                                # so rugosidade
        area = k.faixa(k.ruido(co, 3.1, 2), .46, .62); dd = k.n("TexVoronoi", {"Vector": k.mapa(co, (1, 1, .62)), "Scale": 46.0}, feature="SMOOTH_F1").outputs[0]
        f = k.m("MULTIPLY", k.m("ADD", k.m("MULTIPLY", k.faixa(dd, .42, .18), .7), k.m("MULTIPLY", k.faixa(k.ruido(k.mapa(co, (1, 5, 1), (0, 0, .5)), 9, 3), .45, .7), .5)), k.m("MULTIPLY", area, dedos), True)
        rug = k.m("ADD", rug, k.m("MULTIPLY", f, .34), True)
    if riscos:                                               # fio de cabelo, so no reflexo
        r = None
        for i, (a, e) in enumerate(((.35, 210), (-1.1, 260), (1.9, 180))):
            h = k.faixa(k.ruido(k.mapa(co, (3.0, e, e), (0, 0, a), (i, 0, 0)), 1.0, 1.0, .3), .70, .78); r = h if r is None else k.m("MAXIMUM", r, h)
        r = k.m("MULTIPLY", r, k.faixa(grande, .40, .62)); b = k.n("Bump", {"Strength": min(1, riscos), "Distance": .0002, "Height": r}, invert=True); s = p.inputs["Normal"]
        if s.is_linked: t.links.new(s.links[0].from_socket, b.inputs["Normal"])
        t.links.new(b.outputs[0], s); rug = k.m("ADD", rug, k.m("MULTIPLY", r, .20 * riscos), True)
    if poeira:                                               # assenta em cima, pesa no angulo rasante
        cima = k.faixa(k.n("SeparateXYZ", {0: geo.outputs["Normal"]}).outputs[2], .35, .95); ras = k.m("ADD", .55, k.m("MULTIPLY", k.m("POWER", k.n("LayerWeight", {0: .32}).outputs["Facing"], 2.2), 1.6))
        filme = k.m("MULTIPLY", k.m("ADD", .35, k.faixa(k.ruido(co, 260, 3, .7), .42, .72, 0, .9)), k.faixa(k.ruido(co, 2.6, 3), .30, .72, .30, 1.2)); f = k.m("MINIMUM", k.m("MULTIPLY", k.m("MULTIPLY", filme, ras), k.m("MULTIPLY", cima, poeira)), .85)
        cor = k.mist(f, cor, (*cor_poeira, 1)); rug = k.m("ADD", rug, k.m("MULTIPLY", f, .55), True); cw = p.inputs["Coat Weight"]
        if not cw.is_linked: k.liga(k.m("MULTIPLY", cw.default_value, k.m("SUBTRACT", 1.0, f)), cw)
    k.liga(cor, p.inputs["Base Color"]); k.liga(rug, p.inputs["Roughness"]); return mat


def pixel_em_metros(cam, dist_m, largura_px=None):
    """Largura de um pixel a `dist_m` da camera."""
    r = bpy.context.scene.render; return dist_m * cam.data.sensor_width / cam.data.lens / (largura_px or r.resolution_x * r.resolution_percentage / 100)


def trama_na_distancia(mat, fio_m, pixel_m, minimo=.15):
    """Fio com menos de ~2 pixels nao se ve: serrilha, faz desenho ondulado e
    pisca com a camera andando. Aqui ele se apaga ate a propria media, e o
    relevo que some volta como rugosidade. `fio_m` = distancia entre fios;
    `pixel_m` = pixel_em_metros na distancia MAIS PROXIMA em que a peca
    aparece. `minimo` = quanto da trama fica. Rodar antes de vestir.
    Devolve quanto ficou (1 = intacta)."""
    t = mat.node_tree; p = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if p is None or "trama" in mat: return mat.get("trama", 1.0)
    x = min(1.0, max(0.0, (fio_m / pixel_m - 1.5) / 2.5)); fica = max(minimo, x * x * (3 - 2 * x)); mat["trama"] = fica
    if fica >= 1: return 1.0
    k = _NosUso(t); some = 0.0
    for n in t.nodes:
        if n.type in ("NORMAL_MAP", "BUMP") and n.label != "realismo": f = n.inputs["Strength"].default_value; n.inputs["Strength"].default_value = f * fica; some = max(some, min(f, 1.5) * (1 - fica))
    s = p.inputs["Base Color"]
    if s.is_linked and s.links[0].from_node.type == "TEX_IMAGE" and s.links[0].from_node.image:
        o = s.links[0].from_socket; im = s.links[0].from_node.image; v = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(v); v = v.reshape(-1, im.channels)[:, :3]
        if im.colorspace_settings.name == "sRGB" and not im.is_float: v = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
        t.links.new(k.mist(fica, (*[float(c) for c in v.mean(0)], 1), o), s)
    r = p.inputs["Roughness"]
    if r.is_linked: t.links.new(k.m("ADD", r.links[0].from_socket, .12 * some, True), r)
    else: r.default_value = min(1.0, r.default_value + .12 * some)
    return fica


def pelo(mat, borda=.5, fundo=.55, mao=.4, escala=7.0):
    """Veludo, pelucia, tapete alto. De frente se olha para dentro dos fios
    (escuro); de lado, para o corpo deles (claro). `mao` = faixas onde o pelo
    foi empurrado. Rodar antes de vestir. O termo depende do angulo de visao:
    nao assa em textura; no Unreal usar o modelo Cloth."""
    t = mat.node_tree; p = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if p is None or mat.get("pelo"): return mat
    mat["pelo"] = 1; k = _NosUso(t); s = p.inputs["Base Color"]; cor = s.links[0].from_socket if s.is_linked else tuple(s.default_value); obj = k.n("TexCoord").outputs["Object"]
    # a mao nao pinta: inclina o fio. O ruido entorta a normal que decide "de frente ou de lado"
    onda = k.ruido(k.mapa(obj, (1, 1, .45), (.3, .2, .5)), escala, 1.5, .4); b = k.n("Bump", {"Strength": min(1, mao), "Distance": .35 / escala, "Height": k.faixa(onda, .40, .60)})
    lado = k.m("POWER", k.n("LayerWeight", {0: .5, 1: b.outputs[0]}).outputs["Facing"], 1.25); f = k.m("ADD", 1 - fundo, k.m("MULTIPLY", lado, fundo + 2 * borda)); h = k.n("HueSaturation", {"Value": k.m("MAXIMUM", f, .15), "Color": cor}); t.links.new(h.outputs[0], s)
    p.inputs["Sheen Weight"].default_value = max(p.inputs["Sheen Weight"].default_value, .35 * borda); p.inputs["Sheen Roughness"].default_value = .35; p.inputs["Specular IOR Level"].default_value = .15; return mat


def desalinhar(objs, graus=1.2, mm=6.0, semente=1):
    """Gira em Z (0,35 a 1 x `graus`) e empurra no chao (ate `mm`). Para peca
    solta; movel com coisas em cima vai por desalinhar_grupo."""
    r = random.Random(semente)
    for o in objs:
        s = r.choice((-1, 1)); o.rotation_euler[2] += math.radians(s * r.uniform(.35, 1) * graus); o.location.x += r.uniform(-mm, mm) / 1000; o.location.y += r.uniform(-mm, mm) / 1000
    bpy.context.view_layer.update()


def desalinhar_grupo(base, filhos=(), graus=1.2, semente=1):
    """Gira o movel e tudo o que esta apoiado nele em torno do pivo do movel,
    para nada ficar para tras nem no ar."""
    rr = random.Random(semente); a = math.radians(rr.choice((-1, 1)) * rr.uniform(.5, 1) * graus)
    q = Matrix.Rotation(a, 4, "Z"); piv = base.location.copy()
    for o in (base, *filhos): o.location = piv + q @ (o.location - piv); o.rotation_euler[2] += a
    bpy.context.view_layer.update(); return round(math.degrees(a), 2)


def conferir_repouso(objs, folga_mm=1.5):
    """Raio para baixo a partir dos pontos mais baixos. Lista vazia = passou.
    [(nome, folga em mm, apoio)]: positivo = no ar, negativo = afundado.
    Quadro, luminaria e cortina ficam pendurados: nao passar aqui. Pe de
    movel afundado no pelo do tapete e esperado."""
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; ruins = []
    for o in objs:
        if o.type != "MESH": continue
        vs = sorted((o.matrix_world @ v.co for v in o.data.vertices), key=lambda v: v.z); baixos = vs[:24] + vs[24:max(25, len(vs)//8):max(1, len(vs)//160)]; melhor = None
        for v in baixos:
            q = v + Vector((0, 0, .02)); resto = .5
            for _ in range(8):
                ok, h, n, _i, ob, _m = sc.ray_cast(dg, q, Vector((0, 0, -1)), distance=resto)
                if not ok: break
                if ob.name != o.name:
                    g = v.z - h.z
                    if melhor is None or abs(g) < abs(melhor[0]): melhor = (g, ob.name)
                    break
                resto -= (h - q).length + 1e-4; q = h - Vector((0, 0, 1e-4))
        if melhor is None: ruins.append((o.name, None, "nada embaixo"))
        elif abs(melhor[0]) * 1000 > folga_mm: ruins.append((o.name, round(melhor[0] * 1000, 1), melhor[1]))
    return ruins


def conferir_realismo(objs):
    """Os denunciantes que da para medir. Lista de frases; vazia = passou."""
    p = []; vistos = set()
    for o in objs:
        if o.type != "MESH": continue
        bm = bmesh.new(); bm.from_mesh(o.data); viva = sum(e.calc_length() for e in bm.edges if len(e.link_faces) == 2 and abs(e.calc_face_angle(0)) > math.radians(70)); bm.free()
        if viva > .05 and any(m.type == "BEVEL" for m in o.modifiers): p.append(f"{o.name}: chanfro so no modificador (aplicar antes de marcar_arestas, ou o uso nao aparece)")
        elif viva > .05: p.append(f"{o.name}: {viva:.1f} m de aresta viva (chanfrar 0,5 a 3 mm)")
        if abs(math.degrees(o.rotation_euler[2]) % 90) < 1e-3: p.append(f"{o.name}: alinhado com a parede ao milimetro")
        for s in o.material_slots:
            m = s.material
            if m and m.name not in vistos and m.use_nodes:
                vistos.add(m.name); b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if b and not b.inputs["Roughness"].is_linked: p.append(f"{m.name}: rugosidade constante")
                if b and not b.inputs["Base Color"].is_linked: p.append(f"{m.name}: cor chapada")
    return p
