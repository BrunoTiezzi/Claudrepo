# inti-blender / exportar_prompt.py
# Manifesto por shot: numeros de camera LIDOS da cena + legenda cor->asset.
# A traducao em linguagem fotografica de prompt e trabalho da tiezzi-sauce
# (ver references/linguagem_camera.md).
#
# Depende de: paleta.py (funcao legenda()) na mesma sessao.
#
# Os numeros saem da matriz da camera avaliada no frame (nao dos campos de
# location/rotation), entao valem tambem para camera com constraint, parent
# ou vinda de camera_de_ref. O move e lido comparando inicio e fim do range.

import bpy
import math

from mathutils import Vector


def _hero(cena_objs):
    """O principal e a PRIMEIRA cor da faixa verde (#00FF00), nao o primeiro
    nome em ordem alfabetica; sem hero, a primeira personagem."""
    for cat in ("hero", "personagem"):
        L = [o for o in cena_objs if o.get("categoria") == cat]
        if L:
            faixa = PALETA[cat]  # noqa: F821
            return min(L, key=lambda o: faixa.index(o["hex"]) if o["hex"] in faixa else 99)
    return None


def _estado(cam, frame):
    scn = bpy.context.scene
    scn.frame_set(int(frame), subframe=frame - int(frame))
    mw = cam.matrix_world.copy()
    frente = -(mw.to_3x3().col[2]).normalized()
    return {
        "pos": mw.translation.copy(),
        "frente": frente,
        "tilt": math.degrees(math.asin(max(-1.0, min(1.0, frente.z)))),
        "pan": math.degrees(math.atan2(frente.x, frente.y)),
        "lente": cam.data.lens,
    }


def _ritmo(cam, f0, f1):
    """Como a camera anda, lido da cena: velocidade no comeco e no fim contra
    a do meio. E isso que o modelo de video copia do CLAY."""
    def anda(p, q):
        a, b = (_estado(cam, f0 + (f1 - f0) * t) for t in (p, q))
        return ((b["pos"] - a["pos"]).length + a["frente"].angle(b["frente"], 0.0)
                + abs(b["lente"] / a["lente"] - 1.0))
    ini, meio, fim = anda(0, .1), anda(.45, .55), anda(.9, 1)
    if max(ini, meio, fim) < 1e-6:
        return "irregular"
    if max(ini, meio, fim) < 1.25 * min(ini, meio, fim):
        return "constante"
    if meio >= max(ini, fim) * .99:
        lento = [ini < .7 * meio, fim < .7 * meio]
        return {(True, True): "arranca e para suave", (True, False): "arranca suave",
                (False, True): "para suave"}.get(tuple(lento), "constante")
    return "irregular"


def dados_camera(shot, frame_ini=None, frame_fim=None):
    scn = bpy.context.scene
    cam = bpy.data.objects.get(f"CAM_S{shot:02d}")
    if cam is None:
        raise RuntimeError(f"CAM_S{shot:02d} nao existe.")
    tremor_txt = cam.get("tremor")
    # com tremor (camera_viva.py) o move descrito e o da camera limpa
    cam = bpy.data.objects.get(f"CAM_S{shot:02d}_LIMPA") or cam
    f0 = scn.frame_start if frame_ini is None else frame_ini
    f1 = scn.frame_end if frame_fim is None else frame_fim
    atual = scn.frame_current

    objs = [o for o in bpy.data.objects if "hex" in o.keys()]
    hero = _hero(objs)

    a = _estado(cam, f0)
    dados = {
        "lente_mm": round(a["lente"], 1),
        "sensor_mm": round(cam.data.sensor_width, 2),
        "altura_m": round(a["pos"].z, 2),
        "tilt_graus": round(a["tilt"], 1),
    }
    if tremor_txt:
        dados["tremor"] = tremor_txt
    if hero:
        # centro da caixa envolvente, nao a origem do objeto
        bb = [Vector(c) for c in hero.bound_box]
        centro = hero.matrix_world @ (sum(bb, Vector()) / 8.0)
        d = (a["pos"] - centro).length
        dados["hero"] = hero.name
        dados["distancia_hero_m"] = round(d, 2)

    if f1 > f0:
        b = _estado(cam, f1)
        delta = b["pos"] - a["pos"]
        # decomposto nos eixos da camera no inicio, projetados no chao
        fh = a["frente"].copy()
        fh.z = 0.0
        if fh.length < 1e-6:            # camera a pino: usa o 'cima' dela
            fh = cam.matrix_world.to_3x3().col[1].copy()
            fh.z = 0.0
        fh.normalize()
        lado = fh.cross((0.0, 0.0, 1.0))          # direita da camera
        dpan = (b["pan"] - a["pan"] + 180.0) % 360.0 - 180.0
        move = {
            "deslocamento_m": round(delta.length, 2),
            "frente_m": round(delta.dot(fh), 2),
            "lado_m": round(delta.dot(lado), 2),
            "vertical_m": round(delta.z, 2),
            "pan_graus": round(dpan, 1),
            "tilt_graus": round(b["tilt"] - a["tilt"], 1),
            "lente_fim_mm": round(b["lente"], 1),
            "frames": f1 - f0 + 1,              # duracao do clipe, nao os intervalos
            "fps": scn.render.fps,
        }
        parado = (move["deslocamento_m"] < 0.01 and abs(move["pan_graus"]) < 0.5
                  and abs(move["tilt_graus"]) < 0.5
                  and abs(b["lente"] - a["lente"]) < 0.5)
        if not parado:
            move["ritmo"] = _ritmo(cam, f0, f1)
            dados["move"] = move
    scn.frame_set(atual)
    return dados


def _texto_move(m, lente_ini):
    partes = []
    if m["deslocamento_m"] >= 0.01:
        comp = [f"{rot} {v:+.2f}" for rot, v in (("frente", m["frente_m"]),
                ("lado", m["lado_m"]), ("vertical", m["vertical_m"]))
                if abs(v) >= 0.01]
        partes.append(f'{m["deslocamento_m"]}m ({", ".join(comp)})')
    if abs(m["pan_graus"]) >= 0.5:
        partes.append(f'pan {m["pan_graus"]:+.1f}°')
    if abs(m["tilt_graus"]) >= 0.5:
        partes.append(f'tilt {m["tilt_graus"]:+.1f}°')
    if abs(m["lente_fim_mm"] - lente_ini) >= 0.5:
        partes.append(f'zoom {lente_ini}→{m["lente_fim_mm"]}mm')
    return (f'Move: {", ".join(partes)} em {m["frames"]} frames ({m["fps"]}fps), '
            f'ritmo {m["ritmo"]}')


def manifesto(shot, cena="", arquivos_video=True, visiveis=None,
              frame_ini=None, frame_fim=None):
    """Bloco de texto pronto para colar no prompt.

    visiveis: lista de HEX que aparecem neste shot — passar
    gate_shot(...)['visiveis']. A legenda lista so esses: cor que nao esta
    no PASS_ID nao entra no prompt. Sem ela, lista a cena inteira.
    Convencao do move: frente + = avanca (dolly-in); lado + = para a direita
    da camera; pan + = gira para a direita; tilt + = sobe.
    """
    d = dados_camera(shot, frame_ini, frame_fim)
    sensor = "Super 35" if abs(d["sensor_mm"] - 24.89) < 0.1 else f'{d["sensor_mm"]}mm'

    linhas = [f"BLOCKING — {cena.upper() or 'CENA'}, SHOT {shot}"]
    cam_txt = (f'Câmera: {d["lente_mm"]}mm {sensor}, '
               f'altura {d["altura_m"]}m')
    if "distancia_hero_m" in d:
        cam_txt += f', distância {d["distancia_hero_m"]}m ao hero ({d["hero"]})'
    cam_txt += f', tilt {d["tilt_graus"]:+.0f}°'
    linhas.append(cam_txt)

    if "move" in d:
        linhas.append(_texto_move(d["move"], d["lente_mm"]))
    if "tremor" in d:
        linhas.append(f'Câmera na mão: {d["tremor"]}')

    linhas.append("Legenda de cores (ver PASS_ID):")
    for hx, nome, cat, slot in legenda():  # noqa: F821
        if cat == "neutro":
            continue
        if visiveis is not None and hx not in visiveis:
            continue
        ref = f" (sheet {slot})" if slot else ""
        linhas.append(f"{hx} — {nome}{ref}")

    if arquivos_video:
        linhas.append(
            f"Anexos: @vid = SHOT_S{shot:02d}_CLAY.mp4 + SHOT_S{shot:02d}_ID.mp4"
        )
    return "\n".join(linhas)
