#!/usr/bin/env python3
# inti-blender / ref_grade.py
# Ler pixel de uma imagem a olho erra dezenas de pixels. Este script desenha
# uma grade numerada sobre a referencia para ler coordenadas de verdade.
#
# No Blender, sem instalar nada (carregar('referencia')):
#   grade('/abs/wide.png', '/abs/wide_grade.jpg')
#   zoom('/abs/wide.png', '/abs/porta.jpg', 820, 300, 400, 300)
# Ou num Python com numpy e Pillow:
#   python3 ref_grade.py grade wide.png wide_grade.jpg
#   python3 ref_grade.py zoom  wide.png porta.jpg 820 300 400 300
#
# Todas as coordenadas, lidas ou escritas, sao pixels da imagem ORIGINAL.
# Fluxo: `grade` para achar a regiao, `zoom` nela para ler o pixel exato.
# Depende de: comparar_foto.py (ler, gravar e redimensionar).

import sys

import numpy as np

if "_caber" not in globals():
    from comparar_foto import _caber, _gravar, _ler

# algarismos 3 x 5, uma linha por grupo de 3 bits
_ALGARISMOS = {"0": "75557", "1": "26227", "2": "71747", "3": "71717", "4": "55711",
               "5": "74717", "6": "74757", "7": "71122", "8": "75757", "9": "75717"}


def _passo_bonito(alvo):
    for p in (5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if p >= alvo:
            return p
    return 2000


def _numero(txt, k):
    """Mascara do numero, cada ponto com k pixels."""
    L = [np.pad(np.array([[int(b) for b in f"{int(c):03b}"] for c in _ALGARISMOS[a]], bool), ((1, 1), (0, 1))) for a in txt]
    return np.kron(np.pad(np.concatenate(L, 1), ((0, 0), (1, 0))), np.ones((k, k), bool))


def _etiqueta(a, x, y, n, cor, k):
    m = _numero(str(n), k)[:max(0, a.shape[0] - y), :max(0, a.shape[1] - x)]
    r = a[y:y + m.shape[0], x:x + m.shape[1]]
    r *= .33
    r[m] = cor


def _desenhar(a, x0, y0, escala, passo, saida):
    """a ja recortada e ampliada; (x0, y0) = pixel original do canto."""
    H, W = a.shape[:2]
    k = max(2, W // 550)
    for eixo, z0, cor in ((1, x0, (1, 1, 0)), (0, y0, (0, 1, 1))):
        v = (int(z0) // passo + 1) * passo
        while round((v - z0) * escala) < a.shape[eixo]:
            p = round((v - z0) * escala)
            f = .6 if v % (passo * 5) == 0 else .3
            faixa = a[:, p] if eixo else a[p]
            faixa[:] = faixa * (1 - f) + np.array(cor) * f
            larg = (4 * len(str(v)) + 1) * k
            for q in ((2, H - 7 * k - 2) if eixo else (2, W - larg - 2)):
                _etiqueta(a, *((p + 2, q) if eixo else (q, p + 2)), v, cor, k)
            v += passo
    _gravar(a, saida)
    return saida


def grade(entrada, saida, largura=1600, passo=None):
    """Imagem inteira com grade. Amarelo = u (colunas), ciano = v (linhas)."""
    src = _ler(entrada)
    h, w = src.shape[:2]
    escala = largura / w
    passo = passo or _passo_bonito(w / 16)
    _desenhar(_caber(src, largura, round(h * escala)).copy(), 0, 0, escala, passo, saida)
    return {"original": (w, h), "passo": passo, "saida": saida}


def zoom(entrada, saida, x, y, w, h, largura=1600, passo=None):
    """Recorte (x, y, w, h) ampliado, grade fina, numeros no pixel original."""
    src = _ler(entrada)
    x, y = max(0, x), max(0, y)
    w, h = min(w, src.shape[1] - x), min(h, src.shape[0] - y)
    if w <= 0 or h <= 0:
        raise ValueError(f"recorte fora da imagem ({src.shape[1]} x {src.shape[0]})")
    escala = largura / w
    passo = passo or _passo_bonito(w / 16)
    _desenhar(_caber(src[y:y + h, x:x + w], largura, round(h * escala)).copy(), x, y, escala, passo, saida)
    return {"recorte": (x, y, w, h), "passo": passo, "saida": saida}


if __name__ == "__main__" and "bpy" not in sys.modules:
    import argparse
    ap = argparse.ArgumentParser(description="Grade numerada para ler pixels de uma referencia.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd, inteiros in (("grade", ()), ("zoom", ("x", "y", "w", "h"))):
        c = sub.add_parser(cmd)
        for n in ("entrada", "saida"):
            c.add_argument(n)
        for n in inteiros:
            c.add_argument(n, type=int)
        c.add_argument("--largura", type=int, default=1600)
        c.add_argument("--passo", type=int)
    a = vars(ap.parse_args())
    print({"grade": grade, "zoom": zoom}[a.pop("cmd")](**a))
