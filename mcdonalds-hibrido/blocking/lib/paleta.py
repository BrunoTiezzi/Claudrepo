# inti-blocking / paleta.py
# Sistema de cores ID. Cada objeto blocado recebe um HEX unico dentro da faixa
# da sua categoria. O HEX e contrato: precisa sobreviver ao render byte a byte
# (ver passes.py para as travas de render que garantem isso).
#
# Uso via MCP (execute_code): colar este modulo uma vez por sessao; as funcoes
# ficam disponiveis para blocar.py.

import bpy

# Faixas semanticas. Ordem = ordem de atribuicao dentro da categoria.
# Cores escolhidas com distancia perceptual entre si dentro da faixa,
# e distancia maxima ENTRE faixas (leitura de categoria de bate-olho).
PALETA = {
    "hero":        ["#00FF00", "#00CC44", "#66FF00", "#00FF99"],
    "personagem":  ["#FF0000", "#FF00AA", "#CC0044", "#FF4400", "#AA00FF", "#990033", "#CC3300", "#7A0026", "#FF3366", "#B30059"],
    "prop":        ["#0066FF", "#00FFFF", "#0000CC", "#4488FF", "#00AACC", "#3366CC", "#33CCCC", "#5555FF", "#0080B0", "#99BBFF", "#66CCFF"],
    "arquitetura": ["#FFAA00", "#FFFF00", "#CC8800", "#FFD966", "#E6CC00", "#B36B00"],
    "neutro":      ["#404040", "#808080", "#B0B0B0"],
    # croma real (tela/plate a substituir) NUNCA na faixa verde:
    "croma":       ["#FF66FF", "#FF99CC"],
}


def hex_para_rgba(hx):
    """'#00FF00' -> (0.0, 1.0, 0.0, 1.0) em valores lineares de display.

    object.color no Workbench Flat com view transform Standard devolve
    exatamente estes bytes no render. Nao usar em material nodes (esses
    passam por conversao de espaco de cor e o byte muda).
    """
    hx = hx.lstrip("#")
    # Blender 5.x trata object.color como linear e aplica a curva sRGB no
    # display: converter aqui para o byte renderizado bater com o HEX.
    def _lin(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (_lin(int(hx[i:i + 2], 16)) for i in (0, 2, 4))
    return (r, g, b, 1.0)


def _hexes_em_uso():
    return {
        obj["hex"]
        for obj in bpy.data.objects
        if "hex" in obj.keys()
    }


def proximo_hex(categoria):
    """Proximo HEX livre na faixa da categoria. Erro se a faixa esgotar —
    esgotamento e sinal de que a cena precisa de menos IDs, nao de mais cores
    (fundir props em grupos, rebaixar para 'neutro')."""
    if categoria not in PALETA:
        raise ValueError(
            f"Categoria '{categoria}' nao existe. Use: {', '.join(PALETA)}"
        )
    usados = _hexes_em_uso()
    for hx in PALETA[categoria]:
        if hx not in usados:
            return hx
    raise RuntimeError(
        f"Faixa '{categoria}' esgotada ({len(PALETA[categoria])} IDs). "
        "Funda objetos ou rebaixe secundarios para 'neutro'."
    )


def registrar(obj, categoria, ref_slot=None, hex_fixo=None):
    """Grava o contrato no objeto: cor, categoria e slot de referencia.

    ref_slot: '@img1', '@img2'... (convencao INTI), ou None se o objeto
    nao tem sheet. hex_fixo forca um HEX especifico (ex.: manter o mesmo
    ID de um shot anterior da mesma cena — continuidade de contrato).
    """
    hx = hex_fixo or proximo_hex(categoria)
    if hex_fixo and hex_fixo in _hexes_em_uso():
        existente = next(
            o.name for o in bpy.data.objects
            if o.get("hex") == hex_fixo and o is not obj
        )
        raise RuntimeError(f"HEX {hex_fixo} ja pertence a '{existente}'.")
    obj["hex"] = hx
    obj["categoria"] = categoria
    obj["ref_slot"] = ref_slot or ""
    obj.color = hex_para_rgba(hx)
    return hx


def legenda():
    """Lista (hex, nome, categoria, ref_slot) de tudo que tem contrato,
    ordenada por categoria na ordem da paleta. Base do manifesto."""
    ordem = {cat: i for i, cat in enumerate(PALETA)}
    linhas = [
        (obj["hex"], obj.name, obj["categoria"], obj.get("ref_slot", ""))
        for obj in bpy.data.objects
        if "hex" in obj.keys()
    ]
    linhas.sort(key=lambda l: (ordem.get(l[2], 99), l[0]))
    return linhas
