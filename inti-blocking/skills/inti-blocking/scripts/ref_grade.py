#!/usr/bin/env python3
# inti-blocking / ref_grade.py
# Ler pixel de uma imagem a olho erra dezenas de pixels. Este script desenha
# uma grade numerada sobre a referencia para ler coordenadas de verdade.
# Roda num python comum com Pillow (NAO dentro do Blender).
#
#   python3 ref_grade.py grade wide.png wide_grade.jpg
#   python3 ref_grade.py zoom  wide.png porta.jpg 820 300 400 300
#
# Todas as coordenadas, lidas ou escritas, sao pixels da imagem ORIGINAL.
# Fluxo: `grade` para achar a regiao, `zoom` nela para ler o pixel exato.

import argparse

from PIL import Image, ImageDraw, ImageFont


def _passo_bonito(alvo):
    for p in (5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if p >= alvo:
            return p
    return 2000


def _fonte(tam):
    try:
        return ImageFont.load_default(size=tam)
    except TypeError:
        return ImageFont.load_default()


def _desenhar(img, x0, y0, escala, passo, saida):
    """img ja recortada e ampliada; (x0, y0) = pixel original do canto."""
    d = ImageDraw.Draw(img, "RGBA")
    W, H = img.size
    fonte = _fonte(max(11, W // 110))
    x = (int(x0) // passo + 1) * passo
    while (x - x0) * escala < W:
        px = (x - x0) * escala
        forte = x % (passo * 5) == 0
        d.line([(px, 0), (px, H)], fill=(255, 255, 0, 150 if forte else 70), width=1)
        for py in (2, H - fonte.size - 4):
            d.rectangle([px + 2, py, px + 4 + fonte.getlength(str(x)), py + fonte.size + 2], fill=(0, 0, 0, 170))
            d.text((px + 3, py), str(x), fill=(255, 255, 0, 255), font=fonte)
        x += passo
    y = (int(y0) // passo + 1) * passo
    while (y - y0) * escala < H:
        py = (y - y0) * escala
        forte = y % (passo * 5) == 0
        d.line([(0, py), (W, py)], fill=(0, 255, 255, 150 if forte else 70), width=1)
        for px in (2, W - fonte.getlength(str(y)) - 6):
            d.rectangle([px, py + 2, px + 3 + fonte.getlength(str(y)), py + fonte.size + 4], fill=(0, 0, 0, 170))
            d.text((px + 1, py + 2), str(y), fill=(0, 255, 255, 255), font=fonte)
        y += passo
    img.convert("RGB").save(saida, quality=92)
    return saida


def grade(entrada, saida, largura=1600, passo=None):
    """Imagem inteira com grade. Amarelo = u (colunas), ciano = v (linhas)."""
    src = Image.open(entrada).convert("RGB")
    escala = largura / src.width
    img = src.resize((largura, round(src.height * escala)), Image.LANCZOS)
    passo = passo or _passo_bonito(src.width / 16)
    _desenhar(img, 0, 0, escala, passo, saida)
    return {"original": src.size, "passo": passo, "saida": saida}


def zoom(entrada, saida, x, y, w, h, largura=1600, passo=None):
    """Recorte (x, y, w, h) ampliado, grade fina, numeros no pixel original."""
    src = Image.open(entrada).convert("RGB")
    x, y = max(0, x), max(0, y)
    w, h = min(w, src.width - x), min(h, src.height - y)
    escala = largura / w
    img = src.crop((x, y, x + w, y + h)).resize((largura, round(h * escala)), Image.LANCZOS)
    passo = passo or _passo_bonito(w / 16)
    _desenhar(img, x, y, escala, passo, saida)
    return {"recorte": (x, y, w, h), "passo": passo, "saida": saida}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Grade numerada para ler pixels de uma referencia.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grade")
    g.add_argument("entrada"); g.add_argument("saida")
    g.add_argument("--largura", type=int, default=1600); g.add_argument("--passo", type=int)
    z = sub.add_parser("zoom")
    z.add_argument("entrada"); z.add_argument("saida")
    for n in ("x", "y", "w", "h"):
        z.add_argument(n, type=int)
    z.add_argument("--largura", type=int, default=1600); z.add_argument("--passo", type=int)
    a = ap.parse_args()
    if a.cmd == "grade":
        print(grade(a.entrada, a.saida, a.largura, a.passo))
    else:
        print(zoom(a.entrada, a.saida, a.x, a.y, a.w, a.h, a.largura, a.passo))
