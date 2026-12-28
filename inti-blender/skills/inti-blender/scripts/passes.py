# inti-blender / passes.py
# Dois passes por camera, AMBOS animados: CLAY (leitura de volume/composicao)
# e ID (correspondencia cor->asset ao longo do move inteiro).
#
# As cinco travas do ID pass — nao configurar na mao:
#   1. Workbench, lighting FLAT
#   2. color_type OBJECT (le object.color, sem material)
#   3. view_transform Standard, look None, exposure 0, gamma 1
#   4. anti-aliasing do render OFF (AA mistura cores nas bordas)
#   5. dither 0 (dither soma ruido de +-1 nivel em cada pixel)
#
# O que cada arquivo garante:
#   PNG do PASS_ID  -> HEX exato, byte a byte. E a prova do contrato;
#                      verificar.py confere e reprova se houver 1 pixel fora.
#   MP4 do PASS_ID  -> H.264 4:2:0 e compressao com perda: o miolo de cada
#                      volume fica a poucos niveis do HEX e as bordas
#                      misturam. Serve de conditioning; nao e prova.
#
# Testado no Blender 4.4 e 5.3 (os nomes de API de saida mudam entre eles;
# este arquivo trata os dois).

import bpy
import os
from contextlib import contextmanager

# Qualidade do H.264. O ID usa a mais alta que ainda toca em qualquer player
# (LOSSLESS trocaria o perfil para 4:4:4, que plataforma de video recusa).
CRF_CLAY = "HIGH"
CRF_ID = "PERC_LOSSLESS"


def _midia(scn, tipo):
    """Blender 5 separa imagem e video em media_type; o 4 nao tem o campo."""
    ims = scn.render.image_settings
    if hasattr(ims, "media_type"):
        ims.media_type = tipo
    return ims


def _config_saida_video(scn, caminho_mp4, frame_ini, frame_fim, crf):
    scn.frame_start = frame_ini
    scn.frame_end = frame_fim
    _midia(scn, "VIDEO").file_format = "FFMPEG"
    ff = scn.render.ffmpeg
    ff.format = "MPEG4"
    ff.codec = "H264"
    ff.constant_rate_factor = crf
    ff.gopsize = scn.render.fps
    ff.audio_codec = "NONE"
    scn.render.filepath = caminho_mp4


def _config_saida_png(scn, caminho_png):
    ims = _midia(scn, "IMAGE")
    ims.file_format = "PNG"
    ims.color_mode = "RGB"
    ims.color_depth = "8"
    ims.compression = 15
    scn.render.filepath = caminho_png


def _matcap(sh):
    """O matcap cinza basico mudou de nome entre versoes."""
    for nome in ("basic_1.exr", "basic_grey.exr", "clay_studio.exr"):
        try:
            sh.studio_light = nome
            return nome
        except TypeError:
            continue
    return sh.studio_light


def config_pass_clay():
    """Matcap cinza com sombreamento, leve cavity e contorno fino. AA ligado
    — aqui a suavidade ajuda a leitura. O contorno do Workbench e fraco; quem
    separa o hero da mesa e o cinza de _cinzas_do_clay(), usado no render."""
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_WORKBENCH"
    sh = scn.display.shading
    sh.light = "MATCAP"
    _matcap(sh)
    sh.color_type = "SINGLE"
    sh.single_color = (0.62, 0.62, 0.62)
    sh.show_cavity = True
    sh.show_shadows = False
    sh.show_object_outline = True
    sh.object_outline_color = (0.0, 0.0, 0.0)
    sh.background_type = "THEME"
    scn.display.render_aa = "8"


CINZA_CLAY = {"hero": .9, "personagem": .9}       # linear; o resto fica em .5


@contextmanager
def _cinzas_do_clay():
    """So durante o render do CLAY: hero e personagem num cinza mais claro.
    Objeto cinza visto de cima some contra mesa cinza (visto num shot real). A
    cor do contrato volta identica no fim, mesmo se o render falhar."""
    scn = bpy.context.scene
    antes = [(o, tuple(o.color)) for o in scn.objects]
    try:
        for o, _c in antes:
            v = CINZA_CLAY.get(o.get("categoria"), .5)
            o.color = (v, v, v, 1.0)
        scn.display.shading.color_type = "OBJECT"
        yield
    finally:
        for o, c in antes:
            o.color = c
        scn.display.shading.color_type = "SINGLE"


def config_pass_id():
    """Flat + cor por objeto + AA off + dither 0 + Standard. Fundo preto
    (0,0,0) — fora de todas as faixas da paleta."""
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_WORKBENCH"
    sh = scn.display.shading
    sh.light = "FLAT"
    sh.color_type = "OBJECT"
    sh.show_cavity = False
    sh.show_shadows = False
    sh.show_object_outline = False
    sh.show_xray = False
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.0, 0.0, 0.0)
    scn.display.render_aa = "OFF"
    scn.render.dither_intensity = 0.0
    scn.render.film_transparent = False
    vs = scn.view_settings
    vs.view_transform = "Standard"
    vs.look = "None"
    vs.exposure = 0.0
    vs.gamma = 1.0


def _camera(shot):
    nome_cam = f"CAM_S{shot:02d}"
    cam = bpy.data.objects.get(nome_cam)
    if cam is None:
        raise RuntimeError(f"{nome_cam} nao existe.")
    bpy.context.scene.camera = cam
    return cam


def frames_chave(frame_ini=None, frame_fim=None):
    """Inicio, meio e fim do move. Um screenshot so nao pega o erro que
    aparece no fim de um dolly."""
    scn = bpy.context.scene
    ini = scn.frame_start if frame_ini is None else frame_ini
    fim = scn.frame_end if frame_fim is None else frame_fim
    return sorted({ini, (ini + fim) // 2, fim})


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
    _camera(shot)

    if frame_fim is None:
        frame_fim = scn.frame_end

    if passe == "CLAY":
        config_pass_clay()
        crf = CRF_CLAY
    elif passe == "ID":
        config_pass_id()
        crf = CRF_ID
    else:
        raise ValueError("passe deve ser 'CLAY' ou 'ID'")

    os.makedirs(dir_saida, exist_ok=True)
    caminho = os.path.join(dir_saida, f"SHOT_S{shot:02d}_{passe}.mp4")
    _config_saida_video(scn, caminho, frame_ini, frame_fim, crf)
    if passe == "CLAY":
        with _cinzas_do_clay():
            bpy.ops.render.render(animation=True)
    else:
        bpy.ops.render.render(animation=True)
    if not os.path.exists(caminho):
        raise RuntimeError(f"O render terminou mas {caminho} nao existe.")
    return caminho


def render_still(shot, dir_saida, frame=None):
    """Frame unico nos dois passes (PNG) — para frame inicial de imagem.
    Devolve [caminho_clay, caminho_id]."""
    scn = bpy.context.scene
    _camera(shot)
    if frame is not None:
        scn.frame_set(frame)

    os.makedirs(dir_saida, exist_ok=True)
    saidas = []
    for passe, cfg in (("CLAY", config_pass_clay), ("ID", config_pass_id)):
        cfg()
        caminho = os.path.join(
            dir_saida, f"SHOT_S{shot:02d}_{passe}_f{scn.frame_current:04d}.png"
        )
        _config_saida_png(scn, caminho)
        if passe == "CLAY":
            with _cinzas_do_clay():
                bpy.ops.render.render(write_still=True)
        else:
            bpy.ops.render.render(write_still=True)
        saidas.append(caminho)
    return saidas


def render_checagem(shot, dir_saida, frame_ini=None, frame_fim=None):
    """PNG dos dois passes em inicio, meio e fim do move. E o material do
    gate (verificar.gate_shot): olhar os tres CLAY e conferir os tres ID.
    Devolve {frame: {'CLAY': caminho, 'ID': caminho}}."""
    scn = bpy.context.scene
    atual = scn.frame_current
    saida = {}
    for f in frames_chave(frame_ini, frame_fim):
        clay, idp = render_still(shot, dir_saida, f)
        saida[f] = {"CLAY": clay, "ID": idp}
    scn.frame_set(atual)
    return saida
