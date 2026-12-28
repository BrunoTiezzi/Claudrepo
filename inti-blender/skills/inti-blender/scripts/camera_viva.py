# inti-blender / camera_viva.py
# Camera na mao com tremor gravado de verdade, enquadramento calculado e folha
# de vistas. Depende de tremor_dados.py (so para tremor()).
#
#   tremor(1, 'andando')             # CAM_S01 passa a tremer
#   tremor(1, 'andando', forca=.5)   # refaz do zero, nao soma
#   tirar_tremor(1)                  # volta exatamente ao que era
#   enquadrar(cam, [obj], direcao=(1, -1, .5), margem=.08)
#   folha_vistas([obj], '/caminho/folha.png')

import base64
import math
import zlib

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector


def _curva_tremor(tipo):
    if tipo not in TREMOR_DADOS:  # noqa: F821  (tremor_dados.py)
        raise ValueError(f"tremor '{tipo}' nao existe. Ha: {', '.join(TREMOR_DADOS)}")  # noqa: F821
    _nome, n, esc, txt = TREMOR_DADOS[tipo]  # noqa: F821
    d = np.frombuffer(zlib.decompress(base64.b64decode(txt)), "<i2").reshape(6, n).T
    return np.cumsum(d.astype(np.int64), axis=0) * esc


def tremor(shot, tipo="mao_parada", forca=1.0, forca_pos=1.0, inicio=0.0,
           compensar_lente=False, frame_ini=None, frame_fim=None):
    """Poe tremor real na CAM_S{shot}, assado quadro a quadro (vai para FBX,
    USD e Unreal). A camera original fica guardada como CAM_S{shot}_LIMPA:
    editar o move NELA e chamar de novo.

    forca: 1 = como foi gravado. forca_pos: so o deslocamento (0 = so giro).
    inicio: segundos dentro da gravacao, para dois shots nao tremerem igual.
    compensar_lente: divide o giro por (lente/35). Sem isso uma tele treme
    muito mais em pixels, como numa camera real sem estabilizador.
    """
    scn = bpy.context.scene
    nome = f"CAM_S{shot:02d}"
    cam = bpy.data.objects.get(nome)
    if cam is None:
        raise RuntimeError(f"{nome} nao existe.")
    A = _curva_tremor(tipo)
    limpa = bpy.data.objects.get(nome + "_LIMPA")
    if limpa is None:
        limpa = cam.copy()                       # mesma lente, foco e animacao
        limpa.name = nome + "_LIMPA"
        limpa.empty_display_size = .2
        for col in cam.users_collection:
            col.objects.link(limpa)
        bpy.context.view_layer.update()
    f0 = scn.frame_start if frame_ini is None else frame_ini
    f1 = scn.frame_end if frame_fim is None else frame_fim
    fps = scn.render.fps / scn.render.fps_base
    atual = scn.frame_current
    bases = []
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        bases.append((limpa.matrix_world.copy(), limpa.data.lens))

    cam.animation_data_clear()
    cam.constraints.clear()
    cam.parent = None
    cam.delta_location = (0, 0, 0)
    cam.delta_rotation_euler = (0, 0, 0)
    cam.rotation_mode = "QUATERNION"
    n = len(A)
    ant = None
    for k, (M, lente) in enumerate(bases):
        t = (k / fps + inicio) * 24.0
        i = int(math.floor(t))
        c = A[i % n] * (1 - (t - i)) + A[(i + 1) % n] * (t - i)
        giro = forca * (35.0 / lente if compensar_lente else 1.0)
        L = Matrix.Translation(Vector(c[:3]) * forca * forca_pos) @ Euler([float(x) * giro for x in c[3:]]).to_matrix().to_4x4()
        loc, q, _s = (M @ L).decompose()
        if ant is not None and q.dot(ant) < 0:
            q.negate()
        ant = q.copy()
        cam.location, cam.rotation_quaternion = loc, q
        cam.keyframe_insert("location", frame=f0 + k)
        cam.keyframe_insert("rotation_quaternion", frame=f0 + k)
    cam["tremor"] = f"{tipo}, forca {forca:g}"
    scn.frame_set(atual)
    return cam["tremor"]


def tirar_tremor(shot):
    """Devolve a camera original (keys, constraints e pai intactos)."""
    nome = f"CAM_S{shot:02d}"
    cam, limpa = bpy.data.objects.get(nome), bpy.data.objects.get(nome + "_LIMPA")
    if limpa is None:
        return f"{nome} nao tem tremor"
    if cam:
        cam.user_remap(limpa)                    # cena, marcadores, constraints
        bpy.data.objects.remove(cam, do_unlink=True)
    limpa.name = nome
    bpy.context.view_layer.update()
    return f"{nome} voltou ao original"


def _pontos_mundo(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    P = []
    for o in objs:
        if o.type not in {"MESH", "CURVE", "SURFACE", "META", "FONT"}:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        if me and len(me.vertices):
            a = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", a)
            M = np.array(o.matrix_world)
            P.append(a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        ev.to_mesh_clear()
    if not P:
        raise ValueError("nada com geometria para enquadrar")
    return np.concatenate(P)


def enquadrar(cam, objs, direcao=None, margem=.08):
    """Poe a camera no ponto MAIS PERTO em que tudo cabe com a margem pedida.
    Conta exata, sem tentativa. Mantem lente e shift; mantem o angulo, ou usa
    `direcao` (do alvo para a camera). Devolve a posicao."""
    scn = bpy.context.scene
    bpy.context.view_layer.update()
    R3 = (-Vector(direcao)).to_track_quat("-Z", "Y").to_matrix() if direcao is not None else cam.matrix_world.to_quaternion().to_matrix()
    R = np.array(R3)
    Q = _pontos_mundo(objs) @ R
    f = cam.data.view_frame(scene=scn)
    if cam.data.type != "PERSP":
        raise ValueError("enquadrar e para camera em perspectiva")
    z = -f[0].z

    def eixo(i):
        a, b = min(v[i] for v in f) / z, max(v[i] for v in f) / z
        m, h = (a + b) / 2, (b - a) / 2 * (1 - 2 * margem)
        a, b = m - h, m + h
        A, B = (Q[:, i] + b * Q[:, 2]).max(), (Q[:, i] + a * Q[:, 2]).min()
        return a, b, A, B, (A - B) / (b - a)

    ex, ey = eixo(0), eixo(1)
    cz = max(ex[4], ey[4])
    c = [((e[2] - e[1] * cz) + (e[3] - e[0] * cz)) / 2 for e in (ex, ey)] + [cz]
    cam.matrix_world = Matrix.Translation(Vector(R @ np.array(c))) @ R3.to_4x4()
    bpy.context.view_layer.update()
    return tuple(round(v, 3) for v in cam.matrix_world.translation)


VISTAS = (("frente", (0, -1, .15)), ("lado", (1, 0, .15)), ("topo", (0, -.001, 1)), ("tres quartos", (1, -1, .6)))


def folha_vistas(objs, caminho, vistas=VISTAS, largura=480, altura=270):
    """Uma imagem so com os objetos vistos de varios lados (2 colunas, na ordem
    de `vistas`, da esquerda para a direita e de cima para baixo). E o jeito
    barato de ver objeto flutuando, torto ou atravessando outro. Esconde o
    resto durante a foto e devolve a cena como estava."""
    scn = bpy.context.scene
    r, d, im = scn.render, scn.display, scn.render.image_settings
    alvo = {o.name for o in objs}
    guarda = [(r, k, getattr(r, k)) for k in ("engine", "resolution_x", "resolution_y", "resolution_percentage", "filepath", "use_compositing", "use_sequencer")]
    guarda += [(d.shading, k, getattr(d.shading, k)) for k in ("light", "color_type", "show_cavity")]
    guarda += [(im, k, getattr(im, k)) for k in ("media_type", "file_format", "color_mode") if hasattr(im, k)]
    guarda += [(scn, "camera", scn.camera)] + [(o, "hide_render", o.hide_render) for o in scn.objects if o.type not in {"CAMERA", "LIGHT"} and o.name not in alvo]
    cd = bpy.data.cameras.new("_vista")
    co = bpy.data.objects.new("_vista", cd)
    scn.collection.objects.link(co)
    tmp = bpy.path.abspath(caminho) + "._v.png"
    T = []
    try:
        for x, k, _v in guarda:
            if k == "hide_render":
                x.hide_render = True
        scn.camera = co
        r.engine = "BLENDER_WORKBENCH"
        r.resolution_x, r.resolution_y, r.resolution_percentage = largura, altura, 100
        r.use_compositing = r.use_sequencer = False
        d.shading.light, d.shading.color_type, d.shading.show_cavity = "STUDIO", "MATERIAL", True
        if hasattr(im, "media_type"):
            im.media_type = "IMAGE"
        im.file_format, im.color_mode, r.filepath = "PNG", "RGB", tmp
        cd.sensor_width, cd.lens = 24.89, 35
        for _n, dir_ in vistas:
            enquadrar(co, objs, dir_)
            cd.clip_end = max(100.0, co.matrix_world.translation.length * 4)
            bpy.ops.render.render(write_still=True)
            i = bpy.data.images.load(tmp, check_existing=False)
            a = np.empty(len(i.pixels), np.float32)
            i.pixels.foreach_get(a)
            T.append(a.reshape(altura, largura, -1)[..., :3])
            bpy.data.images.remove(i)
    finally:
        for x, k, v in guarda:
            setattr(x, k, v)
        bpy.data.objects.remove(co)
        bpy.data.cameras.remove(cd)
        import os
        if os.path.exists(tmp):
            os.remove(tmp)
    if len(T) % 2:
        T.append(np.zeros_like(T[0]))
    F = np.concatenate([np.concatenate(T[i:i + 2], 1) for i in range(0, len(T), 2)][::-1], 0)
    I = bpy.data.images.new("_folha", F.shape[1], F.shape[0])
    I.pixels.foreach_set(np.dstack([F, np.ones(F.shape[:2], np.float32)]).ravel())
    I.filepath_raw, I.file_format = bpy.path.abspath(caminho), "PNG"
    I.save()
    bpy.data.images.remove(I)
    return caminho
