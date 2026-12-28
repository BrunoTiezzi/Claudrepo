# inti-blender / mocap.py
# Captura de movimento que para de tremer e de patinar.
#
#   medir_patinacao(rig, 'foot.L')                 # antes, em mm por quadro
#   suavizar_giros(rig, corte=6)                   # mexe nas curvas: fazer copia
#   travar_pes(rig, ['foot.L', 'foot.R'])          # por constraint, da para tirar
#
# Nuvem de pontos (quadros x juntas x 3, em metros): passa_baixa e ossos_rigidos.
# Ideias: FreeMoCap (AGPL-3). Codigo proprio, a partir da tecnica conhecida.

import math

import bpy
import numpy as np


def passa_baixa(P, fps, corte=6.0):
    """Butterworth de ida e volta: tira tremor sem atrasar o movimento. 6 Hz
    para corpo; 10 a 12 para golpe ou danca rapida. Usar o fps REAL."""
    P = np.asarray(P, float)
    if corte >= fps / 2:
        raise ValueError(f"corte de {corte} Hz nao cabe em {fps} fps")
    n = len(P)
    borda = min(12, n - 1)
    r = math.tan(math.pi * min(corte / .802, fps * .49) / fps)
    q = math.sqrt(2) * r
    a0, a1, a2 = 1 + q + r * r, 2 * (r * r - 1), 1 - q + r * r
    b = r * r / a0

    def um(X):
        X = np.concatenate([2 * X[:1] - X[borda:0:-1], X, 2 * X[-1:] - X[-2:-borda - 2:-1]])
        Y = X.copy()
        for t in range(2, len(X)):
            Y[t] = b * (X[t] + 2 * X[t - 1] + X[t - 2]) - (a1 * Y[t - 1] + a2 * Y[t - 2]) / a0
        return Y[borda:borda + n]

    return um(um(P)[::-1])[::-1]


def ossos_rigidos(P, pais):
    """Cada osso fica com o comprimento mediano da tomada. pais[j] = indice do
    pai, -1 na raiz; o pai vem antes do filho na lista."""
    Q = np.array(P, float)
    for j, p in enumerate(pais):
        if p < 0:
            continue
        if p >= j:
            raise ValueError("o pai tem de vir antes do filho")
        d = P[:, j] - P[:, p]
        c = np.linalg.norm(d, axis=1)
        Q[:, j] = Q[:, p] + d / np.maximum(c, 1e-9)[:, None] * np.nanmedian(c)
    return Q


def contatos(pe, fps, altura=.05, veloc=.6, minimo=4):
    """Quadros em que o pe esta no chao: baixo E devagar, por `minimo` seguidos."""
    v = np.linalg.norm(np.gradient(pe, 1 / fps, axis=0), axis=1)
    c = (pe[:, 2] < np.percentile(pe[:, 2], 5) + altura) & (v < veloc)
    i = 0
    while i < len(c):
        j = i
        while j < len(c) and c[j] == c[i]:
            j += 1
        if c[i] and j - i < minimo:
            c[i:j] = False
        i = j
    return c


def travar_trajetoria(pe, c, mistura=4):
    """Prende cada apoio num ponto so e espalha a correcao nos quadros vizinhos."""
    D, S = np.zeros_like(pe), np.zeros(len(pe))
    n, i = len(pe), 0
    while i < n:
        if not c[i]:
            i += 1
            continue
        j = i
        while j < n and c[j]:
            j += 1
        D[i:j] = np.median(pe[i:j], 0) - pe[i:j]
        for k in range(1, mistura + 1):
            s = .5 + .5 * math.cos(math.pi * k / (mistura + 1))
            for q, de in ((i - k, i), (j - 1 + k, j - 1)):
                if 0 <= q < n and not c[q] and s > S[q]:
                    S[q], D[q] = s, s * D[de]
        i = j
    return pe + D


def curvas_de(o):
    """F-curves do objeto em qualquer Blender (o 5 tirou action.fcurves)."""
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


def _amostra(rig, ossos, frames):
    scn = bpy.context.scene
    atual, R = scn.frame_current, []
    for f in frames:
        scn.frame_set(f)
        ev = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        R.append([(rig.matrix_world @ ev.pose.bones[b].matrix).copy() for b in ossos])
    scn.frame_set(atual)
    return R


def _intervalo(ini, fim):
    s = bpy.context.scene
    return range(s.frame_start if ini is None else ini, (s.frame_end if fim is None else fim) + 1)


def medir_patinacao(rig, pe, ini=None, fim=None, apoio=None):
    """{'mm_por_quadro': deslize medio com o pe no chao, 'apoio': mascara}.
    Passar a mascara de antes para comparar os mesmos quadros depois."""
    s = bpy.context.scene
    X = np.array([m[0].translation[:] for m in _amostra(rig, [pe], _intervalo(ini, fim))])
    c = contatos(X, s.render.fps / s.render.fps_base) if apoio is None else apoio
    ok = c[1:] & c[:-1]
    v = np.linalg.norm(np.diff(X, axis=0), axis=1)
    return {"mm_por_quadro": round(float(1000 * v[ok].mean()), 2) if ok.any() else None, "apoio": c}


def suavizar_giros(rig, corte=6.0):
    """Passa-baixa nas curvas de osso, com chave em todo quadro. MUDA a acao:
    duplicar antes se ela for a unica copia. Quaternion e renormalizado."""
    s = bpy.context.scene
    fps = s.render.fps / s.render.fps_base
    quats, n = {}, 0
    for fc in curvas_de(rig):
        if not fc.data_path.startswith("pose.bones") or len(fc.keyframe_points) < 8:
            continue
        a, b = (int(round(v)) for v in fc.range())
        y = np.array([fc.evaluate(f) for f in range(a, b + 1)])
        if fc.data_path.endswith("rotation_euler"):
            y = np.unwrap(y)
        elif fc.data_path.endswith("rotation_quaternion"):
            quats.setdefault((fc.data_path, a, b), {})[fc.array_index] = (fc, y)
            continue
        _regravar(fc, a, passa_baixa(y, fps, corte))
        n += 1
    for (_p, a, _b), d in quats.items():
        if len(d) < 4:
            continue
        Q = np.column_stack([d[i][1] for i in range(4)])
        for t in range(1, len(Q)):
            if Q[t] @ Q[t - 1] < 0:
                Q[t] *= -1
        Q = passa_baixa(Q, fps, corte)
        Q /= np.linalg.norm(Q, axis=1)[:, None]
        for i in range(4):
            _regravar(d[i][0], a, Q[:, i])
            n += 1
    return f"{n} curvas suavizadas em {corte:g} Hz"


def _regravar(fc, ini, y):
    k = fc.keyframe_points
    k.clear()
    k.add(len(y))
    k.foreach_set("co", np.column_stack([np.arange(ini, ini + len(y)), y]).astype(np.float32).ravel())
    k.foreach_set("interpolation", np.ones(len(y), np.int32))   # linear, uma chave por quadro
    fc.update()


def travar_pes(rig, pes, ini=None, fim=None, mistura=4):
    """Pe no chao nao desliza. pes: ossos do PE; a perna sao os 2 ossos acima.
    IK com alvo animado, mais copia do giro original do pe. Tirar com
    destravar_pes(). Devolve, por pe, o deslize antes e depois (mm/quadro) e
    quanto a perna ficou curta para o alvo, no pior quadro (mm)."""
    s = bpy.context.scene
    fps = s.render.fps / s.render.fps_base
    fr = _intervalo(ini, fim)
    destravar_pes(rig)
    A = _amostra(rig, pes, fr)
    antes = {p: medir_patinacao(rig, p, ini, fim) for p in pes}
    col = bpy.data.collections.get("ALVOS_PES") or bpy.data.collections.new("ALVOS_PES")
    if col.name not in s.collection.children:
        s.collection.children.link(col)
    alvo_pos = {}
    for i, p in enumerate(pes):
        pb = rig.pose.bones[p]
        if pb.parent is None or pb.parent.parent is None:
            raise ValueError(f"'{p}' precisa de canela e coxa acima dele")
        X = np.array([m[i].translation[:] for m in A])
        Y = travar_trajetoria(X, contatos(X, fps), mistura)
        alvo_pos[p] = Y
        e = bpy.data.objects.new(f"ALVO_{rig.name}_{p}", None)
        e.empty_display_size = .08
        e.rotation_mode = "QUATERNION"
        col.objects.link(e)
        ant = None
        for k, f in enumerate(fr):
            q = A[k][i].to_quaternion()
            if ant is not None and q.dot(ant) < 0:
                q.negate()
            ant = q.copy()
            e.location, e.rotation_quaternion = Y[k], q
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("rotation_quaternion", frame=f)
        ik = pb.parent.constraints.new("IK")
        ik.name, ik.target, ik.chain_count = "TRAVA_PE", e, 2
        cr = pb.constraints.new("COPY_ROTATION")
        cr.name, cr.target = "TRAVA_PE", e
    R = {}
    B = _amostra(rig, pes, fr)
    for i, p in enumerate(pes):
        d = np.array([m[i].translation[:] for m in B]) - alvo_pos[p]
        R[p] = {"antes": antes[p]["mm_por_quadro"], "depois": medir_patinacao(rig, p, ini, fim, antes[p]["apoio"])["mm_por_quadro"],
                "falta_mm": round(float(1000 * np.linalg.norm(d, axis=1).max()), 1)}
    return R


def destravar_pes(rig):
    for pb in rig.pose.bones:
        for c in [c for c in pb.constraints if c.name.startswith("TRAVA_PE")]:
            alvo = c.target
            pb.constraints.remove(c)
            if alvo and alvo.name.startswith("ALVO_") and alvo.users <= 2 and not any(alvo == k.target for q in rig.pose.bones for k in q.constraints if hasattr(k, "target")):
                bpy.data.objects.remove(alvo)
