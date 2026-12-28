# inti-blender / luz.py
# Exposicao que vira potencia de luz, e grupos de luz: trocar a intensidade e
# a cor de cada luz DEPOIS do render, sem renderizar de novo (so Cycles).
#
#   exposicao_nas_luzes()
#   grupos_de_luz()                                   # um grupo por luz
#   arq = render_grupos('/caminho/shot_f0001.exr')
#   misturar(arq, {'Sol': .4, 'Abajur': (2, 1.6, 1.2)}, '/caminho/noite.png')

import os
import re
import struct

import bpy
import numpy as np

# usa _nos_todos de antes_do_render.py


def exposicao_nas_luzes():
    """Passa a exposicao do color management para luzes, emissores e mundo, e
    zera a exposicao. A imagem nao muda. Fazer antes de exportar: o Unreal e o
    EXR nao levam a exposicao do Blender. Devolve (ganho, [o que ficou de
    fora]): valor ligado a outro no ou animado precisa ser ajustado a mao."""
    scn = bpy.context.scene
    g = 2.0 ** scn.view_settings.exposure
    fora, feitos = [], set()
    for o in scn.objects:
        if o.type == "LIGHT" and o.data.name not in feitos:
            feitos.add(o.data.name)
            ad = o.data.animation_data
            if ad and (ad.action or ad.drivers):
                fora.append(f"luz {o.data.name} (animada)")
            else:
                o.data.energy *= g
    donos = [(m.name, m.node_tree) for m in bpy.data.materials if m.users and m.node_tree]
    if scn.world and scn.world.node_tree:
        donos.append((scn.world.name, scn.world.node_tree))
    vistos = set()
    for nome, t in donos:
        for n in _nos_todos(t):  # noqa: F821
            k = {"EMISSION": "Strength", "BSDF_PRINCIPLED": "Emission Strength", "BACKGROUND": "Strength"}.get(n.type)
            if not k:
                continue
            s = n.inputs[k]
            if s.as_pointer() in vistos:
                continue
            vistos.add(s.as_pointer())
            if s.is_linked:
                fora.append(f"{nome}: {n.name} (ligado a outro no)")
            else:
                s.default_value *= g
    scn.view_settings.exposure = 0.0
    return g, fora


def _emite(o):
    for sl in o.material_slots:
        for n in _nos_todos(sl.material.node_tree if sl.material else None):  # noqa: F821
            if n.type == "EMISSION":
                return True
            if n.type == "BSDF_PRINCIPLED" and (n.inputs["Emission Strength"].is_linked or n.inputs["Emission Strength"].default_value > 0) and (n.inputs["Emission Color"].is_linked or max(n.inputs["Emission Color"].default_value[:3]) > 0):
                return True
    return False


def grupos_de_luz(mapa=None):
    """Separa as luzes em grupos. mapa: {'grupo': [nomes de objetos]}; o que
    nao estiver nele, e tudo quando mapa=None, vira um grupo por luz ou objeto
    emissor. O mundo e sempre 'Mundo'. Devolve {grupo: [objetos]}."""
    scn, vl = bpy.context.scene, bpy.context.view_layer
    de = {n: g for g, ns in (mapa or {}).items() for n in ns}
    falta = [n for n in de if n not in scn.objects]
    if falta:
        raise ValueError(f"nao estao na cena: {falta}")
    R = {}
    for o in scn.objects:
        if o.type == "LIGHT" or _emite(o):
            R.setdefault(re.sub(r"[^\w-]", "_", de.get(o.name, o.name)), []).append(o)
    tem = {g.name for g in vl.lightgroups}
    for g in [*R, "Mundo"]:
        if g not in tem:
            vl.lightgroups.add(name=g)
    for g, os_ in R.items():
        for o in os_:
            o.lightgroup = g
    if scn.world:
        scn.world.lightgroup = "Mundo"
    return {g: [o.name for o in v] for g, v in R.items()}


def render_grupos(caminho):
    """Renderiza o quadro atual em EXR multicamada sem compressao (float), que
    o misturar() le. Devolve o caminho. A configuracao de saida volta ao que
    era. O denoise do Cycles limpa so a imagem final, nao os grupos: usar mais
    amostras, ou limpar no Resolve/compositor."""
    scn = bpy.context.scene
    if scn.render.engine != "CYCLES":
        raise RuntimeError("grupos de luz so existem no Cycles")
    im = scn.render.image_settings
    g = [(im, k, getattr(im, k)) for k in ("media_type", "file_format", "color_mode", "color_depth", "exr_codec") if hasattr(im, k)] + [(scn.render, "filepath", scn.render.filepath)]
    try:
        if hasattr(im, "media_type"):
            im.media_type = "MULTI_LAYER_IMAGE"
        im.file_format = "OPEN_EXR_MULTILAYER"
        im.color_depth, im.exr_codec = "32", "NONE"
        scn.render.filepath = caminho
        bpy.ops.render.render(write_still=True)
    finally:
        for x, k, v in g:
            try:
                setattr(x, k, v)
            except TypeError:
                pass
    return caminho


def ler_exr_camadas(caminho):
    """Le EXR sem compressao (uma parte no Blender 4, varias no 5).
    Devolve {'nome.da.camada.canal': matriz altura x largura, linha 0 em cima}."""
    with open(caminho, "rb") as arq:
        f = arq.read()
    if f[:4] != b"\x76\x2f\x31\x01":
        raise ValueError("nao e EXR")
    varias = bool(struct.unpack_from("<I", f, 4)[0] & 0x1000)

    def txt(i):
        e = f.index(b"\0", i)
        return f[i:e].decode(), e + 1

    i, cab = 8, []
    while True:
        A = {}
        while f[i] != 0:
            n, i = txt(i)
            _t, i = txt(i)
            z = struct.unpack_from("<i", f, i)[0]
            A[n] = f[i + 4:i + 4 + z]
            i += 4 + z
        i += 1
        cab.append(A)
        if not varias:
            break
        if f[i] == 0:
            i += 1
            break
    partes = []
    for A in cab:
        if A["compression"][0] != 0:
            raise ValueError("EXR comprimido: gravar com render_grupos()")
        x0, y0, x1, y1 = struct.unpack("<4i", A["dataWindow"])
        h = y1 - y0 + 1
        partes.append((A, x1 - x0 + 1, h, y0, np.frombuffer(f, "<u8", h, i)))
        i += 8 * h
    R = {}
    for A, w, h, y0, onde in partes:
        pre = A["name"].decode() + "." if varias and "name" in A else ""
        ch, c, j = [], A["channels"], 0
        while c[j] != 0:
            e = c.index(b"\0", j)
            ch.append((pre + c[j:e].decode(), {0: "<u4", 1: "<f2", 2: "<f4"}[struct.unpack_from("<i", c, e + 1)[0]]))
            j = e + 17
        for n, _t in ch:
            R[n] = np.empty((h, w), np.float32)
        for o in onde:
            q = int(o) + (4 if varias else 0)
            y = struct.unpack_from("<i", f, q)[0]
            q += 8
            for n, t in ch:
                R[n][y - y0] = np.frombuffer(f, t, w, q)
                q += w * np.dtype(t).itemsize
    return R


def grupos_do_exr(caminho):
    """{grupo: imagem linear altura x largura x 3}"""
    C = ler_exr_camadas(caminho)
    R = {}
    for n in C:
        m = re.match(r"(.*\.)?Combined_(.+)\.R$", n)
        if m:
            b = n[:-1]
            R[m[2]] = np.dstack([C[b + c] for c in "RGB"])
    if not R:
        raise ValueError("este EXR nao tem grupos de luz: rodar grupos_de_luz() antes")
    return R


def misturar(caminho_exr, ganhos, saida=None):
    """Soma os grupos com ganhos novos. ganho: numero, ou (r, g, b) linear para
    trocar tambem a cor. Grupo nao citado fica em 1. saida: .png (com o view
    transform da cena) ou .exr (linear). Devolve a imagem linear.
    Vale para intensidade e cor; mudar POSICAO de luz pede render novo."""
    G = grupos_do_exr(caminho_exr)
    falta = [g for g in ganhos if g not in G]
    if falta:
        raise ValueError(f"grupos que nao existem: {falta}. Ha: {sorted(G)}")
    S = sum(a * np.asarray(ganhos.get(g, 1.0), np.float32) for g, a in G.items())
    if saida:
        h, w = S.shape[:2]
        I = bpy.data.images.new("_mistura", w, h, float_buffer=True)
        I.pixels.foreach_set(np.dstack([S, np.ones((h, w), np.float32)])[::-1].astype(np.float32).ravel())
        scn = bpy.context.scene
        im = scn.render.image_settings
        g = [(im, k, getattr(im, k)) for k in ("media_type", "file_format", "color_mode", "color_depth") if hasattr(im, k)]
        try:
            if hasattr(im, "media_type"):
                im.media_type = "IMAGE"
            exr = saida.lower().endswith(".exr")
            im.file_format = "OPEN_EXR" if exr else "PNG"
            im.color_mode, im.color_depth = "RGB", "32" if exr else "16"
            os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
            I.save_render(saida, scene=scn)
        finally:
            for x, k, v in g:
                try:
                    setattr(x, k, v)
                except TypeError:
                    pass
            bpy.data.images.remove(I)
    return S
