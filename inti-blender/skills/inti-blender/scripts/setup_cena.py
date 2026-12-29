# inti-blender / setup_cena.py
# Rodar UMA vez por cena, antes de qualquer blocking. So para blocking: a
# imagem final depois dele pede preparar_final() (antes_do_render.py).
# Trava: metrico 1u=1m, fps, Color Management Standard, colecoes, chao,
# proxy humano de referencia.

import bpy
import math

SENSOR_SUPER35 = 24.89   # mm, horizontal — a lente vira a lente que o DP conhece
SENSOR_FULLFRAME = 36.0

FPS_PADRAO = 24
RES_PADRAO = (1920, 1080)


def _colecao(nome):
    if nome not in bpy.data.collections:
        col = bpy.data.collections.new(nome)
        bpy.context.scene.collection.children.link(col)
    return bpy.data.collections[nome]


def setup_cena(fps=FPS_PADRAO, resolucao=RES_PADRAO, segundos=None):
    """segundos: duracao do shot. Sem ela a cena fica com o fim que tinha, e o
    padrao do Blender e 250 quadros."""
    scn = bpy.context.scene

    # Metrico. Sem isso, nada abaixo vale.
    scn.unit_settings.system = "METRIC"
    scn.unit_settings.scale_length = 1.0

    scn.render.fps = fps
    scn.render.fps_base = 1.0
    if segundos:
        scn.frame_start = 1
        scn.frame_end = max(1, round(segundos * fps))
    scn.render.resolution_x, scn.render.resolution_y = resolucao
    scn.render.resolution_percentage = 100

    # Color Management: Standard, sempre. Filmic/AgX remapeia os valores e o
    # HEX do ID pass sai corrompido. O look cinematografico e trabalho da IA
    # e do grade — o blocking entrega dado, nao look.
    scn.view_settings.view_transform = "Standard"
    scn.view_settings.look = "None"
    scn.view_settings.exposure = 0.0
    scn.view_settings.gamma = 1.0
    # Dither soma ruido de +-1 nivel na conversao para 8 bits: o PASS_ID sai
    # com dezenas de cores no lugar de uma por objeto. Desligado, sempre.
    scn.render.dither_intensity = 0.0

    for nome in ("BLOCKING", "CAMS", "PROXIES"):
        _colecao(nome)

    return scn


def add_camera_shot(shot, lente_mm=None, local=None, rot_graus=None, sensor=None):
    """CAM_S01, CAM_S02... Cria (35 mm, Super 35, fit horizontal, em (0, -3,
    1.5) olhando para +Y), ou atualiza a que ja existe: so muda o que for
    passado. rot_graus em (X, Y, Z): X=90 olha na horizontal; tilt = X-90
    (86 = tilt -4 graus, apontando levemente para baixo).
    Camera animada nao muda de lugar por aqui: a animacao venceria."""
    nome = f"CAM_S{shot:02d}"
    cam = bpy.data.objects.get(nome)
    if cam is None:
        lente_mm, local = lente_mm or 35.0, local or (0, -3.0, 1.5)
        rot_graus, sensor = rot_graus or (90, 0, 0), sensor or SENSOR_SUPER35
        cam = bpy.data.objects.new(nome, bpy.data.cameras.new(nome))
        _colecao("CAMS").objects.link(cam)
    elif (local or rot_graus) and (cam.animation_data and cam.animation_data.action
                                   or nome + "_LIMPA" in bpy.data.objects):
        raise RuntimeError(f"{nome} ja existe e esta animada: editar os keyframes "
                           "no lugar (com tremor, na _LIMPA), nao recriar.")
    cam.data.sensor_fit = "HORIZONTAL"
    if lente_mm:
        cam.data.lens = lente_mm
    if sensor:
        cam.data.sensor_width = sensor
    if local:
        cam.location = local
    if rot_graus:
        cam.rotation_mode = "XYZ"
        cam.rotation_euler = tuple(math.radians(a) for a in rot_graus)
    bpy.context.view_layer.update()
    return cam


def _curvas_da_camera(o):
    """F-curves em qualquer Blender (o 5 tirou action.fcurves)."""
    ad = o.animation_data
    if not ad or not ad.action:
        return []
    if hasattr(ad, "action_slot"):
        from bpy_extras import anim_utils
        f = getattr(anim_utils, "action_get_channelbag_for_slot", None)
        if f:
            cb = f(ad.action, ad.action_slot)
            return list(cb.fcurves) if cb else []
    return list(ad.action.fcurves)


def ritmo_camera(shot, tipo="suave"):
    """'suave' (arranca e para devagar, padrao do Blender) ou 'constante'.
    O modelo de video copia ESTA curva, mesmo que o prompt peca outra. Numa
    camera com tremor, chamar antes do tremor()."""
    if tipo not in ("suave", "constante"):
        raise ValueError("tipo deve ser 'suave' ou 'constante'")
    cam = bpy.data.objects.get(f"CAM_S{shot:02d}_LIMPA") or bpy.data.objects.get(f"CAM_S{shot:02d}")
    if cam is None:
        raise RuntimeError(f"CAM_S{shot:02d} nao existe.")
    n = 0
    for alvo in (cam, cam.data):
        for fc in _curvas_da_camera(alvo):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR" if tipo == "constante" else "BEZIER"
                k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
                n += 1
            fc.update()
    if not n:
        raise RuntimeError("a camera nao tem keyframes: criar o move antes do ritmo")
    return n
