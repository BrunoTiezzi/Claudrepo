# inti-blender / biblioteca.py
# Objetos prontos da NVIDIA SimReady (CC BY 4.0, uso comercial com credito):
# procurar, mostrar a quem decide, baixar SO o escolhido e importar com medida,
# origem e credito gravados.
#
# Procurar e baixar rodam FORA do Blender (nao travam a janela, e o Blender vem
# com o acesso a internet desligado). Termos em ingles:
#   python3 biblioteca.py procurar radio "wall clock"
#   python3 biblioteca.py folha /projeto/biblioteca nome1 nome2      -> folha.html
#   python3 biblioteca.py baixar /projeto/biblioteca nome1
# Importar roda DENTRO do Blender, sem internet:
#   carregar('final'); print(importar_da_biblioteca('/projeto/biblioteca', 'nome1', local=(1, 2, 0))['relatorio'])
#   print(creditos())
#
# So dados: .usd, imagem e licenca. O pacote nao traz script e nada e executado.

import base64
import hashlib
import html
import json
import os
import re
import ssl
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

_NO_TERMINAL = __name__ == "__main__" and os.path.basename(sys.argv[0]) == "biblioteca.py"
if _NO_TERMINAL:
    bpy = None
else:
    import bpy

HF = "https://huggingface.co"
ACERVO = "nvidia/simready-assets"
LICENCA_BIB = "CC BY 4.0"
_SERVE = (".usd", ".usda", ".usdc", ".png", ".jpg", ".jpeg", ".exr", ".hdr")
_NOME_OK = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]*")


# ---------------------------------------------------------------- internet
def _abrir(url):
    if bpy is not None and not getattr(bpy.app, "online_access", True):
        raise RuntimeError("o Blender esta com o acesso a internet desligado: rodar esta parte no terminal "
                           "(python3 biblioteca.py ...), ou a pessoa liga em Preferences > System > Network")
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        return urllib.request.urlopen(pedido, timeout=60)
    except urllib.error.URLError as e:
        if not isinstance(e.reason, ssl.SSLCertVerificationError):
            raise
        try:                       # Python do Mac sem certificados: usar os do certifi, nunca desligar a conferencia
            import certifi
        except ImportError:
            raise RuntimeError("este Python nao tem certificados: usar o que vem dentro do Blender "
                               "(Blender.app/Contents/Resources/<versao>/python/bin)") from e
        return urllib.request.urlopen(pedido, timeout=60, context=ssl.create_default_context(cafile=certifi.where()))


def _baixa_url(nome, rel):
    return f"{HF}/datasets/{ACERVO}/resolve/main/{nome}/{urllib.parse.quote(rel)}"


def _nomes_do_acervo():
    """Nomes do acervo; guarda por 7 dias na pasta temporaria."""
    cache = os.path.join(tempfile.gettempdir(), "inti_simready.json")
    velho = None
    if os.path.exists(cache):
        try:
            with open(cache, encoding="utf-8") as f:
                velho = [n for n in json.load(f) if _NOME_OK.fullmatch(n)]
        except (ValueError, TypeError, OSError):
            velho = None
        if velho and time.time() - os.path.getmtime(cache) < 7 * 86400:
            return velho
    url, nomes = f"{HF}/api/datasets/{ACERVO}/tree/main?limit=1000", []
    try:
        while url:
            with _abrir(url) as r:
                nomes += [t["path"] for t in json.load(r) if t["type"] == "directory" and _NOME_OK.fullmatch(t["path"])]
                m = re.search(r'<([^>]+)>; rel="next"', r.headers.get("Link") or "")
            url = m.group(1) if m and m.group(1).startswith(HF + "/") else None
    except (urllib.error.URLError, OSError):
        if velho:
            return velho
        raise
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(nomes, f)
    return nomes


def _palavras(nome):
    return [p.lower() for p in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", nome)]


def procurar(*termos, n=12, nomes=None):
    """[{'nome', 'variacoes', 'pontos'}], do melhor para o pior. Termo com mais de
    uma palavra pede todas. Variacoes do mesmo objeto (_a01, _b02) vem juntas."""
    grupos = {}
    for nome in (_nomes_do_acervo() if nomes is None else nomes):
        P, melhor = _palavras(nome), 0
        for t in termos:
            soma, W = 0, _palavras(t.lower())
            for w in W:
                w = w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
                v = max((3 if p in (w, w + "s") else 1 if len(w) > 3 and w in p else 0) for p in P) if P else 0
                if not v:
                    break
                soma += v
            else:
                melhor = max(melhor, soma / len(W) if W else 0)
        if melhor:
            grupos.setdefault((re.sub(r"_[a-z]?\d+$", "", nome)), []).append((melhor, nome))
    R = [{"nome": min(x[1] for x in v), "variacoes": sorted(x[1] for x in v)[1:], "pontos": round(max(v)[0], 2)} for v in grupos.values()]
    return sorted(R, key=lambda r: (-r["pontos"], len(r["nome"]), r["nome"]))[:n]


def _arquivos(nome):
    """(principal, [arquivos que o Blender usa], miniatura). Sem as copias de source_assets."""
    if not _NOME_OK.fullmatch(nome):
        raise ValueError(f"nome invalido: {nome!r}")
    try:
        with _abrir(f"{HF}/api/datasets/{ACERVO}/tree/main/{nome}?recursive=true&limit=1000") as r:
            T = [t for t in json.load(r) if t["type"] == "file"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ValueError(f"'{nome}' nao existe no acervo: procurar() antes") from e
        raise
    F = [{"rel": t["path"][len(nome) + 1:], "mb": t["size"] / 1e6, "bytes": t["size"], "sha": (t.get("lfs") or {}).get("oid")} for t in T]
    por = {f["rel"]: f for f in F}
    with _abrir(_baixa_url(nome, ".metadata/com.nvidia.simready.root_usds.json")) as r:
        principal = json.load(r)["entries"][0]
    if principal not in por:
        raise RuntimeError(f"{nome}: o arquivo principal {principal} nao esta no pacote")
    usa = [f for f in F if f["rel"].endswith("LICENSE.txt")
           or (f["rel"].lower().endswith(_SERVE) and "source_assets/" not in f["rel"] and ".thumbs/" not in f["rel"])]
    mini = sorted((f for f in F if ".thumbs/" in f["rel"]), key=lambda f: ("_thumbnail" not in f["rel"], len(f["rel"])))
    return por[principal], usa, (mini[0] if mini else None)


def _gravar_arquivo(nome, f, raiz):
    """Baixa um arquivo, confere tamanho e soma, e so entao poe no lugar."""
    destino = os.path.normpath(os.path.join(raiz, f["rel"]))
    if not destino.startswith(os.path.normpath(raiz) + os.sep):
        raise RuntimeError(f"caminho fora da pasta: {f['rel']}")
    if os.path.exists(destino) and os.path.getsize(destino) == f["bytes"]:
        return destino
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    parcial, soma, n = destino + ".parcial", hashlib.sha256(), 0
    with _abrir(_baixa_url(nome, f["rel"])) as r, open(parcial, "wb") as s:
        for bloco in iter(lambda: r.read(1 << 20), b""):
            s.write(bloco)
            soma.update(bloco)
            n += len(bloco)
    if n != f["bytes"] or (f["sha"] and soma.hexdigest() != f["sha"]):
        os.remove(parcial)
        raise RuntimeError(f"{f['rel']}: chegou incompleto ou diferente. Rodar de novo")
    os.replace(parcial, destino)
    return destino


def _pasta_do(pasta, nome):
    if not _NOME_OK.fullmatch(nome):
        raise ValueError(f"nome invalido: {nome!r}")
    return os.path.join(os.path.abspath(os.path.expanduser(pasta)), nome)


def folha(pasta, nomes):
    """Miniatura, medida e tamanho do download de cada candidato, em
    <pasta>/folha.html (e os PNG em <pasta>/_miniaturas). Baixa ~1 MB por item."""
    minis, R = os.path.join(os.path.abspath(os.path.expanduser(pasta)), "_miniaturas"), []
    for nome in nomes:
        principal, usa, mini = _arquivos(nome)
        dim = dimensoes_da_ficha(_gravar_arquivo(nome, principal, os.path.join(minis, "_fichas", nome)))
        png = None
        if mini:
            png = os.path.join(minis, nome + ".png")
            os.replace(_gravar_arquivo(nome, mini, os.path.join(minis, "_fichas", nome)), png)
        R.append({"nome": nome, "mb": round(sum(f["mb"] for f in usa), 1), "dim": dim, "miniatura": png})
    corpo = ""
    for r in R:
        img = ""
        if r["miniatura"]:
            with open(r["miniatura"], "rb") as f:
                img = f'<img src="data:image/png;base64,{base64.b64encode(f.read()).decode()}">'
        d = " x ".join(f"{v:.2f}".replace(".", ",") for v in r["dim"]) + " m" if r["dim"] else "medida so depois de baixar"
        corpo += f"<figure>{img}<figcaption><b>{html.escape(r['nome'])}</b><br>{d}<br>{str(r['mb']).replace('.', ',')} MB</figcaption></figure>"
    saida = os.path.join(os.path.dirname(minis), "folha.html")
    with open(saida, "w", encoding="utf-8") as f:
        f.write("<!doctype html><html lang=pt-BR><meta charset=utf-8><title>Candidatos</title><style>body{background:#222;color:#eee;font:14px sans-serif;display:grid;"
                "grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px;margin:16px}figure{margin:0}img{width:100%}"
                f"</style>{corpo}<p>NVIDIA SimReady Assets, {LICENCA_BIB}</p></html>")
    return {"folha": saida, "itens": R}


def baixar(pasta, nome, max_mb=150):
    """Baixa um item ESCOLHIDO pela pessoa. Acima de max_mb recusa: dizer o
    tamanho a ela e repetir com o limite maior. Parou no meio: rodar de novo."""
    principal, usa, _ = _arquivos(nome)
    mb = sum(f["mb"] for f in usa)
    if mb > max_mb:
        raise ValueError(f"{nome} tem {mb:.0f} MB, acima do limite de {max_mb}: confirmar com a pessoa e passar max_mb={int(mb) + 1}")
    raiz = _pasta_do(pasta, nome)
    for f in usa:
        _gravar_arquivo(nome, f, raiz)
    with open(os.path.join(raiz, "origem.json"), "w", encoding="utf-8") as s:
        json.dump({"nome": nome, "principal": principal["rel"], "licenca": LICENCA_BIB, "autor": "NVIDIA",
                   "origem": f"{HF}/datasets/{ACERVO}/tree/main/{nome}", "baixado": time.strftime("%Y-%m-%d")}, s, indent=1)
    return {"nome": nome, "mb": round(mb, 1), "principal": os.path.join(raiz, principal["rel"])}


# ----------------------------------------------------------------- medidas
def _pxr_ou_nada():
    if bpy is not None and hasattr(bpy.utils, "expose_bundled_modules"):
        bpy.utils.expose_bundled_modules()
    try:
        from pxr import Sdf
        return Sdf
    except ImportError:
        return None


def dimensoes_da_ficha(usd):
    """(x, y, z) em metros que o autor declara, ou None. No terminal so le os
    arquivos de texto; dentro do Blender le todos."""
    with open(usd, "rb") as f:
        m = re.search(rb"asset_extents = \(([^)]+)\)", f.read())
    if m:
        return tuple(float(v) for v in m.group(1).split(b","))
    Sdf = _pxr_ou_nada()
    camada = Sdf.Layer.FindOrOpen(usd) if Sdf else None
    v = (camada.customLayerData.get("SimReady_Metadata") or {}).get("asset_extents") if camada else None
    return tuple(float(x) for x in v) if v else None


# ------------------------------------------------------- dentro do Blender
def _vidros_declarados(usd):
    """Materiais que o autor fez com o vidro da NVIDIA (OmniGlass). O nome engana:
    tela de TV se chama 'glass' e e opaca de proposito."""
    if not _pxr_ou_nada():
        return set()
    from pxr import Usd
    V, palco = set(), Usd.Stage.Open(usd)
    for p in Usd.PrimRange.Stage(palco, Usd.TraverseInstanceProxies()):
        a = p.GetAttribute("info:mdl:sourceAsset")
        v = a.Get() if a else None
        if v and "OmniGlass" in v.path:
            V.add(p.GetParent().GetName())
    return V


def importar_da_biblioteca(pasta, nome, local=(0, 0, 0), rot_z=0.0, nome_na_cena=None):
    """Importa um item ja baixado, preso a um Empty com o nome dele (mover e
    girar o Empty; nao escalar). `local` e onde a base apoia. A medida entra
    como 'estimado': e a do modelo da NVIDIA, nao a do objeto do set."""
    from mathutils import Vector
    raiz, na_cena = _pasta_do(pasta, nome), nome_na_cena or nome
    if na_cena in bpy.data.objects:
        raise ValueError(f"'{na_cena}' ja existe: duplicar na cena, mover o que esta la, ou passar nome_na_cena")
    if not os.path.exists(os.path.join(raiz, "origem.json")):
        raise FileNotFoundError(f"{nome} nao esta baixado em {pasta} (ou parou no meio): rodar baixar() antes")
    with open(os.path.join(raiz, "origem.json"), encoding="utf-8") as f:
        ori = json.load(f)
    usd, antes = os.path.join(raiz, ori["principal"]), set(bpy.data.objects)
    # sem instancia: cada peca vira objeto de verdade. Sem mexer na duracao da cena
    bpy.ops.wm.usd_import(filepath=usd, support_scene_instancing=False, set_frame_range=False, import_cameras=False, import_lights=False)
    novos = [o for o in bpy.data.objects if o not in antes]
    malhas = [o for o in novos if o.type == "MESH"]
    if not malhas:
        for o in novos:
            bpy.data.objects.remove(o, do_unlink=True)
        raise RuntimeError(f"{nome}: nenhuma malha veio do arquivo")
    col = bpy.data.collections.get("BIBLIOTECA")
    if col is None:
        col = bpy.data.collections.new("BIBLIOTECA")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    base = bpy.data.objects.new(na_cena, None)
    for o in novos:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    col.objects.link(base)
    bpy.context.view_layer.update()
    P = [o.matrix_world @ Vector(c) for o in malhas for c in o.bound_box]
    mn, mx = ([f(p[i] for p in P) for i in range(3)] for f in (min, max))
    dim = tuple(b - a for a, b in zip(mn, mx))
    apoio = min(malhas, key=lambda o: min((o.matrix_world @ Vector(c)).z for c in o.bound_box))
    base.empty_display_size = max(dim) / 4
    base.location = ((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2])
    bpy.context.view_layer.update()
    inv = base.matrix_world.inverted()
    for o in novos:
        if o.parent is None:
            o.parent, o.matrix_parent_inverse = base, inv
    base.location, base.rotation_euler.z = local, rot_z
    credito = f"{nome}, NVIDIA SimReady Assets, {LICENCA_BIB}, {ori['origem']}"
    evidencia(base, "estimado", f"modelo {nome} da NVIDIA SimReady")  # noqa: F821  (paleta.py)
    base["credito"], base["dim_m"] = credito, dim
    bpy.context.view_layer.update()

    ficha, faces, avisos = dimensoes_da_ficha(usd), sum(len(o.data.polygons) for o in malhas), []
    if ficha and any(abs(a - b) > max(.02 * b, .002) for a, b in zip(dim, ficha)):
        avisos.append("tamanho diferente da ficha: " + " x ".join(f"{v:.3f}" for v in ficha) + " m")
    if max(dim) > 20 or max(dim) < .003:
        avisos.append("tamanho estranho para um objeto: conferir a unidade")
    if faces > 150000:
        avisos.append(f"pesado ({faces} faces): cuidado ao repetir em quantidade ou levar para tempo real")
    mats = {s.material for o in malhas for s in o.material_slots if s.material}
    for m in mats:      # encaixe de textura que ja vem vazio do acervo: sairia preto
        for n in [n for n in (m.node_tree.nodes if m.node_tree else ()) if n.type == "TEX_IMAGE" and n.image is None]:
            m.node_tree.nodes.remove(n)
    sem = sorted(m.name for m in mats if m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and not n.image.size[0])
    if sem:
        avisos.append("textura que nao abriu em: " + ", ".join(sem))
    vidros, V = [], _vidros_declarados(usd)
    for m in mats:      # o 4.x traz vidro como transparencia falsa, sem refracao nem cor
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None
        if b and re.sub(r"\.\d{3}$", "", m.name) in V:
            b.inputs["Transmission Weight"].default_value = b.inputs["Alpha"].default_value = 1
            vidros.append(m.name)
    if vidros:
        avisos.append("vidro ou plastico transparente, conferir no render: " + ", ".join(sorted(vidros)))
    rel = [f"{na_cena}: {dim[0]:.2f} x {dim[1]:.2f} x {dim[2]:.2f} m, {len(malhas)} pecas, {faces} faces, medida estimada"]
    return {"objeto": base, "malhas": malhas, "apoio": apoio, "dim": dim, "faces": faces, "avisos": avisos,
            "relatorio": "\n".join(rel + ["  AVISO " + a for a in avisos])}


def creditos(caminho=None):
    """Creditos dos itens de biblioteca que estao na cena, prontos para colar. CC BY pede dizer se foi alterado."""
    C = sorted({o["credito"] for o in bpy.context.scene.objects if o.get("credito")})
    t = "\n".join(["Objetos 3D (adaptados):"] + ["- " + c for c in C]) if C else "nenhum item de biblioteca na cena"
    if caminho:
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(t + "\n")
    return t


def _terminal(a):
    if len(a) >= 2 and a[0] == "procurar":
        R = procurar(*a[1:], n=20)
        return "\n".join(f"{r['nome']}" + (f"   (+{len(r['variacoes'])}: {', '.join(r['variacoes'][:4])})" if r["variacoes"] else "") for r in R) or "nada parecido no acervo"
    if len(a) >= 3 and a[0] == "folha":
        r = folha(a[1], a[2:])
        return "\n".join(f"{i['nome']}: {i['mb']} MB, " + (" x ".join(f"{v:.2f}" for v in i["dim"]) + " m" if i["dim"] else "medida so no Blender") for i in r["itens"]) + "\n" + r["folha"]
    if len(a) in (3, 4) and a[0] == "baixar":
        r = baixar(a[1], a[2], *(float(x) for x in a[3:]))
        return f"{r['nome']}: {r['mb']} MB em {r['principal']}"
    raise SystemExit('uso: procurar "termo" ... | folha <pasta> <nome> ... | baixar <pasta> <nome> [max_mb]')


if _NO_TERMINAL:
    try:
        print(_terminal(sys.argv[1:]))
    except (ValueError, RuntimeError, OSError) as e:
        raise SystemExit(f"ERRO: {e}")
