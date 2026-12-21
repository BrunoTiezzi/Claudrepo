# inti-blocking / snapshot.py
# As edicoes de quem e dono da cena vem primeiro. Entre uma sessao e outra a
# pessoa mexe no Blender: sobe a camera, empurra um bloco, troca a lente.
# Rodar os scripts de novo por cima apaga isso sem aviso.
#
#   tirar_snapshot("blocking da cena 04")  -> ao TERMINAR um bloco de trabalho
#   comparar_snapshot()                    -> ao ENTRAR numa cena que ja existe
#   restaurar(snap, ["CAM_S01"])           -> devolver posicao/rotacao/lente
#   salvar_com_copia()                     -> salvar sem perder o arquivo antigo
#
# O snapshot mora DENTRO do .blend (texto INTI_SNAPSHOT): viaja com o arquivo
# e nao depende de o agente e o Blender enxergarem o mesmo disco. So le a
# cena; nao muda nada alem desse texto.
#
# Ideia do snapshot.py do projeto blender-anything (MIT), reescrita para o
# contrato desta skill.

import bpy
import datetime
import hashlib
import json
import os
import shutil

import numpy as np
from mathutils import Euler

SNAP_TEXTO = "INTI_SNAPSHOT"
_CONTRATO_CHAVES = ("hex", "categoria", "ref_slot", "evidencia", "fonte", "tol_m")


def _lista(v, n=4):
    return [round(float(x), n) for x in v]


def _animado(o):
    for dono in (o, getattr(o, "data", None)):
        ad = getattr(dono, "animation_data", None)
        if ad is not None and ad.action is not None:
            return True
    return False


def _amostra_anim(o, frames):
    scn = bpy.context.scene
    out = []
    for f in frames:
        scn.frame_set(f)
        mw = o.matrix_world
        d = {"frame": f, "pos": _lista(mw.translation), "rot": _lista(mw.to_euler())}
        if o.type == "CAMERA":
            d["lente"] = round(o.data.lens, 3)
        out.append(d)
    return out


def _estado_objeto(o):
    d = {
        "tipo": o.type,
        "loc": _lista(o.location),
        "rot": _lista(o.rotation_euler),
        "escala": _lista(o.scale),
        "dim": _lista(o.dimensions, 3),
        "pai": o.parent.name if o.parent else "",
        "colecoes": sorted(c.name for c in o.users_collection),
        "oculto_render": bool(o.hide_render),
        "contrato": {k: o[k] for k in _CONTRATO_CHAVES if k in o.keys()},
    }
    if o.type == "CAMERA":
        c = o.data
        d["camera"] = {"lente": round(c.lens, 3), "sensor": round(c.sensor_width, 3),
                       "fit": c.sensor_fit, "shift": _lista((c.shift_x, c.shift_y))}
    if o.type == "MESH":
        co = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", co)
        d["malha"] = [len(o.data.vertices),
                      hashlib.md5(np.round(co, 4).tobytes()).hexdigest()[:10]]
    return d


def _estado_cena():
    scn = bpy.context.scene
    atual = scn.frame_current
    frames = sorted({scn.frame_start, (scn.frame_start + scn.frame_end) // 2, scn.frame_end})
    # Objeto animado muda de lugar com o frame: ler tudo no primeiro frame do
    # range, depois amostrar a animacao, e so entao devolver o frame atual.
    scn.frame_set(scn.frame_start)
    objetos = {o.name: _estado_objeto(o) for o in scn.objects}
    for o in scn.objects:
        if _animado(o):
            objetos[o.name]["anim"] = _amostra_anim(o, frames)
    scn.frame_set(atual)
    return {
        "cena": {
            "fps": scn.render.fps,
            "resolucao": [scn.render.resolution_x, scn.render.resolution_y],
            "frames": [scn.frame_start, scn.frame_end],
            "view_transform": scn.view_settings.view_transform,
            "dither": round(scn.render.dither_intensity, 3),
            "camera_ativa": scn.camera.name if scn.camera else "",
        },
        "objetos": objetos,
    }


def tirar_snapshot(nota="", caminho=None):
    """Grava o estado da cena. Chamar ao terminar um bloco de trabalho — o que
    mudar depois disso foi a pessoa que mudou. `caminho` grava tambem um JSON
    em disco (opcional)."""
    snap = _estado_cena()
    snap["quando"] = datetime.datetime.now().isoformat(timespec="seconds")
    snap["arquivo"] = bpy.data.filepath
    snap["nota"] = nota
    texto = bpy.data.texts.get(SNAP_TEXTO) or bpy.data.texts.new(SNAP_TEXTO)
    texto.clear()
    texto.write(json.dumps(snap, ensure_ascii=False, indent=1))
    if caminho:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False, indent=1)
    return snap


def ler_snapshot(caminho=None):
    """O ultimo snapshot (do .blend, ou de um JSON). None se nao houver."""
    if caminho:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    texto = bpy.data.texts.get(SNAP_TEXTO)
    if texto is None or not texto.as_string().strip():
        return None
    return json.loads(texto.as_string())


def _dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def _graus(a, b):
    q = Euler(a).to_quaternion().rotation_difference(Euler(b).to_quaternion())
    return abs(q.angle) * 57.29578


def _diff_objeto(nome, a, b):
    """Lista de frases com o que mudou em um objeto."""
    out = []
    d = _dist(a["loc"], b["loc"])
    if d > 0.001:
        out.append(f"movido {d:.3f} m ({a['loc']} -> {b['loc']})")
    g = _graus(a["rot"], b["rot"])
    if g > 0.05:
        out.append(f"girado {g:.1f} graus")
    if _dist(a["escala"], b["escala"]) > 1e-4:
        out.append(f"escala {a['escala']} -> {b['escala']}")
    if _dist(a["dim"], b["dim"]) > 0.001:
        out.append(f"dimensoes {a['dim']} -> {b['dim']} m")
    if a.get("malha") != b.get("malha"):
        out.append("malha editada")
    if a.get("camera") != b.get("camera"):
        ca, cb = a.get("camera", {}), b.get("camera", {})
        for k in ("lente", "sensor", "fit", "shift"):
            if ca.get(k) != cb.get(k):
                out.append(f"{k} {ca.get(k)} -> {cb.get(k)}")
    if a.get("anim") != b.get("anim"):
        if not a.get("anim"):
            out.append("ganhou animacao")
        elif not b.get("anim"):
            out.append("perdeu a animacao")
        else:
            piores = [(_dist(x["pos"], y["pos"]), _graus(x["rot"], y["rot"]), x["frame"])
                      for x, y in zip(a["anim"], b["anim"])]
            dp, dr, fr = max(piores)
            out.append(f"animacao mudou (ate {dp:.2f} m / {max(p[1] for p in piores):.1f} graus, f{fr})")
    if a["contrato"] != b["contrato"]:
        for k in _CONTRATO_CHAVES:
            if a["contrato"].get(k) != b["contrato"].get(k):
                out.append(f"contrato.{k} {a['contrato'].get(k)!r} -> {b['contrato'].get(k)!r}")
    if a["pai"] != b["pai"]:
        out.append(f"parent {a['pai'] or '-'} -> {b['pai'] or '-'}")
    if a["colecoes"] != b["colecoes"]:
        out.append(f"colecao {a['colecoes']} -> {b['colecoes']}")
    if a["oculto_render"] != b["oculto_render"]:
        out.append("oculto no render" if b["oculto_render"] else "voltou a aparecer no render")
    geom = any(p.startswith(("movido", "girado", "escala", "dimensoes", "malha")) for p in out)
    if geom and a["contrato"].get("evidencia") == "medido":
        out.append(f"ERA 'medido' ({a['contrato'].get('fonte', '')}): a medida pode nao valer mais")
    return out


def comparar_snapshot(antes=None, depois=None):
    """O que mudou entre o ultimo snapshot e a cena de agora.

    Rodar ao entrar numa cena que ja existe, ANTES de qualquer script. O que
    aparecer aqui e edicao da pessoa: manter, e dizer a ela o que foi visto.
    Sem snapshot nenhum, tudo o que esta na cena e dela.
    Devolve {'tem_snapshot', 'mudou', 'removidos', 'novos', 'alterados',
    'relatorio'}.
    """
    if antes is None:
        antes = ler_snapshot()
    agora = depois or _estado_cena()
    if antes is None:
        nomes = sorted(agora["objetos"])
        return {
            "tem_snapshot": False, "mudou": bool(nomes), "removidos": [],
            "novos": nomes, "alterados": {},
            "relatorio": (
                "SEM SNAPSHOT nesta cena. " + (
                    f"Os {len(nomes)} objetos que estao nela sao da pessoa: "
                    "tirar_snapshot() antes de mexer, e nao recriar nenhum."
                    if nomes else "Cena vazia."
                )
            ),
        }
    A, B = antes["objetos"], agora["objetos"]
    removidos = sorted(set(A) - set(B))
    novos = sorted(set(B) - set(A))
    alterados = {}
    for nome in sorted(set(A) & set(B)):
        d = _diff_objeto(nome, A[nome], B[nome])
        if d:
            alterados[nome] = d
    cena = [f"{k}: {antes['cena'].get(k)} -> {agora['cena'].get(k)}"
            for k in agora["cena"] if antes["cena"].get(k) != agora["cena"].get(k)]
    linhas = [f"DESDE O SNAPSHOT de {antes.get('quando', '?')}"
              + (f" ({antes['nota']})" if antes.get("nota") else "") + ":"]
    for nome in removidos:
        linhas.append(f"  removido: {nome}")
    for nome in novos:
        linhas.append(f"  novo: {nome}")
    for nome, d in alterados.items():
        linhas.append(f"  {nome}: " + "; ".join(d))
    for c in cena:
        linhas.append(f"  cena: {c}")
    mudou = bool(removidos or novos or alterados or cena)
    if not mudou:
        linhas.append("  nada mudou")
    else:
        linhas.append("Essas edicoes sao da pessoa: manter. Nao recriar esses objetos.")
    return {"tem_snapshot": True, "mudou": mudou, "removidos": removidos,
            "novos": novos, "alterados": alterados, "relatorio": "\n".join(linhas)}


def restaurar(snapshot, nomes=None):
    """Devolve posicao, rotacao, escala e lente/sensor aos objetos que existem
    no snapshot e na cena. Para quando foi preciso reconstruir: snapshot do
    estado da pessoa, reconstruir, restaurar.

    NAO restaura animacao, malha nem objeto apagado — camera animada pela
    pessoa nao se reconstroi, se edita no lugar. Devolve os nomes restaurados.
    """
    feitos = []
    for nome, a in snapshot["objetos"].items():
        if nomes is not None and nome not in nomes:
            continue
        o = bpy.data.objects.get(nome)
        if o is None:
            continue
        o.location = a["loc"]
        o.rotation_euler = a["rot"]
        o.scale = a["escala"]
        if o.type == "CAMERA" and "camera" in a:
            o.data.lens = a["camera"]["lente"]
            o.data.sensor_width = a["camera"]["sensor"]
            o.data.sensor_fit = a["camera"]["fit"]
            o.data.shift_x, o.data.shift_y = a["camera"]["shift"]
        feitos.append(nome)
    bpy.context.view_layer.update()
    return feitos


def salvar_com_copia(caminho=None, nota=""):
    """Salva o .blend sem perder o que estava em disco: se o arquivo ja
    existe, copia antes para <nome>_antes_<data-hora>.blend. Tira snapshot
    junto. Devolve {'salvo', 'copia'}."""
    destino = caminho or bpy.data.filepath
    if not destino:
        raise ValueError("Arquivo ainda sem nome: passar o caminho do .blend.")
    copia = None
    if os.path.exists(destino):
        carimbo = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        base, ext = os.path.splitext(destino)
        copia = f"{base}_antes_{carimbo}{ext}"
        shutil.copy2(destino, copia)
    tirar_snapshot(nota)
    bpy.ops.wm.save_as_mainfile(filepath=destino)
    return {"salvo": destino, "copia": copia}
