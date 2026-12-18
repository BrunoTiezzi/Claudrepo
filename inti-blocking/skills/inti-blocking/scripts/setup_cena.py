# inti-blocking / setup_cena.py
# Rodar UMA vez por cena, antes de qualquer blocking.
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


def setup_cena(fps=FPS_PADRAO, resolucao=RES_PADRAO):
    scn = bpy.context.scene

    # Metrico. Sem isso, nada abaixo vale.
    scn.unit_settings.system = "METRIC"
    scn.unit_settings.scale_length = 1.0

    scn.render.fps = fps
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


def add_camera_shot(shot, lente_mm=35.0, local=(0, -3.0, 1.5),
                    rot_graus=(90, 0, 0), sensor=SENSOR_SUPER35):
    """CAM_S01, CAM_S02... — sensor Super 35 por padrao, fit horizontal.
    rot_graus em (X, Y, Z): X=90 olha na horizontal; tilt = X-90
    (86 = tilt -4 graus, apontando levemente para baixo)."""
    nome = f"CAM_S{shot:02d}"
    cam_data = bpy.data.cameras.new(nome)
    cam_data.lens = lente_mm
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = sensor
    cam = bpy.data.objects.new(nome, cam_data)
    cam.location = local
    cam.rotation_euler = tuple(math.radians(a) for a in rot_graus)
    _colecao("CAMS").objects.link(cam)
    return cam


def ativar_camera(cam):
    bpy.context.scene.camera = cam
    return cam.name
