# inti-blender / antes_do_render.py
# Defeitos que so aparecem depois de horas de render, achados em segundos.
#
#   preparar_final()                                    # depois de um blocking
#   E = antes_do_render(); print(relatorio_render(E))   # antes
#   print(conferir_render('/caminho/quadro.png'))       # depois
#
# Ideia de checar antes: Infinigen (BSD-3). Codigo proprio.

import os

import bpy
import numpy as np


def _nos_todos(tree, vistos=None):
    vistos = set() if vistos is None else vistos
    for n in (tree.nodes if tree else ()):
        yield n
        if n.type == "GROUP" and n.node_tree and n.node_tree.name not in vistos:
            vistos.add(n.node_tree.name)
            yield from _nos_todos(n.node_tree, vistos)


def _tem_luz(scn):
    if any(o.type == "LIGHT" and not o.hide_render and o.data.energy > 0 for o in scn.objects):
        return True
    for o in scn.objects:
        if o.hide_render:
            continue
        for sl in o.material_slots:
            for n in _nos_todos(sl.material.node_tree if sl.material else None):
                k = {"EMISSION": "Strength", "BSDF_PRINCIPLED": "Emission Strength"}.get(n.type)
                if k and (n.inputs[k].is_linked or n.inputs[k].default_value > 0):
                    return True
    w = scn.world
    if w is None:
        return False
    fundos = [n for n in _nos_todos(w.node_tree) if n.type == "BACKGROUND"]
    if not fundos:
        return max(w.color) > 0
    return any((n.inputs[1].is_linked or n.inputs[1].default_value > 0) and (n.inputs[0].is_linked or max(n.inputs[0].default_value[:3]) > 0) for n in fundos)


def _checar_material(o, m, E, feitos):
    nos = list(_nos_todos(m.node_tree))
    if any(n.bl_idname == "ShaderNodeTexCoord" and n.outputs["UV"].is_linked for n in nos) and o.type == "MESH":
        L = o.data.uv_layers.active
        if L is None:
            E.append(("erro", o.name, f"material '{m.name}' pede UV e o objeto nao tem"))
        elif len(L.data):
            a = np.empty(len(L.data) * 2, np.float32)
            L.data.foreach_get("uv", a)
            if np.prod(np.ptp(a.reshape(-1, 2), axis=0)) < 1e-9:
                E.append(("erro", o.name, "UV colapsada num ponto ou linha"))
    if m.name in feitos:
        return
    feitos.add(m.name)
    for n in nos:
        if n.bl_idname != "ShaderNodeTexImage" or not any(s.is_linked for s in n.outputs):
            continue
        if n.image is None:
            E.append(("erro", m.name, "no de imagem vazio (sai rosa ou preto)"))
        elif n.image.source == "FILE" and not n.image.packed_file and not os.path.exists(bpy.path.abspath(n.image.filepath, library=n.image.library)):
            E.append(("erro", m.name, f"textura sumiu do disco: {n.image.filepath}"))


def preparar_final(amostras=256, motor="CYCLES", view="AgX"):
    """Tira a cena do modo blocking: motor de verdade, denoise, view de foto e
    dither (sem ele, ceu e parede lisa saem em faixas). O setup_cena desliga
    os dois ultimos por causa do PASS_ID; os passes devolvem o que estiver."""
    scn = bpy.context.scene
    scn.render.engine = motor
    if motor == "CYCLES":
        scn.cycles.samples, scn.cycles.use_denoising = amostras, True
    scn.view_settings.view_transform, scn.view_settings.look = view, "None"
    scn.render.dither_intensity = 1.0
    return f"{motor}, {amostras} amostras, {view}, dither 1"


def antes_do_render(cam=None, frames=None, grade=(96, 54), min_pct=.15):
    """Lista de (gravidade, quem, problema). Vazia = passou.

    erro  = o render sai errado. aviso = pode ser de proposito, olhar.
    frames: onde lancar os raios da camera; padrao inicio, meio e fim.
    Material com escolha por no (Switch, Attribute) nao e simulado.
    """
    scn = bpy.context.scene
    cam = cam or scn.camera
    if cam is None:
        return [("erro", "-", "cena sem camera ativa")]
    E, feitos = [], set()
    dg = bpy.context.evaluated_depsgraph_get()
    if scn.render.engine == "BLENDER_WORKBENCH":
        E.append(("erro", "-", "motor do blocking (Workbench): preparar_final()"))
    if scn.render.dither_intensity == 0 and scn.render.image_settings.color_depth == "8":
        E.append(("aviso", "-", "dither 0, do blocking: degrade em 8 bits sai em faixas. preparar_final()"))
    if not _tem_luz(scn):
        E.append(("erro", "-", "nenhuma luz, emissor ou mundo aceso: sai preto"))
    for o in scn.objects:
        if o.type not in {"MESH", "CURVE", "SURFACE", "FONT"} or not o.visible_get():
            continue
        if o.hide_render:
            E.append(("aviso", o.name, "aparece no viewport e some no render"))
            continue
        eixos = [c.length for c in o.matrix_world.to_3x3().col]   # relativo: objeto de 1 mm, ou encolhido por igual para sumir, nao e defeito
        if min(eixos) <= 1e-6 * max(eixos):
            E.append(("erro", o.name, "escala zero em algum eixo"))
            continue
        if o.type == "MESH":
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            if len(me.vertices):
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                if not np.isfinite(co).all():
                    E.append(("erro", o.name, "vertice com coordenada invalida (NaN)"))
            ev.to_mesh_clear()
        for sl in o.material_slots:
            if sl.material:
                _checar_material(o, sl.material, E, feitos)

    atual = scn.frame_current
    if frames is None:
        frames = sorted({scn.frame_start, (scn.frame_start + scn.frame_end) // 2, scn.frame_end})
    W, H = grade
    costas, perto = {}, {}
    for f in frames:
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        tr, _br, bl, tl = [cam.matrix_world @ v for v in cam.data.view_frame(scene=scn)]
        o0 = cam.matrix_world.translation.copy()
        for j in range(H):
            for i in range(W):
                d = (tl + (tr - tl) * ((i + .5) / W) + (bl - tl) * ((j + .5) / H) - o0).normalized()
                q = o0
                for _ in range(6):                      # atravessa o que a camera nao ve
                    ok, p, n, _k, ob, _m = scn.ray_cast(dg, q, d)
                    if not ok or not (ob.hide_render or not ob.visible_camera):
                        break
                    q = p + d * 1e-4
                if not ok:
                    continue
                if n.dot(d) > 0:
                    costas.setdefault(ob.name, {}).setdefault(f, 0)
                    costas[ob.name][f] += 1
                if (p - o0).length < cam.data.clip_start:
                    perto[ob.name] = f
    scn.frame_set(atual)
    for k, v in costas.items():
        pct = 100 * max(v.values()) / (W * H)
        if pct >= min_pct:
            E.append(("aviso", k, f"face de costas para a camera em {pct:.1f}% do quadro: some no Unreal se o material nao for de dois lados"))
    for k, f in perto.items():
        E.append(("erro", k, f"mais perto que o corte da camera (clip_start) no quadro {f}"))
    return sorted(E, key=lambda e: (e[0] != "erro", e[1]))


def relatorio_render(E):
    if not E:
        return "ANTES DO RENDER: PASSOU"
    n = sum(e[0] == "erro" for e in E)
    return "\n".join([f"ANTES DO RENDER: {'FALHOU' if n else 'PASSOU COM AVISOS'} ({n} erros, {len(E) - n} avisos)"] + [f"  {g}: {q}: {p}" for g, q, p in E])


def conferir_render(caminho, escuro=.004, estourado=.25):
    """Olha o arquivo pronto: preto, NaN ou estourado. Para PNG/JPG/EXR."""
    i = bpy.data.images.load(bpy.path.abspath(caminho), check_existing=False)
    try:
        if not i.size[0]:
            return {"ok": False, "problemas": ["arquivo nao abre"]}
        a = np.empty(len(i.pixels), np.float32)
        i.pixels.foreach_get(a)
        a = a.reshape(-1, i.channels)[:, :3]
    finally:
        bpy.data.images.remove(i)
    ruim = ~np.isfinite(a).all(1)
    b = a[~ruim]
    media = float(b.mean()) if len(b) else 0.0
    est = float((b.min(1) >= .999).mean()) if len(b) else 0.0
    P = []
    if ruim.any():
        P.append(f"{int(ruim.sum())} pixels invalidos (NaN)")
    if media <= escuro:
        P.append("quadro praticamente preto")
    if est > estourado:
        P.append(f"{100 * est:.0f}% do quadro em branco puro")
    return {"ok": not P, "media": round(media, 4), "branco_puro_pct": round(100 * est, 2), "problemas": P}
