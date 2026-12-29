# inti-blender / paleta.py
# Sistema de cores ID. Cada objeto blocado recebe um HEX unico dentro da faixa
# da sua categoria. O HEX e contrato: no PNG do PASS_ID ele sai byte a byte
# (passes.py trava o render; verificar.py PROVA, frame a frame).
# Cada objeto carrega tambem a sua EVIDENCIA: medido, estimado ou chutado.
#
# Carregado por carregar.py junto com blocar.py.

import bpy

# Faixas semanticas. Ordem = ordem de atribuicao dentro da categoria.
# Cores escolhidas com distancia perceptual entre si dentro da faixa,
# e distancia maxima ENTRE faixas (leitura de categoria de bate-olho).
PALETA = {
    "hero":        ["#00FF00", "#00CC44", "#66FF00", "#00FF99"],
    "personagem":  ["#FF0000", "#FF00AA", "#CC0044", "#FF4400", "#AA00FF"],
    "prop":        ["#0066FF", "#00FFFF", "#0000CC", "#4488FF", "#00AACC"],
    "arquitetura": ["#FFAA00", "#FFFF00", "#CC8800", "#FFD966"],
    "neutro":      ["#404040", "#808080", "#B0B0B0"],
    # croma real (tela/plate a substituir) NUNCA na faixa verde:
    "croma":       ["#FF66FF", "#FF99CC"],
}


def hex_para_bytes(hx):
    """'#FFAA00' -> (255, 170, 0)."""
    hx = hx.lstrip("#")
    return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))


def _srgb_para_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_para_rgba(hx):
    """'#FFAA00' -> RGBA LINEAR para object.color.

    O Workbench trata object.color como cor linear de cena e o view transform
    Standard aplica a curva sRGB na saida. Gravar o byte/255 direto so da
    certo para 00 e FF: '#FFAA00' renderiza '#FFD500', '#404040' renderiza
    '#898989' (medido no Blender 4.4 e no 5.3). Por isso a conversao
    sRGB -> linear aqui: e ela que faz o byte renderizado ser o do HEX.
    Nao usar em material nodes.
    """
    r, g, b = (_srgb_para_linear(v / 255.0) for v in hex_para_bytes(hx))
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
    (fundir props em grupos, rebaixar para 'neutro'). Neutro nao entra na
    legenda, entao repete a vontade."""
    if categoria not in PALETA:
        raise ValueError(
            f"Categoria '{categoria}' nao existe. Use: {', '.join(PALETA)}"
        )
    usados = _hexes_em_uso()
    for hx in PALETA[categoria]:
        if hx not in usados:
            return hx
    if categoria == "neutro":
        return PALETA["neutro"][sum(o.get("categoria") == "neutro" for o in bpy.data.objects) % 3]
    raise RuntimeError(
        f"Faixa '{categoria}' esgotada ({len(PALETA[categoria])} IDs). "
        "Fundir objetos num volume so, ou passar os secundarios para 'neutro', "
        "que repete sem limite. Cena sem PASS_ID: categoria=None, sem cor."
    )


EVIDENCIAS = ("medido", "estimado", "chutado")


def _validar_evidencia(nivel, fonte):
    if nivel not in EVIDENCIAS:
        raise ValueError(f"evidencia deve ser uma de {EVIDENCIAS}")
    if nivel == "medido" and not str(fonte).strip():
        raise ValueError(
            "'medido' exige fonte (ex.: 'ficha tecnica', 'planta do cliente', "
            "'ref: porta 2,10 m'). Sem fonte, e 'estimado'."
        )


def evidencia(obj, nivel="estimado", fonte="", tol_m=None):
    """Grava no objeto COMO se sabe o tamanho e a posicao dele.

    medido   - veio de uma fonte: ficha tecnica, planta, trena, ou da
               referencia resolvida com regua conhecida (camera_de_ref.py).
               Exige `fonte`. 'Parece certo' nao e medido.
    estimado - tamanho tipico da categoria, ou lido de uma imagem sem regua.
    chutado  - inventado: nada mostra (fora de quadro, atras de algo, o
               roteiro nao diz).
    tol_m: erro que voce assina, em metros (0.02 = +-2 cm).
    """
    _validar_evidencia(nivel, fonte)
    obj["evidencia"] = nivel
    obj["fonte"] = str(fonte)
    if tol_m is None:
        if "tol_m" in obj.keys():
            del obj["tol_m"]
    else:
        obj["tol_m"] = float(tol_m)
    return nivel


def registrar(obj, categoria, ref_slot=None, hex_fixo=None,
              evidencia_nivel="estimado", fonte="", tol_m=None):
    """Grava o contrato no objeto: cor, categoria, slot de referencia e
    evidencia.

    ref_slot: '@img1', '@img2'... (convencao INTI), ou None se o objeto
    nao tem sheet. hex_fixo forca um HEX especifico (ex.: manter o mesmo
    ID de um shot anterior da mesma cena — continuidade de contrato).
    evidencia_nivel/fonte/tol_m: ver evidencia(). O padrao e 'estimado':
    quem nao declara fonte nao mediu.
    """
    _validar_evidencia(evidencia_nivel, fonte)
    hx = hex_fixo or proximo_hex(categoria)
    if hex_fixo and categoria != "neutro" and hex_fixo in _hexes_em_uso():
        existente = next(
            (o.name for o in bpy.data.objects
             if o.get("hex") == hex_fixo and o is not obj), None
        )
        if existente:
            raise RuntimeError(f"HEX {hex_fixo} ja pertence a '{existente}'.")
    evidencia(obj, evidencia_nivel, fonte, tol_m)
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


def tabela_evidencia():
    """Linhas (nome, categoria, hex, dimensoes_m, evidencia, fonte, tol_m) de
    tudo que tem contrato ou evidencia e nao e neutro. Objeto antigo sem registro conta
    como 'estimado'."""
    ordem = {cat: i for i, cat in enumerate(PALETA)}
    linhas = []
    for obj in bpy.data.objects:
        if not {"hex", "evidencia"} & set(obj.keys()) or obj.get("categoria") == "neutro":
            continue
        d = obj.dimensions
        if "dim_m" in obj.keys():       # item de biblioteca: o Empty responde pelas pecas
            d = obj.matrix_world.to_scale() * type(d)(obj["dim_m"])
        linhas.append((
            obj.name, obj.get("categoria", "-"), obj.get("hex", "-"),
            (round(d.x, 2), round(d.y, 2), round(d.z, 2)),
            obj.get("evidencia", "estimado"),
            obj.get("fonte", "") or "(sem registro)",
            obj.get("tol_m"),
        ))
    linhas.sort(key=lambda l: (ordem.get(l[1], 99), l[2]))
    return linhas


def evidencia_md(caminho=None):
    """Tabela de evidencia em markdown — vai JUNTO do manifesto, para quem
    aprova. Nao e texto de prompt. Se `caminho` for dado, grava o arquivo."""
    linhas = tabela_evidencia()
    cont = {n: sum(1 for l in linhas if l[4] == n) for n in EVIDENCIAS}
    out = [
        "# Evidencia do blocking",
        "",
        f"{cont['medido']} medidos, {cont['estimado']} estimados, "
        f"{cont['chutado']} chutados.",
        "",
        "| Objeto | Categoria | HEX | Dimensoes (m) | Evidencia | Fonte | Tolerancia |",
        "|---|---|---|---|---|---|---|",
    ]
    for nome, cat, hx, dim, ev, fonte, tol in linhas:
        tol_txt = f"+-{tol * 100:.0f} cm" if tol is not None else "-"
        out.append(
            f"| {nome} | {cat} | `{hx}` | {dim[0]} x {dim[1]} x {dim[2]} | "
            f"{ev} | {fonte} | {tol_txt} |"
        )
    fracos = [l[0] for l in linhas
              if l[4] == "chutado" and l[1] in ("hero", "personagem")]
    if fracos:
        out += ["", "ATENCAO: hero/personagem chutado: " + ", ".join(fracos)
                + ". Medir antes de aprovar."]
    texto = "\n".join(out) + "\n"
    if caminho:
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(texto)
    return texto
