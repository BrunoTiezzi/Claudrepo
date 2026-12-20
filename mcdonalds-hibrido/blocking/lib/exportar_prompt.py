# inti-blocking / exportar_prompt.py
# Manifesto por shot: numeros de camera LIDOS da cena + legenda cor->asset.
# A traducao em linguagem fotografica de prompt e trabalho da tiezzi-sauce
# (ver references/linguagem_camera.md).
#
# Depende de: paleta.py (funcao legenda()) na mesma sessao.

import bpy
import math


def _hero(cena_objs):
    """Objeto hero = primeiro da faixa verde; fallback: primeiro personagem."""
    for cat in ("hero", "personagem"):
        for obj in cena_objs:
            if obj.get("categoria") == cat:
                return obj
    return None


def dados_camera(shot):
    cam = bpy.data.objects.get(f"CAM_S{shot:02d}")
    if cam is None:
        raise RuntimeError(f"CAM_S{shot:02d} nao existe.")

    objs = [o for o in bpy.data.objects if "hex" in o.keys()]
    hero = _hero(objs)

    dados = {
        "lente_mm": round(cam.data.lens, 1),
        "sensor_mm": round(cam.data.sensor_width, 2),
        "altura_m": round(cam.location.z, 2),
        "tilt_graus": round(math.degrees(cam.rotation_euler.x) - 90.0, 1),
    }
    if hero:
        d = (cam.location - hero.location).length
        dados["hero"] = hero.name
        dados["distancia_hero_m"] = round(d, 2)

    # Move: le keyframes de posicao, se existirem
    if cam.animation_data and cam.animation_data.action:
        fcs = [f for f in cam.animation_data.action.fcurves
               if f.data_path == "location"]
        if fcs:
            frames = sorted({int(k.co.x) for f in fcs for k in f.keyframe_points})
            scn = bpy.context.scene
            f0, f1 = frames[0], frames[-1]
            scn.frame_set(f0)
            p0 = cam.matrix_world.translation.copy()
            scn.frame_set(f1)
            p1 = cam.matrix_world.translation.copy()
            dados["move"] = {
                "deslocamento_m": round((p1 - p0).length, 2),
                "frames": f1 - f0,
                "fps": scn.render.fps,
            }
    return dados


def manifesto(shot, cena="", arquivos_video=True):
    """Bloco de texto pronto para colar no prompt."""
    d = dados_camera(shot)
    sensor = "Super 35" if abs(d["sensor_mm"] - 24.89) < 0.1 else f'{d["sensor_mm"]}mm'

    linhas = [f"BLOCKING — {cena.upper() or 'CENA'}, SHOT {shot}"]
    cam_txt = (f'Câmera: {d["lente_mm"]}mm {sensor}, '
               f'altura {d["altura_m"]}m')
    if "distancia_hero_m" in d:
        cam_txt += f', distância {d["distancia_hero_m"]}m ao hero ({d["hero"]})'
    cam_txt += f', tilt {d["tilt_graus"]:+.0f}°'
    linhas.append(cam_txt)

    if "move" in d:
        m = d["move"]
        linhas.append(
            f'Move: {m["deslocamento_m"]}m em {m["frames"]} frames '
            f'({m["fps"]}fps)'
        )

    linhas.append("Legenda de cores (ver PASS_ID):")
    for hx, nome, cat, slot in legenda():  # noqa: F821
        if cat == "neutro":
            continue
        ref = f" (sheet {slot})" if slot else ""
        linhas.append(f"{hx} — {nome}{ref}")

    if arquivos_video:
        linhas.append(
            f"Anexos: @vid = SHOT_S{shot:02d}_CLAY.mp4 + SHOT_S{shot:02d}_ID.mp4"
        )
    return "\n".join(linhas)
