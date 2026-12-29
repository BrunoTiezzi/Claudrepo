# inti-blender / comparar_foto.py
# "Parece CG" vira numero: mede, regiao por regiao, quanto detalhe o render tem
# a mais ou a menos que a FOTO, do fino ao grosso (uma faixa por oitava), e a
# diferenca de cor. Diz ONDE mexer e em que escala; nao diz se ficou bonito.
#
#   python3 comparar_foto.py foto.png render.png "sofa=1325,845,1546,970" ... [--folha f.png]
#
# Dentro do Blender: comparar_foto(foto, render, {"sofa": (x0, y0, x1, y1)})
#
# - Regioes em pixels da FOTO (achar com ref_grade.py). O render tem de sair da
#   mesma camera (conferir_ref aprovado): a regiao precisa cair na mesma peca.
# - A regiao pega UMA superficie. Contorno, sombra dura ou objeto dentro dela
#   entram na conta e estragam a leitura.
# - Render menor que a foto perde detalhe so por ser menor: recusa abaixo de 90 %.
# - A oitava mais fina so conta quando SOBRA muito (trama serrilhando). Quando
#   falta, nao diz nada: foto comprimida ou mole perde justamente ela.
#
# Antes do detalhe, a forma: contorno do blocking desenhado sobre a foto, o still
# ou um quadro do video. Usar o PNG do PASS_ID, que tem borda exata.
#
#   python3 comparar_foto.py foto.png SHOT_S01_ID_f0001.png --contorno conferir.png
#
# Python comum com numpy + Pillow, ou o python do Blender (sem Pillow).
# Testado no Blender 4.4, 4.5 e 5.3.

import os
import sys

import numpy as np

OITAVAS = (.7, 1.4, 2.8, 5.6, 11.2)          # sigma em pixels da foto; detalhe de ~2 a ~50 px
LIMITE_DB = 4.0                              # 4 dB = 1,6 vez o contraste


def _ler(caminho):
    """RGB 0..1 como esta gravado (sRGB), linha 0 em cima."""
    caminho = os.path.abspath(caminho)
    try:
        from PIL import Image
        return np.asarray(Image.open(caminho).convert("RGB"), np.float32) / 255
    except ImportError:
        import bpy
        im = bpy.data.images.load(caminho, check_existing=False); im.colorspace_settings.name = "Non-Color"
        w, h = im.size; a = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, -1)[::-1, :, :3].copy()
        bpy.data.images.remove(im); return a


def _gravar(a, caminho):
    a = np.clip(a, 0, 1); caminho = os.path.abspath(caminho)
    try:
        from PIL import Image
        Image.fromarray((a * 255 + .5).astype(np.uint8)).save(caminho, quality=92)
    except ImportError:
        import bpy
        h, w = a.shape[:2]; im = bpy.data.images.new("folha", w, h); im.colorspace_settings.name = "Non-Color"
        b = np.ones((h, w, 4), np.float32); b[..., :3] = a[::-1]; im.pixels.foreach_set(b.ravel()); im.filepath_raw = caminho; im.file_format = "JPEG" if caminho.lower().endswith((".jpg", ".jpeg")) else "PNG"; im.save(); bpy.data.images.remove(im)


def _caber(a, w, h):
    """Redimensiona: media de area ao reduzir, bilinear ao ampliar."""
    def eixo(a, n):
        m = a.shape[0]
        if m == n: return a
        if m > n:
            s = np.concatenate([np.zeros((1, *a.shape[1:]), np.float64), np.cumsum(a, 0, dtype=np.float64)]); x = np.arange(n + 1) * m / n; i = np.minimum(x.astype(int), m - 1); f = (x - i).reshape(-1, *[1] * (a.ndim - 1)); v = s[i] * (1 - f) + s[i + 1] * f; return (np.diff(v, axis=0) * n / m).astype(np.float32)
        x = np.clip((np.arange(n) + .5) * m / n - .5, 0, m - 1); i = np.minimum(x.astype(int), max(m - 2, 0)); f = (x - i).reshape(-1, *[1] * (a.ndim - 1)); return (a[i] * (1 - f) + a[np.minimum(i + 1, m - 1)] * f).astype(np.float32)
    return eixo(eixo(a, h).swapaxes(0, 1), w).swapaxes(0, 1)


def _borrar(a, s):
    r = max(1, int(3 * s + .5)); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
    for _ in range(2):
        b = np.pad(a, ((r, r), (0, 0)), mode="reflect" if a.shape[0] > r else "edge"); a = sum(k[i] * b[i:i + a.shape[0]] for i in range(2 * r + 1)).T
    return a


def _faixas(l):
    """Contraste (dB) por oitava, sobre a luminancia dividida pela media: luz geral nao conta."""
    l = l / max(l.mean(), 1e-4); o = []
    for s in OITAVAS:
        d = _borrar(l, s) - _borrar(l, 2 * s); o.append(10 * np.log10((d ** 2).mean() + 1e-9))
    return np.array(o)


def comparar_foto(foto, render, regioes, folha=None, limite=LIMITE_DB):
    """{nome: {"db": [...], "contraste": x, "cor": (dr, dg, db), "diz": texto}}.
    db > 0 = o render tem detalhe demais naquela escala."""
    A = _ler(foto); H, W = A.shape[:2]; B = _ler(render)
    if abs(B.shape[1] / B.shape[0] - W / H) > .01: raise ValueError("foto e render com proporcoes diferentes: nao e a mesma camera")
    if B.shape[1] < .9 * W: raise ValueError(f"render com {B.shape[1]} px de largura e foto com {W}: renderizar no tamanho da foto")
    B = _caber(B, W, H); peso = np.array((.2126, .7152, .0722), np.float32); R = {}; linhas = []
    for nome, (x0, y0, x1, y1) in regioes.items():
        a, b = A[int(y0):int(y1), int(x0):int(x1)], B[int(y0):int(y1), int(x0):int(x1)]
        if min(a.shape[:2]) < 24: raise ValueError(f"{nome}: regiao menor que 24 px, nao da para medir")
        d = _faixas(b @ peso) - _faixas(a @ peso); util = d[1:]; m = float(util.mean()); cor = tuple(int(round(v)) for v in (b.mean((0, 1)) - a.mean((0, 1))) * 255)
        fino, grosso = float(d[1:3].mean()), float(d[3:].mean()); f = []
        if fino > limite or d[0] > 1.5 * limite: f.append("trama ou grao forte demais")
        elif fino < -limite: f.append("falta detalhe fino")
        if grosso > limite: f.append("manchas ou dobras fortes demais")
        elif grosso < -limite: f.append("faltam manchas ou dobras largas")
        if max(cor) - min(cor) > 24: f.append("matiz diferente")
        if abs(sum(cor)) / 3 > 30: f.append("claro demais" if sum(cor) > 0 else "escuro demais")
        R[nome] = {"db": [round(float(v), 1) for v in d], "contraste": round(10 ** (m / 20), 2), "cor": cor, "diz": "; ".join(f) or "dentro"}
        if folha:
            e = 180 / a.shape[0]; w = min(420, max(24, int(a.shape[1] * e))); linhas.append((_caber(a, w, 180), _caber(b, w, 180)))
    if folha:
        F = np.zeros((186 * len(linhas), 846, 3), np.float32)
        for i, (a, b) in enumerate(linhas): F[i * 186:i * 186 + 180, :a.shape[1]] = a; F[i * 186:i * 186 + 180, 426:426 + b.shape[1]] = b
        _gravar(F, folha)
    return R


def contorno_na_foto(foto, render, saida, cor=(0, 1, 1), limiar=.06):
    """Desenha as bordas do render por cima da foto. Mostra o que esta fora do
    lugar; nao da nota (para nota em pixels: conferir_ref). Devolve a fracao do
    quadro que virou contorno: perto de 0 = render errado; acima de .2 = limiar
    baixo demais ou render com textura."""
    A = _ler(foto).copy(); H, W = A.shape[:2]; B = _ler(render)
    if abs(B.shape[1] / B.shape[0] - W / H) > .01: raise ValueError("foto e render com proporcoes diferentes: nao e a mesma camera")
    y = np.minimum(((np.arange(H) + .5) * B.shape[0] / H).astype(int), B.shape[0] - 1); x = np.minimum(((np.arange(W) + .5) * B.shape[1] / W).astype(int), B.shape[1] - 1)
    B = B[y][:, x]; m = np.zeros((H, W), bool)            # vizinho mais proximo: nao mistura cor
    m[:, 1:] |= np.abs(np.diff(B, axis=1)).max(2) > limiar; m[1:] |= np.abs(np.diff(B, axis=0)).max(2) > limiar
    fr = float(m.mean())
    for _ in range(W // 1500): m[:, :-1] |= m[:, 1:]; m[:-1] |= m[1:]
    A[m] = cor; _gravar(A, saida); return round(fr, 4)


def tabela(R):
    o = [f"{'regiao':18s} {'dB por oitava, fino -> grosso':34s} {'contraste':>9s}  cor (render-foto)"]
    for n, r in R.items(): o.append(f"{n:18s} {' '.join(f'{v:+6.1f}' for v in r['db']):34s} {r['contraste']:8.2f}x  {r['cor']}  {r['diz']}")
    return "\n".join(o)


if __name__ == "__main__" and "bpy" not in sys.modules:
    a = sys.argv[1:]; folha = None
    if "--folha" in a: i = a.index("--folha"); folha = a[i + 1]; del a[i:i + 2]
    if len(a) == 4 and a[2] == "--contorno": print("contorno em", contorno_na_foto(a[0], a[1], a[3]), "do quadro"); sys.exit()
    if len(a) < 3: sys.exit(__doc__ or "uso: comparar_foto.py foto render nome=x0,y0,x1,y1 ... [--folha saida.png]")
    print(tabela(comparar_foto(a[0], a[1], {k: tuple(float(v) for v in c.split(",")) for k, c in (r.split("=") for r in a[2:])}, folha)))
