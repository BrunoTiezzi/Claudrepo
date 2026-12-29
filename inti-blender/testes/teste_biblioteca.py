# inti-blender / testes / teste_biblioteca.py
# Biblioteca de objetos prontos, SEM internet: um acervo falso, montado aqui.
#   blender -b --factory-startup -P teste_biblioteca.py      (ou python com bpy)
# Termina em TUDO OK.

import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile

import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.abspath(os.path.join(AQUI, "..", "skills", "inti-blender", "scripts"))
OUT = tempfile.mkdtemp(prefix="inti_biblio_")
tempfile.tempdir = OUT          # o cache da lista nao pode ser o da maquina
g = {"bpy": bpy}
exec(f"S = {SCRIPTS!r}; exec(open(S + '/carregar.py', encoding='utf-8').read()); carregar('tudo')", g)


def recusa(erro, trecho, fn, *a, **k):
    antes = set(bpy.data.objects.keys())
    try:
        fn(*a, **k)
    except erro as e:
        assert trecho in str(e), e
        assert set(bpy.data.objects.keys()) == antes, "recusou e deixou objeto para tras"
        return
    raise SystemExit(f"aceitou o que devia recusar: {a}")


# 0. todos os scripts dividem um namespace so: funcao com nome repetido quebra a outra
donos = {}
for f in glob.glob(os.path.join(SCRIPTS, "*.py")):
    for n in re.findall(r"^(?:def|class) (\w+)", open(f, encoding="utf-8").read(), re.M):
        assert n not in donos, f"{n} em {donos[n]} e {os.path.basename(f)}"
        donos[n] = os.path.basename(f)

# 1. busca: palavra inteira, dentro do nomeColado, plural, variacoes juntas
N = ["decor_wallClock_a01", "appliance_radio_old_a01", "stool_wood_b01", "stool_wood_b02", "furniture_highstool_a01",
     "handTool_wrench_adjustable_a01", "furniture_table_a01", "appliance_tvCabinet_a01"]
P = lambda *t: [r["nome"] for r in g["procurar"](*t, nomes=N)]  # noqa: E731
assert P("wall clock") == ["decor_wallClock_a01"] and P("tv") == ["appliance_tvCabinet_a01"] and P("unicorn") == []
assert P("stools") == ["stool_wood_b01", "furniture_highstool_a01"] and P("table")[0] == "furniture_table_a01"
assert g["procurar"]("stool", nomes=N)[0]["variacoes"] == ["stool_wood_b02"] and P("old radio") == ["appliance_radio_old_a01"]

# 2. respeita o acesso a internet desligado no Blender
if not bpy.app.online_access:
    recusa(RuntimeError, "terminal", g["_abrir"], "https://huggingface.co")

# 3. acervo falso: mesa com duas pecas, vidro declarado, vidro so no nome e encaixe de textura vazio
bpy.ops.wm.read_factory_settings(use_empty=True)
pac = os.path.join(OUT, "pacote", "simready_usd")
os.makedirs(pac)
for nome, z, mat in (("tampo", .7, "m_trans__glass__tampo"), ("tela", .3, "m_trans__glass__tela")):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(3, 2, z))
    o = bpy.context.object
    o.name, o.scale = nome, (1.2, .6, .1) if nome == "tampo" else (.2, .2, .6)
    m = bpy.data.materials.new(mat)
    m.use_nodes = True
    o.data.materials.append(m)
usd = os.path.join(pac, "sm_mesa.usda")
bpy.ops.wm.usd_export(filepath=usd)
bpy.utils.expose_bundled_modules()
from pxr import Gf, Sdf, Usd  # noqa: E402
palco = Usd.Stage.Open(usd)
for p in list(palco.Traverse()):
    if p.GetTypeName() == "Material":
        sh = palco.DefinePrim(p.GetPath().AppendChild("Vidro" if "tampo" in p.GetName() else "Comum"), "Shader")
        sh.CreateAttribute("info:mdl:sourceAsset", Sdf.ValueTypeNames.Asset).Set("./OmniGlass.mdl" if "tampo" in p.GetName() else "./OmniPBR.mdl")
palco.GetRootLayer().customLayerData = {"SimReady_Metadata": {"asset_extents": Gf.Vec3f(1.2, .6, .75)}}
palco.GetRootLayer().Save()
RAIZ = {"simready_usd/sm_mesa.usda": open(usd, "rb").read(), "simready_usd/source_assets/copia.png": b"copia", "simready_usd/x.mdl": b"mdl",
        "simready_usd/.thumbs/sm_mesa_thumbnail.png": b"\x89PNG", ".metadata/LICENSE.txt": b"CC BY 4.0",
        ".metadata/com.nvidia.simready.root_usds.json": json.dumps({"entries": ["simready_usd/sm_mesa.usda"]}).encode()}
pedidos, estraga = [], [False]


def falso(url):
    pedidos.append(url)
    if "/api/" in url:
        T = [{"type": "file", "path": f"mesa_a01/{k}", "size": len(v), "lfs": {"oid": hashlib.sha256(v).hexdigest()}} for k, v in RAIZ.items()]
        return io.BytesIO(json.dumps(T).encode())
    d = RAIZ[url.split("/mesa_a01/")[1]]
    return io.BytesIO(d[:-1] + b"#" if estraga[0] and url.endswith(".usda") else d)


g["_abrir"] = falso
R = g["folha"](OUT, ["mesa_a01"])
assert max(abs(a - b) for a, b in zip(R["itens"][0]["dim"], (1.2, .6, .75))) < 1e-4, R
assert "1,20 x 0,60 x 0,75 m" in open(R["folha"], encoding="utf-8").read()
recusa(FileNotFoundError, "nao esta baixado", g["importar_da_biblioteca"], OUT, "mesa_a01")      # ver a folha nao e baixar

# 4. baixar: so o que serve, soma conferida, limite, nome e caminho que tentam sair da pasta
estraga[0] = True
recusa(RuntimeError, "diferente", g["baixar"], OUT, "mesa_a01")
assert not os.path.exists(os.path.join(OUT, "mesa_a01", "origem.json")) and not glob.glob(OUT + "/mesa_a01/**/*.parcial", recursive=True)
estraga[0] = False
recusa(ValueError, "confirmar com a pessoa", g["baixar"], OUT, "mesa_a01", max_mb=.0001)
g["baixar"](OUT, "mesa_a01")
tem = sorted(os.path.relpath(f, OUT + "/mesa_a01") for f in glob.glob(OUT + "/mesa_a01/**/*", recursive=True) if os.path.isfile(f))
assert tem == ["origem.json", "simready_usd/sm_mesa.usda"], tem
assert os.path.exists(OUT + "/mesa_a01/.metadata/LICENSE.txt")
n = len(pedidos)
g["baixar"](OUT, "mesa_a01")
assert not any(u.endswith(".usda") for u in pedidos[n:]), "baixou de novo o que ja tinha"
for ruim in ("../fora", "/etc", "a/b", ""):
    recusa(ValueError, "nome invalido", g["baixar"], OUT, ruim)
recusa(RuntimeError, "fora da pasta", g["_gravar_arquivo"], "mesa_a01", {"rel": "../../x.usd", "bytes": 1, "sha": None}, OUT + "/mesa_a01")

# 5. importar: apoiado onde pedi, uma linha de evidencia, credito, duracao intacta, vidro so onde foi declarado
bpy.ops.wm.read_factory_settings(use_empty=True)
g["setup_cena"](segundos=4)
scn = bpy.context.scene
q = g["importar_da_biblioteca"](OUT, "mesa_a01", local=(1, -2, .5), rot_z=1.5708)
assert "tela" in q["apoio"].material_slots[0].material.name, q["apoio"].name
V = [m.matrix_world @ v.co for m in q["malhas"] for v in m.data.vertices]
mn, mx = ([f(v[i] for v in V) for i in range(3)] for f in (min, max))
assert abs(mn[2] - .5) < 1e-4 and abs((mn[0] + mx[0]) / 2 - 1) < 1e-3 and abs((mn[1] + mx[1]) / 2 + 2) < 1e-3, (mn, mx)
assert abs(mx[0] - mn[0] - .6) < 1e-3 and abs(q["dim"][0] - 1.2) < 1e-3, "o giro nao pegou"
assert not any("ficha" in a for a in q["avisos"]) and scn.frame_end - scn.frame_start + 1 == 96, q["relatorio"]
L = [x for x in g["tabela_evidencia"]() if "NVIDIA" in x[5]]
assert len(L) == 1 and L[0][3] == (1.2, .6, .75) and L[0][4] == "estimado", L
T = {re.sub(r"\.\d+$", "", s.material.name): s.material.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value for m in q["malhas"] for s in m.material_slots}
assert T == {"m_trans__glass__tampo": 1, "m_trans__glass__tela": 0}, T
assert "mesa_a01, NVIDIA SimReady Assets, CC BY 4.0, https://" in g["creditos"]()
recusa(ValueError, "ja existe", g["importar_da_biblioteca"], OUT, "mesa_a01")
g["importar_da_biblioteca"](OUT, "mesa_a01", local=(4, 0, 0), nome_na_cena="mesa_2")
assert g["creditos"]().count("mesa_a01,") == 1
g["tirar_snapshot"]()
q["objeto"].location.x += .3
assert "mesa_a01" in g["comparar_snapshot"]()["relatorio"]

# 6. no terminal: sem bpy, e uso errado explica o certo
r = subprocess.run([sys.executable if "python" in os.path.basename(sys.executable) else "python3", "-I", "-B", os.path.join(SCRIPTS, "biblioteca.py")], capture_output=True, text=True)
assert r.returncode == 1 and "procurar" in r.stderr, r
print("biblioteca: busca, folha, download conferido, importacao, vidro, credito")
print("TUDO OK", bpy.app.version_string)
