# inti-blocking / camera_de_ref.py
# Reconstruir a camera de UMA imagem aprovada (o wide), medindo em vez de
# acertar a olho: lente, tilt, pan e roll saem das linhas da propria imagem;
# a altura sai de uma regua conhecida (pessoa, porta, carro).
#
#   sol = resolver(W, H, verticais=[...], ao_longo=[...], atraves=[...])
#   altura_camera(sol, de_pe=[(u_pe, v_pe, u_topo, v_topo, 2.10)])
#   ponto_no_chao(sol, u, v)      -> (x, y) em metros: onde assentar o bloco
#   altura_de(sol, pe, topo)      -> altura de algo em pe no chao
#   criar_camera_ref(1, sol, ref) -> CAM_S01 com esses numeros (no Blender)
#   conferir_ref(1, pares)        -> erro em pixels, PASSOU/FALHOU
#
# Pixels: (u, v) na imagem ORIGINAL, u para a direita, v para baixo, lidos
# com ref_grade.py. Mundo: metros, Z para cima, chao em z = 0, +Y na direcao
# das linhas `ao_longo`, origem no chao bem embaixo da camera.
#
# Hipoteses: imagem inteira (sem crop — o centro optico e o centro da
# imagem), pixel quadrado, lente sem distorcao forte. Imagem gerada por IA
# pode nao ter UMA camera: o desajuste das linhas denuncia.
#
# A matematica (pontos de fuga de direcoes ortogonais) so precisa de numpy:
# roda colado na sessao do Blender ou num python comum. O metodo segue o
# lens.py / level.py do projeto Cinematic City (MIT), reescrito para uma
# imagem so e sem scipy.

import math

import numpy as np

SENSOR_SUPER35 = 24.89
_EIXO = {"atraves": 0, "ao_longo": 1, "vertical": 2}


def _rodrigues(r):
    th = float(np.linalg.norm(r))
    if th < 1e-12:
        return np.eye(3)
    k = r / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * (K @ K)


def _m_inicial(tilt_graus, pan_graus=0.0):
    """Mundo -> camera (x direita, y baixo, z frente) para um tilt e um pan."""
    t, p = math.radians(tilt_graus), math.radians(pan_graus)
    frente = np.array([math.sin(p) * math.cos(t), math.cos(p) * math.cos(t), math.sin(t)])
    direita = np.array([math.cos(p), -math.sin(p), 0.0])
    baixo = np.cross(frente, direita)
    return np.array([direita, baixo, frente])


def _residuos(x, M0, linhas, eixos):
    """Para cada linha: distancia (em larguras de imagem) entre uma ponta e a
    reta que liga o meio da linha ao ponto de fuga da sua direcao."""
    f = math.exp(x[0])
    M = _rodrigues(x[1:]) @ M0
    out = np.empty(len(linhas))
    for i, (l, a) in enumerate(zip(linhas, eixos)):
        d = M[:, a]
        vp = np.array([f * d[0], f * d[1], d[2]])
        meio = np.array([(l[0] + l[2]) / 2, (l[1] + l[3]) / 2, 1.0])
        reta = np.cross(meio, vp)
        out[i] = (reta[0] * l[0] + reta[1] * l[1] + reta[2]) / (math.hypot(reta[0], reta[1]) + 1e-15)
    return out


def _ajustar(x0, M0, linhas, eixos, iters=60):
    """Levenberg-Marquardt pequeno, jacobiano numerico. Sem scipy."""
    x = np.array(x0, float)
    r = _residuos(x, M0, linhas, eixos)
    custo = float(r @ r)
    lam = 1e-3
    for _ in range(iters):
        J = np.empty((len(r), 4))
        for j in range(4):
            dx = np.zeros(4)
            dx[j] = 1e-6
            J[:, j] = (_residuos(x + dx, M0, linhas, eixos) - r) / 1e-6
        A = J.T @ J
        g = J.T @ r
        try:
            passo = np.linalg.solve(A + lam * (np.diag(np.diag(A)) + 1e-12 * np.eye(4)), -g)
        except np.linalg.LinAlgError:
            lam *= 10
            continue
        xn = x + passo
        if abs(xn[0]) > 4:          # lente absurda: recusa o passo
            lam *= 10
            continue
        rn = _residuos(xn, M0, linhas, eixos)
        cn = float(rn @ rn)
        if cn < custo:
            melhora = custo - cn
            x, r, custo, lam = xn, rn, cn, max(lam / 3, 1e-9)
            if melhora < 1e-18:
                break
        else:
            lam *= 4
            if lam > 1e9:
                break
    return x, custo


def _arrumar(M):
    """As direcoes de fuga nao tem sinal. Fixar: 'cima' sobe na imagem,
    'ao_longo' se afasta da camera, e o terceiro eixo fecha a mao direita."""
    ez = M[:, 2] if M[1, 2] < 0 else -M[:, 2]
    ey = M[:, 1] if M[2, 1] > 0 else -M[:, 1]
    ex = np.cross(ey, ez)
    return np.column_stack([ex, ey, ez])


def _resolver_uma(linhas, eixos):
    melhor = None
    for mm in (18.0, 35.0, 70.0):
        for tilt in (-5.0, -25.0, -55.0, 15.0):
            for pan in (0.0, 35.0, -35.0):
                M0 = _m_inicial(tilt, pan)
                x, c = _ajustar([math.log(mm / 36.0), 0, 0, 0], M0, linhas, eixos)
                if melhor is None or c < melhor[1]:
                    melhor = (x, c, M0)
    x, c, M0 = melhor
    return math.exp(x[0]), _arrumar(_rodrigues(x[1:]) @ M0), x, M0


def resolver(largura, altura, verticais=(), ao_longo=(), atraves=(),
             sensor=SENSOR_SUPER35, clique_px=1.0, amostras=60):
    """Lente e orientacao da camera a partir de linhas da imagem.

    Cada linha e (u1, v1, u2, v2), dois pixels sobre a MESMA aresta reta.
      verticais - arestas verticais de verdade: quina de parede, batente,
                  poste. Longas, uma bem a esquerda e outra bem a direita.
      ao_longo  - linhas no nivel do chao que se AFASTAM da camera e sao
                  paralelas no mundo: rodape, junta de piso, meio-fio.
      atraves   - (opcional) linhas de nivel em angulo reto com as ao_longo.
    Precisa de duas familias com duas linhas ou mais cada.

    Devolve um dict: lente_mm (no `sensor` dado), lente_intervalo (16-84 %
    refazendo os cliques com erro de `clique_px`), tilt/pan/roll em graus,
    desajuste_px por linha, e 'frouxo' quando a lente nao ficou determinada.
    """
    grupos = (("vertical", verticais), ("ao_longo", ao_longo), ("atraves", atraves))
    cheias = [n for n, g in grupos if len(g) >= 2]
    if len(cheias) < 2:
        raise ValueError(
            "Preciso de duas familias de linhas com duas ou mais cada "
            "(verticais, ao_longo, atraves)."
        )
    W, H = float(largura), float(altura)
    nomes, linhas = [], []
    for nome, g in grupos:
        for l in g:
            if len(l) != 4:
                raise ValueError(f"linha {nome} tem de ser (u1, v1, u2, v2)")
            nomes.append(nome)
            linhas.append([(l[0] - W / 2) / W, (l[1] - H / 2) / W,
                           (l[2] - W / 2) / W, (l[3] - H / 2) / W])
    linhas = np.array(linhas)
    eixos = [_EIXO[n] for n in nomes]

    f, M, x, M0 = _resolver_uma(linhas, eixos)
    res_px = np.abs(_residuos(x, M0, linhas, eixos)) * W

    # Refazer os cliques com mao tremula: quanto a lente se mexe?
    rng = np.random.default_rng(0)
    fs, tilts = [], []
    for _ in range(amostras):
        lj = linhas + rng.normal(0, clique_px / W, linhas.shape)
        xj, _c = _ajustar(x, M0, lj, eixos, iters=25)
        Mj = _arrumar(_rodrigues(xj[1:]) @ M0)
        fs.append(math.exp(xj[0]))
        tilts.append(math.degrees(math.asin(max(-1.0, min(1.0, Mj[2, 2])))))
    lo, hi = np.percentile(fs, [16, 84])

    frente = M[2, :]
    sol = {
        "largura": int(largura), "altura_px": int(altura),
        "sensor_mm": sensor,
        "f_px": f * W,
        "lente_mm": round(f * sensor, 1),
        "lente_intervalo": (round(lo * sensor, 1), round(hi * sensor, 1)),
        "tilt_graus": round(math.degrees(math.asin(max(-1.0, min(1.0, frente[2])))), 1),
        "tilt_desvio": round(float(np.std(tilts)), 2),
        "pan_graus": round(math.degrees(math.atan2(frente[0], frente[1])), 1),
        "roll_graus": round(math.degrees(math.asin(max(-1.0, min(1.0, M[0, 2])))), 1),
        "desajuste_px": [(n, round(float(r), 2)) for n, r in zip(nomes, res_px)],
        "M": M.tolist(),
        "altura_m": None,
    }
    sol["frouxo"] = bool((hi - lo) / f > 0.12)
    avisos = []
    lim = max(1.5, 0.0015 * W)
    if float(res_px.max()) > lim:
        pior = int(res_px.argmax())
        avisos.append(
            f"linha {pior + 1} ({nomes[pior]}) desajusta {res_px[pior]:.1f} px: "
            "ou ela nao e o que voce pensa (tirar e resolver de novo), ou a "
            "imagem nao tem uma camera unica (comum em imagem de IA)"
        )
    if sol["frouxo"]:
        avisos.append(
            "LENTE FROUXA: os cliques cabem em lentes de "
            f"{sol['lente_intervalo'][0]} a {sol['lente_intervalo'][1]} mm. "
            "Linhas mais longas e mais afastadas, ou somar linhas `atraves`. "
            "Camera quase nivelada nao da lente so com verticais"
        )
    sol["avisos"] = avisos
    return sol


def _raio(sol, u, v):
    f = sol["f_px"]
    d = np.array([(u - sol["largura"] / 2) / f, (v - sol["altura_px"] / 2) / f, 1.0])
    return np.array(sol["M"]).T @ d


def _chao_unitario(sol, u, v):
    """Onde o pixel toca o chao, com a camera a 1 unidade de altura."""
    d = _raio(sol, u, v)
    if d[2] >= -1e-9:
        raise ValueError(f"o pixel ({u}, {v}) esta no horizonte ou acima: nao toca o chao")
    t = 1.0 / -d[2]
    return np.array([t * d[0], t * d[1]])


def _topo_unitario(sol, pe, topo):
    g = _chao_unitario(sol, *pe)
    d = _raio(sol, *topo)
    dxy = d[:2]
    t = float(g @ dxy) / float(dxy @ dxy)
    desvio = float(np.linalg.norm(t * dxy - g))
    return 1.0 + t * d[2], desvio


def altura_camera(sol, de_pe=(), no_chao=()):
    """Da a escala a cena: a altura da camera, em metros.

    de_pe   - (u_pe, v_pe, u_topo, v_topo, metros): algo EM PE no chao, de
              altura conhecida. Pe primeiro. Pessoa 1,60-1,80; porta
              2,00-2,10; bancada 0,90; pe-direito 2,60-2,80.
    no_chao - (u1, v1, u2, v2, metros): um comprimento DEITADO no chao, os
              dois pixels no chao. Carro 4,3-4,9; vaga 2,4-2,5; piso 0,60.
    Nunca dar uma altura para `no_chao` nem um comprimento para `de_pe`.

    A mediana vence. Sem regua nenhuma nao ha escala: nao chame, e marque
    tudo que sair daqui como 'estimado'.
    """
    hs = []
    for u1, v1, u2, v2, m in de_pe:
        z, _d = _topo_unitario(sol, (u1, v1), (u2, v2))
        if z <= 0:
            raise ValueError("regua de_pe: o topo ficou abaixo do pe (pe primeiro, depois topo)")
        hs.append(("de_pe", float(m / z)))
    for u1, v1, u2, v2, m in no_chao:
        d = float(np.linalg.norm(_chao_unitario(sol, u1, v1) - _chao_unitario(sol, u2, v2)))
        hs.append(("no_chao", float(m / d)))
    if not hs:
        raise ValueError("Sem regua nao ha escala. Dar ao menos uma em de_pe ou no_chao.")
    vals = [h for _, h in hs]
    h = float(np.median(vals))
    sol["altura_m"] = round(h, 3)
    sol["altura_reguas"] = [(n, round(v, 3)) for n, v in hs]
    sol["altura_espalha"] = round((max(vals) - min(vals)) / h, 3) if len(vals) > 1 else None
    if sol["altura_espalha"] is not None and sol["altura_espalha"] > 0.10:
        sol["avisos"].append(
            f"as reguas discordam em {sol['altura_espalha'] * 100:.0f} %: "
            "uma delas esta errada, ou o pixel do pe nao esta no chao"
        )
    return sol["altura_m"]


def _h(sol):
    if not sol.get("altura_m"):
        raise ValueError("Falta a escala: rodar altura_camera(sol, ...) antes.")
    return sol["altura_m"]


def ponto_no_chao(sol, u, v):
    """(x, y) em metros de um pixel que esta NO CHAO (o pe do objeto, nao o
    meio dele)."""
    g = _chao_unitario(sol, u, v) * _h(sol)
    return (round(float(g[0]), 3), round(float(g[1]), 3))


def distancia_no_chao(sol, p1, p2):
    """Metros entre dois pixels que estao no chao."""
    a = _chao_unitario(sol, *p1)
    b = _chao_unitario(sol, *p2)
    return round(float(np.linalg.norm(a - b)) * _h(sol), 3)


def altura_de(sol, pe, topo):
    """Altura (m) de algo em pe no chao: pixel do pe e pixel do topo, na
    mesma vertical. Devolve (altura, desvio): o desvio e quanto o topo passa
    longe da vertical do pe — grande = os dois pixels nao sao a mesma
    vertical."""
    z, d = _topo_unitario(sol, pe, topo)
    return (round(float(z) * _h(sol), 3), round(float(d) * _h(sol), 3))


def resumo(sol):
    """Texto curto com o que foi medido e o que ficou frouxo."""
    l = [
        f"Lente {sol['lente_mm']} mm (sensor {sol['sensor_mm']} mm), "
        f"provavel entre {sol['lente_intervalo'][0]} e {sol['lente_intervalo'][1]}",
        f"Tilt {sol['tilt_graus']:+.1f} graus (+-{sol['tilt_desvio']}), "
        f"pan {sol['pan_graus']:+.1f} em relacao as linhas ao_longo, roll {sol['roll_graus']:+.1f}",
        "Desajuste por linha (px): " + ", ".join(f"{n} {r}" for n, r in sol["desajuste_px"]),
    ]
    if sol.get("altura_m"):
        l.append(f"Altura da camera {sol['altura_m']} m, das reguas {sol['altura_reguas']}")
    else:
        l.append("SEM ESCALA: nenhuma regua dada")
    l += ["AVISO: " + a for a in sol["avisos"]]
    return "\n".join(l)


# ---------------------------------------------------------------- Blender --
try:
    import bpy
    from mathutils import Matrix, Vector
except ImportError:      # python comum: so a matematica acima
    bpy = None


def criar_camera_ref(shot, sol, ref_caminho=None, alpha=0.5):
    """Cria (ou atualiza) a CAM_S{shot} com a camera medida da referencia e
    poe a imagem de fundo nela, para o screenshot sair sobreposto.

    A resolucao do render passa a ter a proporcao da referencia (a largura
    fica) — sem isso o quadro do Blender nao e o quadro da imagem."""
    h = _h(sol)
    nome = f"CAM_S{shot:02d}"
    cam = bpy.data.objects.get(nome)
    if cam is None:
        cam = bpy.data.objects.new(nome, bpy.data.cameras.new(nome))
        col = bpy.data.collections.get("CAMS")
        (col or bpy.context.scene.collection).objects.link(cam)
    d = cam.data
    d.sensor_fit = "HORIZONTAL"
    d.sensor_width = sol["sensor_mm"]
    d.lens = sol["f_px"] / sol["largura"] * sol["sensor_mm"]
    d.shift_x = d.shift_y = 0.0
    # camera do Blender: X direita, Y cima, -Z frente
    R = np.array(sol["M"]).T @ np.diag([1.0, -1.0, -1.0])
    cam.matrix_world = Matrix.Translation(Vector((0.0, 0.0, h))) @ Matrix(R.tolist()).to_4x4()
    cam["ref_largura"] = sol["largura"]
    cam["ref_altura"] = sol["altura_px"]
    cam["origem"] = "medida da referencia (camera_de_ref)"
    cam["lente_intervalo"] = list(sol["lente_intervalo"])

    scn = bpy.context.scene
    rx = scn.render.resolution_x
    ry = int(round(rx * sol["altura_px"] / sol["largura"] / 2.0)) * 2
    scn.render.resolution_y = ry
    scn.camera = cam

    if ref_caminho:
        img = bpy.data.images.load(ref_caminho, check_existing=True)
        d.show_background_images = True
        while len(d.background_images):
            d.background_images.remove(d.background_images[0])
        bg = d.background_images.new()
        bg.image = img
        bg.alpha = alpha
        bg.display_depth = "FRONT"
    return {"camera": nome, "lente_mm": round(d.lens, 1), "altura_m": h,
            "resolucao": (rx, ry)}


def projetar(shot, ponto):
    """Ponto do mundo (x, y, z) -> pixel (u, v) NA REFERENCIA, pela CAM_S."""
    cam = bpy.data.objects[f"CAM_S{shot:02d}"]
    W, H = cam["ref_largura"], cam["ref_altura"]
    p = cam.matrix_world.inverted() @ Vector(ponto)
    if p.z >= 0:
        raise ValueError(f"o ponto {tuple(ponto)} esta atras da camera")
    f = cam.data.lens / cam.data.sensor_width * W
    return (W / 2 + f * p.x / -p.z, H / 2 - f * p.y / -p.z)


def canto(nome, sx=0, sy=0, sz=-1):
    """Ponto da caixa envolvente de um objeto, em coordenadas do mundo.
    Cada s e -1 (minimo), 0 (meio) ou +1 (maximo) no eixo LOCAL do objeto.
    canto('carro') = centro da base; canto('porta', -1, 0, 1) = quina de cima."""
    o = bpy.data.objects[nome]
    bb = [Vector(c) for c in o.bound_box]
    lo = Vector((min(c.x for c in bb), min(c.y for c in bb), min(c.z for c in bb)))
    hi = Vector((max(c.x for c in bb), max(c.y for c in bb), max(c.z for c in bb)))
    loc = Vector(((lo[i] + hi[i]) / 2 + s * (hi[i] - lo[i]) / 2
                  for i, s in enumerate((sx, sy, sz))))
    return tuple(o.matrix_world @ loc)


def conferir_ref(shot, pares, limite=0.01):
    """Gate da reconstrucao: os blocos caem onde a imagem aprovada diz?

    pares: [(rotulo, ponto_3d, (u, v))] — o ponto do mundo (use canto())
    e o pixel correspondente lido na referencia. Marcar pes de objeto,
    quinas de parede, topo de porta: coisas pontuais.
    PASSA se todo erro <= `limite` x largura da imagem (1 % = 16 px a 1600).
    """
    cam = bpy.data.objects[f"CAM_S{shot:02d}"]
    W = cam["ref_largura"]
    lim = limite * W
    linhas, ok, erros = [], True, []
    for rotulo, ponto, (u, v) in pares:
        pu, pv = projetar(shot, ponto)
        e = math.hypot(pu - u, pv - v)
        erros.append(e)
        passou = e <= lim
        ok = ok and passou
        linhas.append(f"  {rotulo}: {e:.1f} px — {'ok' if passou else 'FORA'}"
                      f" (bloco em {pu:.0f},{pv:.0f}; imagem em {u:.0f},{v:.0f})")
    cab = (f"RECONSTRUCAO — SHOT {shot}: limite {lim:.1f} px "
           f"({limite * 100:.1f} % de {W} px), pior {max(erros):.1f} px")
    return {"ok": ok, "erros_px": [round(e, 1) for e in erros],
            "relatorio": "\n".join([cab] + linhas + ["RESULTADO: " + ("PASSOU" if ok else "FALHOU")])}
