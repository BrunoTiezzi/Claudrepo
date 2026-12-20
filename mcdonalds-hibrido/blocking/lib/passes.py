# inti-blocking / passes.py
# Dois passes por camera, AMBOS animados: CLAY (leitura de volume/composicao)
# e ID (correspondencia cor->asset ao longo do move inteiro).
#
# As quatro travas do ID pass — nao configurar na mao:
#   1. Workbench, lighting FLAT
#   2. color_type OBJECT (le object.color, sem material)
#   3. view_transform Standard (setup_cena.py ja trava)
#   4. anti-aliasing do render OFF (AA mistura cores nas bordas e corrompe o HEX)

import bpy
import os


def _config_saida_video(scn, caminho_mp4, frame_ini, frame_fim):
    scn.frame_start = frame_ini
    scn.frame_end = frame_fim
    scn.render.image_settings.file_format = "FFMPEG"
    scn.render.ffmpeg.format = "MPEG4"
    scn.render.ffmpeg.codec = "H264"
    scn.render.ffmpeg.constant_rate_factor = "HIGH"
    scn.render.ffmpeg.gop_size = scn.render.fps
    scn.render.filepath = caminho_mp4


def config_pass_clay():
    """Matcap cinza com sombreamento e leve cavity: volume e profundidade
    legiveis. AA ligado — aqui a suavidade ajuda a leitura."""
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_WORKBENCH"
    sh = scn.display.shading
    # STUDIO em vez de MATCAP: o matcap deixa teto e faces viradas para baixo
    # pretos, e o teto precisa ler como superficie no conditioning.
    sh.light = "STUDIO"
    sh.studio_light = "Default"
    sh.color_type = "SINGLE"
    sh.single_color = (0.62, 0.62, 0.62)
    sh.show_cavity = True
    sh.show_shadows = False
    sh.show_object_outline = False
    scn.display.render_aa = "8"


def config_pass_id():
    """Flat + cor por objeto + AA off. Fundo preto (0,0,0) — fora de todas
    as faixas da paleta."""
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_WORKBENCH"
    sh = scn.display.shading
    sh.light = "FLAT"
    sh.color_type = "OBJECT"
    sh.show_cavity = False
    sh.show_shadows = False
    sh.show_object_outline = False
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.0, 0.0, 0.0)
    scn.display.render_aa = "OFF"
    scn.render.dither_intensity = 0.0   # dither soma ruido de +-1 no byte


def render_shot(shot, dir_saida, frame_ini=1, frame_fim=None):
    """Renderiza os DOIS passes animados da CAM_S{shot}. Um render por vez,
    em chamadas MCP separadas se a duracao for longa (timeout do socket):
    neste caso chamar render_shot_pass() por pass."""
    resultados = []
    for passe in ("CLAY", "ID"):
        resultados.append(
            render_shot_pass(shot, passe, dir_saida, frame_ini, frame_fim)
        )
    return resultados


def render_shot_pass(shot, passe, dir_saida, frame_ini=1, frame_fim=None):
    scn = bpy.context.scene
    nome_cam = f"CAM_S{shot:02d}"
    cam = bpy.data.objects.get(nome_cam)
    if cam is None:
        raise RuntimeError(f"{nome_cam} nao existe.")
    scn.camera = cam

    if frame_fim is None:
        frame_fim = scn.frame_end

    if passe == "CLAY":
        config_pass_clay()
    elif passe == "ID":
        config_pass_id()
    else:
        raise ValueError("passe deve ser 'CLAY' ou 'ID'")

    os.makedirs(dir_saida, exist_ok=True)
    caminho = os.path.join(dir_saida, f"SHOT_S{shot:02d}_{passe}.mp4")
    _config_saida_video(scn, caminho, frame_ini, frame_fim)
    bpy.ops.render.render(animation=True)
    return caminho


def render_still(shot, dir_saida, frame=None):
    """Frame unico nos dois passes (PNG) — para frame inicial de imagem."""
    scn = bpy.context.scene
    cam = bpy.data.objects.get(f"CAM_S{shot:02d}")
    if cam is None:
        raise RuntimeError(f"CAM_S{shot:02d} nao existe.")
    scn.camera = cam
    if frame is not None:
        scn.frame_set(frame)

    os.makedirs(dir_saida, exist_ok=True)
    saidas = []
    for passe, cfg in (("CLAY", config_pass_clay), ("ID", config_pass_id)):
        cfg()
        scn.render.image_settings.file_format = "PNG"
        caminho = os.path.join(
            dir_saida, f"SHOT_S{shot:02d}_{passe}_f{scn.frame_current:04d}.png"
        )
        scn.render.filepath = caminho
        bpy.ops.render.render(write_still=True)
        saidas.append(caminho)
    return saidas
