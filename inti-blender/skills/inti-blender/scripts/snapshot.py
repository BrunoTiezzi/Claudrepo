# inti-blender / snapshot.py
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
# Objeto animado que a pessoa mexeu SEM gravar keyframe volta sozinho ao lugar
# assim que o frame muda. Por isso a posicao dele e lida antes de tudo,
# devolvida no fim, e sai no relatorio como SEM KEYFRAME.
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
from mathutils import Euler, Quaternion

SNAP_TEXTO = "INTI_SNAPSHOT"
SNAP_ANTERIOR = "INTI_SNAPSHOT_ANTERIOR"
_CONTRATO_CHAVES = ("hex", "categoria", "ref_slot", "evidencia", "fonte", "tol_m")


VERSAO = 2                 # 2 = luz, material, mundo, modificador, motor, quaternion
_NAO_CONFERE = "nao confere: pose de rig, particulas, composicao, imagem editada"
_PULAR = {"name", "location", "location_absolute", "width", "height", "dimensions", "select", "hide", "label", "parent", "color",
          "use_custom_color", "is_active_output", "warning_propagation", "is_active", "execution_time", "persistent_uid", "is_override_data"}


def _lista(v, n=4):
    return [round(float(x), n) for x in v]


def _animado(o):
    for dono in (o, getattr(o, "data", None)):
        ad = getattr(dono, "animation_data", None)
        if ad is not None and (ad.action is not None or len(ad.nla_tracks)):
            return True
    return False


def _simples(d):
    """Os campos simples de um dado do Blender, em texto."""
    out = []
    for p in d.bl_rna.properties:
        k = p.identifier
        if p.is_readonly or k in _PULAR or k.startswith(("bl_", "show_")) and k != "show_render":
            continue
        v = getattr(d, k, None)
        if p.type == "FLOAT":
            v = _lista(v) if p.is_array else round(v, 4)
        elif p.type == "POINTER":
            v = getattr(v, "name", None)
        elif p.type == "COLLECTION":
            continue
        elif getattr(p, "is_array", False):
            v = list(v)
        out.append(f"{k}={v}")
    return out


def _nos(arvore, vistos=()):
    """Nos, valores e ligacoes. Posicao do no na tela nao conta."""
    out = []
    for n in sorted(arvore.nodes, key=lambda n: n.name):
        out += [n.name, *_simples(n)]
        for s in n.inputs:
            if not s.is_linked and hasattr(s, "default_value"):
                v = s.default_value
                out.append(f"{s.identifier}={v if isinstance(v, (str, int, bool)) or v is None else getattr(v, 'name', None) or (round(v, 4) if isinstance(v, float) else _lista(v))}")
        if n.type in ("VALUE", "RGB"):
            v = n.outputs[0].default_value
            out.append(str(round(v, 4) if n.type == "VALUE" else _lista(v)))
        rampa = getattr(n, "color_ramp", None)
        if rampa:
            out += [f"{e.position:.4f}{_lista(e.color)}" for e in rampa.elements]
        curva = getattr(n, "mapping", None)
        if hasattr(curva, "curves"):
            out += [str(_lista(p.location)) for c in curva.curves for p in c.points]
        if getattr(n, "node_tree", None) and n.node_tree.name not in vistos:
            out += _nos(n.node_tree, (*vistos, n.node_tree.name))
        if getattr(n, "image", None):
            out.append(n.image.filepath)
    out += sorted(f"{k.from_node.name}.{k.from_socket.identifier}>{k.to_node.name}.{k.to_socket.identifier}" for k in arvore.links)
    return out


def _marca(partes):
    return hashlib.md5("|".join(map(str, partes)).encode()).hexdigest()[:10]


def _marca_material(m):
    return _marca([_lista(m.diffuse_color)] + (_nos(m.node_tree) if m.node_tree else []))


def _luz(d):
    out = {"tipo": d.type, "energia": round(d.energy, 3), "cor": _lista(d.color)}
    for k, nome in (("size", "tamanho"), ("size_y", "tamanho_y"), ("shape", "forma"), ("shadow_soft_size", "raio"),
                    ("angle", "angulo"), ("spot_size", "cone"), ("spot_blend", "borda"), ("exposure", "exposicao"), ("temperature", "temperatura")):
        v = getattr(d, k, None)
        if v is not None:
            out[nome] = round(v, 4) if isinstance(v, float) else v
    return out


def _giro(o):
    if o.rotation_mode == "QUATERNION":
        return _lista(o.rotation_quaternion.to_euler())
    if o.rotation_mode == "AXIS_ANGLE":
        a = o.rotation_axis_angle
        return _lista(Quaternion(a[1:], a[0]).to_euler())
    return _lista(o.rotation_euler)


_CANAIS = ("location", "rotation_euler", "rotation_quaternion", "rotation_axis_angle", "scale", "hide_viewport", "hide_render")
_CANAIS_DADO = ("lens", "energy", "color", "shift_x", "shift_y")


def _na_mao(o):
    """O que esta nos campos AGORA, antes de o frame mudar."""
    d = o.data
    return [(dono, k, v if isinstance(v, (bool, int, float)) else tuple(v))
            for dono, nomes in ((o, _CANAIS), (d, _CANAIS_DADO)) for k in nomes if dono and hasattr(dono, k)
            for v in (getattr(dono, k),)]


def _difere(a, b):
    a, b = (x if isinstance(x, tuple) else (x,) for x in (a, b))
    return max(abs(x - y) for x, y in zip(a, b)) > 1e-4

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
        "rot": _giro(o),
        "escala": _lista(o.scale),
        "dim": _lista(o.dimensions, 3),
        "pai": o.parent.name if o.parent else "",
        "modo_rot": o.rotation_mode,
        "colecoes": sorted(c.name for c in o.users_collection),
        "oculto_render": bool(o.hide_render),
        "contrato": {k: o[k] for k in _CONTRATO_CHAVES if k in o.keys()},
    }
    if o.type == "CAMERA":
        c = o.data
        d["camera"] = {"lente": round(c.lens, 3), "sensor": round(c.sensor_width, 3),
                       "fit": c.sensor_fit, "shift": _lista((c.shift_x, c.shift_y)),
                       "desfoque": [c.dof.use_dof, round(c.dof.focus_distance, 4), round(c.dof.aperture_fstop, 3)]}
    if o.type == "LIGHT":
        d["luz"] = _luz(o.data)
    if len(o.material_slots):
        d["materiais"] = [s.material.name if s.material else "" for s in o.material_slots]
    if len(o.modifiers):
        d["modificadores"] = {m.name: _marca([m.type, *_simples(m)]) for m in o.modifiers}
    if o.type == "MESH":
        if o.mode == "EDIT":
            o.update_from_editmode()
        co = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", co)
        d["malha"] = [len(o.data.vertices),
                      hashlib.md5(np.round(co, 4).tobytes()).hexdigest()[:10]]
    return d


def _estado_cena():
    scn = bpy.context.scene
    atual, sub = scn.frame_current, scn.frame_subframe
    mao = {o.name: _na_mao(o) for o in scn.objects if _animado(o)}
    frames = sorted({scn.frame_start, (scn.frame_start + scn.frame_end) // 2, scn.frame_end})
    # Objeto animado muda de lugar com o frame: ler tudo no primeiro frame do
    # range, depois amostrar a animacao, e so entao devolver o frame atual.
    scn.frame_set(scn.frame_start)
    objetos = {o.name: _estado_objeto(o) for o in scn.objects}
    for o in scn.objects:
        if _animado(o):
            objetos[o.name]["anim"] = _amostra_anim(o, frames)
    materiais = {m.name: _marca_material(m) for m in {s.material for o in scn.objects for s in o.material_slots if s.material}}
    scn.frame_set(atual, subframe=sub)
    for nome, canais in mao.items():                 # devolver o que a pessoa mexeu sem gravar
        solto = {}
        for dono, k, v in canais:
            w = getattr(dono, k)
            if _difere(v, w if isinstance(w, (bool, int, float)) else tuple(w)):
                setattr(dono, k, v)
                solto[k] = v if isinstance(v, (bool, int, float)) else _lista(v)
        if solto:
            objetos[nome]["sem_keyframe"] = {"frame": atual, **solto}
    bpy.context.view_layer.update()
    w = scn.world
    return {
        "versao": VERSAO,
        "materiais": materiais,
        "cena": {
            "fps": scn.render.fps,
            "resolucao": [scn.render.resolution_x, scn.render.resolution_y],
            "frames": [scn.frame_start, scn.frame_end],
            "motor": scn.render.engine,
            "mundo": [w.name, _marca([_lista(w.color)] + (_nos(w.node_tree) if w.node_tree else []))] if w else "",
            "view_transform": scn.view_settings.view_transform,
            "exposicao": round(scn.view_settings.exposure, 3),
            "dither": round(scn.render.dither_intensity, 3),
            "camera_ativa": scn.camera.name if scn.camera else "",
        },
        "objetos": objetos,
    }


def tirar_snapshot(nota="", caminho=None):
    """Grava o estado da cena. Chamar ao terminar um bloco de trabalho — o que
    mudar depois disso foi a pessoa que mudou. O registro que estava la vira o
    anterior: ler_snapshot(anterior=True). `caminho` grava tambem um JSON em
    disco (opcional)."""
    snap = _estado_cena()
    snap["quando"] = datetime.datetime.now().isoformat(timespec="seconds")
    snap["arquivo"] = bpy.data.filepath
    snap["nota"] = nota
    texto = bpy.data.texts.get(SNAP_TEXTO) or bpy.data.texts.new(SNAP_TEXTO)
    if texto.as_string().strip():
        velho = bpy.data.texts.get(SNAP_ANTERIOR) or bpy.data.texts.new(SNAP_ANTERIOR)
        velho.clear()
        velho.write(texto.as_string())
    texto.clear()
    texto.write(json.dumps(snap, ensure_ascii=False, indent=1))
    if caminho:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False, indent=1)
    return snap


def ler_snapshot(caminho=None, anterior=False):
    """O ultimo snapshot (do .blend, ou de um JSON), ou o de antes dele. None
    se nao houver."""
    if caminho:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    texto = bpy.data.texts.get(SNAP_ANTERIOR if anterior else SNAP_TEXTO)
    if texto is None or not texto.as_string().strip():
        return None
    return json.loads(texto.as_string())


def _dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def _graus(a, b):
    q = Euler(a).to_quaternion().rotation_difference(Euler(b).to_quaternion())
    return abs(q.angle) * 57.29578


def _diff_objeto(nome, a, b, novo=True):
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
        for k in ("lente", "sensor", "fit", "shift", "desfoque"):
            if k in ca and ca.get(k) != cb.get(k):
                out.append(f"{k} {ca.get(k)} -> {cb.get(k)}")
    if "luz" in a and a["luz"] != b.get("luz"):
        out += [f"luz: {k} {a['luz'].get(k)} -> {v}" for k, v in b.get("luz", {}).items() if a["luz"].get(k) != v]
    if novo and a.get("materiais", []) != b.get("materiais", []):
        out.append(f"material {a.get('materiais', [])} -> {b.get('materiais', [])}")
    if novo and a.get("modificadores", {}) != b.get("modificadores", {}):
        ma, mb = a.get("modificadores", {}), b.get("modificadores", {})
        out.append("modificador mudou: " + ", ".join(sorted(k for k in set(ma) | set(mb) if ma.get(k) != mb.get(k))))
    if b.get("sem_keyframe") and b["sem_keyframe"] != a.get("sem_keyframe"):
        s = dict(b["sem_keyframe"])
        out.append(f"mexido no f{s.pop('frame')} SEM KEYFRAME ({', '.join(f'{k} {v}' for k, v in s.items())}): some quando o "
                   "frame mudar. Perguntar se vale para o quadro ou para o move todo, e gravar antes de qualquer render ou gate")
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
    versao = antes.get("versao", 1)
    removidos = sorted(set(A) - set(B))
    novos = sorted(set(B) - set(A))
    alterados = {}
    for nome in sorted(set(A) & set(B)):
        d = _diff_objeto(nome, A[nome], B[nome], versao >= 2)
        if d:
            alterados[nome] = d
    cena = [f"{k}: {antes['cena'].get(k)} -> {agora['cena'].get(k)}"
            for k in agora["cena"] if k in antes["cena"] and antes["cena"][k] != agora["cena"][k]]
    ma = antes.get("materiais", {})
    cena += [f"material '{m}' editado" for m, v in sorted(agora["materiais"].items()) if ma.get(m, v) != v]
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
        linhas.append(f"  nada mudou ({_NAO_CONFERE})")
    else:
        linhas.append("Essas edicoes sao da pessoa: manter. Nao recriar esses objetos.")
    if versao < VERSAO:
        linhas.append("  (registro antigo: luz, material e modificador nao foram conferidos desta vez)")
    return {"tem_snapshot": True, "mudou": mudou, "removidos": removidos,
            "novos": novos, "alterados": alterados, "relatorio": "\n".join(linhas)}


def restaurar(snapshot, nomes=None):
    """Devolve posicao, rotacao, escala e lente/sensor aos objetos que existem
    no snapshot e na cena. Para quando foi preciso reconstruir: snapshot do
    estado da pessoa, reconstruir, restaurar.

    NAO restaura animacao, malha, luz, material nem objeto apagado — camera animada pela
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
        q = Euler(a["rot"]).to_quaternion()
        o.rotation_mode = a.get("modo_rot", o.rotation_mode)
        if o.rotation_mode == "QUATERNION":
            o.rotation_quaternion = q
        elif o.rotation_mode == "AXIS_ANGLE":
            eixo, ang = q.to_axis_angle()
            o.rotation_axis_angle = (ang, *eixo)
        else:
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
    existe, copia antes para <nome>_antes_<data-hora>.blend.
    Com `nota` (= terminei um bloco de trabalho), tira snapshot junto. Sem
    ela, so salva: o registro fica como estava e `pendentes` traz o que mudou
    desde ele, que pode ser edicao da pessoa ainda nao lida.
    Devolve {'salvo', 'copia', 'pendentes'}."""
    destino = caminho or bpy.data.filepath
    if not destino:
        raise ValueError("Arquivo ainda sem nome: passar o caminho do .blend.")
    copia, pendentes = None, ""
    if os.path.exists(destino):
        carimbo = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        base, ext = os.path.splitext(destino)
        copia = f"{base}_antes_{carimbo}{ext}"
        shutil.copy2(destino, copia)
    if nota:
        tirar_snapshot(nota)
    else:
        c = comparar_snapshot()
        pendentes = c["relatorio"] if c["mudou"] else ""
    bpy.ops.wm.save_as_mainfile(filepath=destino)
    return {"salvo": destino, "copia": copia, "pendentes": pendentes}
