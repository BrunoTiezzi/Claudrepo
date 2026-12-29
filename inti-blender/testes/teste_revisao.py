# inti-blender / testes / teste_revisao.py
# Um caso para cada erro achado na revisao de uso real (v1.3.0): cada um
# falhava antes do conserto.
#   blender -b --factory-startup -P teste_revisao.py      (ou python com bpy)
# Termina em TUDO OK.

import io
import math
import os
import sys
import tempfile
from contextlib import redirect_stdout

import bpy
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.abspath(os.path.join(AQUI, "..", "skills", "inti-blender", "scripts"))
OUT = tempfile.mkdtemp(prefix="inti_revisao_")
LINHA = f"S = {SCRIPTS!r}; exec(open(S + '/carregar.py', encoding='utf-8').read())\n"
g = {"bpy": bpy}
exec(LINHA + "carregar('tudo')", g)
scn = None


def nova(res=(480, 270), **k):
    global scn
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    g["setup_cena"](resolucao=res, **k)
    g["chao"]()
    g["proxy_humano"]("REF_175", referencia=True, local=(6.5, 3, 0))


def recusa(fn, *a, **k):
    n = len(bpy.data.objects)
    try:
        fn(*a, **k)
    except (ValueError, RuntimeError) as e:
        assert len(bpy.data.objects) == n, "recusou e deixou objeto para tras"
        return str(e)
    raise SystemExit(f"aceitou o que devia recusar: {a} {k}")


def dessel():
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


# 1. cada chamada do MCP comeca com namespace novo: a linha de carga resolve, em qualquer area
for area, usa in (("blocking", "setup_cena(); chao(); proxy_humano('REF_175', referencia=True); assert conferir_setup() == []"),
                  ("referencia", "resolver; grade; contorno_na_foto; conferir_setup"),
                  ("final", "tremor; TREMOR_DADOS; antes_do_render; grupos_de_luz; vestir; preparar_final"),
                  ("liquidos", "encher; camera_macro; preparar_final"),
                  ("cenario", "predios; exportar_usd; malha_de_profundidade"),
                  ("animacao", "travar_pes; tremor")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    exec(LINHA + f"carregar({area!r})\n{usa}", {"bpy": bpy})
try:
    exec(LINHA + "carregar('nao_existe')", {"bpy": bpy})
    raise SystemExit("area inventada foi aceita")
except ValueError as e:
    assert "blocking" in str(e)
print("1 carga: seis areas prontas numa linha, em namespace novo")

# 2. camera animada movida sem keyframe: o relatorio avisa e a camera fica onde a pessoa pos
nova()
scn.frame_start, scn.frame_end = 1, 24
cam = g["add_camera_shot"](1, 35, (0, -6, 1.4))
cam.keyframe_insert("location", frame=1)
cam.location.y = -5
cam.keyframe_insert("location", frame=24)
scn.frame_set(1)
g["tirar_snapshot"]()
assert not g["comparar_snapshot"]()["mudou"]
cam.location = (2, -8, 2.2)
for _ in range(2):                                        # olhar duas vezes nao perde
    c = g["comparar_snapshot"]()
    assert c["mudou"] and "SEM KEYFRAME" in c["relatorio"], c["relatorio"]
    assert (cam.location - __import__("mathutils").Vector((2, -8, 2.2))).length < 1e-5, cam.location
cam.keyframe_insert("location", frame=1)
c = g["comparar_snapshot"]()
assert c["mudou"] and "SEM KEYFRAME" not in c["relatorio"], c["relatorio"]
print("2 camera movida sem keyframe: avisada e preservada")

# 3. salvar antes de comparar nao apaga o registro
nova()
carro, _ = g["caixa"]("carro", "hero", (4, 2, 1.5))
b = os.path.join(OUT, "a.blend")
g["salvar_com_copia"](b, "bloco pronto")
carro.location.x += 2
bpy.context.view_layer.update()
r = g["salvar_com_copia"](b)
assert r["copia"] and r["pendentes"], r
assert "carro" in g["comparar_snapshot"]()["alterados"]
g["tirar_snapshot"]("cedo demais")
assert not g["comparar_snapshot"]()["mudou"]
assert "carro" in g["comparar_snapshot"](g["ler_snapshot"](anterior=True))["alterados"], "o registro anterior sumiu"
print("3 salvar primeiro: a edicao continua no relatorio")

# 4. objeto da pessoa em modo de edicao: intacto, mesmo se o registro falha
for ev in ("estimado", "medido"):
    nova()
    bpy.ops.mesh.primitive_cube_add()
    m = bpy.context.active_object
    m.name = "mesa_da_pessoa"
    bpy.ops.object.mode_set(mode="EDIT")
    fs = [lambda: g["cilindro"]("pote", "hero", .05, .12, evidencia=ev), lambda: g["caixa"]("cx", "prop", (1, 1, 1), evidencia=ev),
          lambda: g["plano"]("pl", "arquitetura", 1, 1, evidencia=ev), lambda: g["proxy_humano"]("gente", evidencia=ev),
          lambda: g["proxy_humano"]("sentada", pose="sentado", evidencia=ev)]
    for f in fs:
        f() if ev == "estimado" else recusa(f)
    dessel()
    assert len(bpy.data.objects["mesa_da_pessoa"].data.vertices) == 8, "mexeu no objeto da pessoa"
    assert ("pote" in bpy.data.objects) == (ev == "estimado")
print("4 modo de edicao: o objeto da pessoa fica como estava")

# 5. sem hero, a personagem tem de ficar em quadro; com hero, sair vira aviso
nova()
g["setup_cena"](resolucao=(480, 270), segundos=1)
g["proxy_humano"]("mulher")
g["caixa"]("mesa", "prop", (1, 1, .8), (3, 0, 0))
cam = g["add_camera_shot"](1, 35, (0, -4, 1.2))
cam.keyframe_insert("location", frame=1)
cam.location.x = 4
cam.keyframe_insert("location", frame=24)
r = g["gate_shot"](1, OUT)
assert not r["ok"] and "mulher" in r["relatorio"], r["relatorio"]
assert g["gate_shot"](1, OUT, exigir=[])["ok"]
bpy.data.objects["mesa"].location.x = 2
g["registrar"](bpy.data.objects["mesa"], "hero")
cam.data.lens = 14
g["caixa"]("dado", "prop", (.05, .05, .05), (2, -.6, .8))
r = g["gate_shot"](1, OUT)
assert r["ok"] and "AVISO" in r["relatorio"] and "mulher" in r["relatorio"], r["relatorio"]
assert "Pequeno demais" in r["relatorio"] and "dado (" in r["relatorio"], r["relatorio"]
print("5 gate: personagem fora reprova sem hero, avisa com hero; objeto miudo e citado")

# 6. rodar de novo: camera atualiza no lugar, bloco repetido e recusado, camera animada nao e atropelada
nova()
a = g["add_camera_shot"](1, 35, (1, -4, 1.7), (85, 0, 10))
n = len(bpy.data.objects)
bm = g["add_camera_shot"](1, 85)
assert bm is a and a.data.lens == 85 and len(bpy.data.objects) == n
assert abs(a.location.x - 1) < 1e-6 and abs(math.degrees(a.rotation_euler.z) - 10) < 1e-4, "mudar a lente moveu a camera"
a.keyframe_insert("location", frame=1)
assert "anima" in recusa(g["add_camera_shot"], 1, 50, (0, 0, 0))
g["add_camera_shot"](1, 50)
assert a.data.lens == 50
g["caixa"]("mesa", "prop", (1, 1, 1))
for f in (lambda: g["caixa"]("mesa", "prop", (2, 1, 1)), lambda: g["cilindro"]("mesa", "prop", 1, 1), lambda: g["plano"]("mesa", "arquitetura", 1, 1),
          lambda: g["proxy_humano"]("mesa"), g["chao"]):
    assert "ja existe" in recusa(f)
copo = [(0, .007), (.015, .0075), (.02, .024), (.026, .062)]
scn.frame_start, scn.frame_end = 1, 48
g["torno"]("XICARA", copo + [(.028, .062), (.017, 0), (0, 0)])
E = g["encher"]("CAFE", copo, (0, 0, .15), .0023, 8, 1.5)
g["bolhas"]("BOLHAS", copo, E["nivel"], n=5)
g["vapor"]("VAPOR", (0, 0, .062), .026)
n = len(bpy.data.objects)
for f in (lambda: g["torno"]("XICARA", copo), lambda: g["encher"]("CAFE", copo, (0, 0, .15), .0023, 8, 1.5),
          lambda: g["bolhas"]("BOLHAS", copo, .03, n=5), lambda: g["vapor"]("VAPOR", (0, 0, .062), .026)):
    assert "ja existe" in recusa(f)
assert g["apagar_liquido"]("CAFE") == 2 and g["apagar_liquido"]("BOLHAS") == 5 and "mesa" in bpy.data.objects
E = g["encher"]("CAFE", copo, (0, 0, .15), .0023, 8, 1.5)
g["bolhas"]("BOLHAS", copo, E["nivel"], n=5)
assert len(bpy.data.objects) == n
assert g["apagar_liquido"]("mesa") == 0 and "mesa" in bpy.data.objects
print("6 rodar de novo: nada dobra")

# 7. ler pixel de foto sem Pillow
sem_pil = sys.modules.get("PIL", "x")
sys.modules["PIL"] = None
try:
    foto = os.path.join(OUT, "foto.png")
    im = np.full((270, 480, 3), .2, np.float32)
    im[100:110, 200:210] = (1, 0, 0)
    g["_gravar"](im, foto)
    r = g["grade"](foto, os.path.join(OUT, "grade.png"))
    assert r["original"] == (480, 270)
    G = g["_ler"](r["saida"])
    x = int(205 * G.shape[1] / 480)
    y = int(105 * G.shape[0] / 270)
    assert G[y - 4:y + 4, x - 4:x + 4, 0].max() > .9, "a imagem mudou de lugar"
    assert (G[..., 0] > .55).sum() > 1000 and (G[..., 2] > .55).sum() > 1000, "grade nao apareceu"
    z = g["zoom"](foto, os.path.join(OUT, "zoom.jpg"), 180, 80, 60, 40)
    Z = g["_ler"](z["saida"])
    e = Z.shape[1] / 60
    v = (Z[..., 0] > .8) & (Z[..., 1] < .3)
    yy, xx = np.nonzero(v)
    assert abs(xx.min() / e + 180 - 200) < .7 and abs(xx.max() / e + 180 - 210) < .7, (xx.min() / e, xx.max() / e)
finally:
    if sem_pil == "x":
        del sys.modules["PIL"]
    else:
        sys.modules["PIL"] = sem_pil
print("7 grade e zoom rodam dentro do Blender, sem instalar nada")

# 8. sala comum: neutro repete, e fora do blocking ninguem precisa de cor
nova()
for i in range(5):
    g["caixa"](f"movel{i}", "prop", (.5, .5, .5), (i, 0, 0))
assert "neutro" in recusa(g["caixa"], "movel5", "prop", (1, 1, 1))
for i in range(6):
    g["caixa"](f"fundo{i}", "neutro", (.5, .5, .5), (i, 2, 0))
assert g["conferir_setup"]() == [], g["conferir_setup"]()
o, hx = g["caixa"]("sofa", None, (2, .9, .8), (0, 4, 0), evidencia="medido", fonte="ficha")
assert hx is None and "hex" not in o.keys() and "| sofa |" in g["evidencia_md"]()
g["add_camera_shot"](1, 24, (2, -5, 1.6))
bpy.data.objects.remove(o)
assert g["verificar_id"](g["render_still"](1, OUT, 1)[1])["ok"]
print("8 cores: neutro repete sem reprovar, objeto sem cor entra na evidencia")

# 9. a tabela de enquadramento bate com a camera
nova()
cam = g["add_camera_shot"](1, 35, (0, -4.8, .95))
bpy.context.view_layer.update()
fr = [v * (4.8 / -v.z) for v in cam.data.view_frame(scene=scn)]
assert abs((max(v.y for v in fr) - min(v.y for v in fr)) - 1.92) < .01
print("9 enquadramento: 35 mm a 4,8 m mostra 1,92 m")

# 10. luz, material, mundo e camera em quaternion entram no registro
nova()
ld = bpy.data.lights.new("Sol", "AREA")
lz = bpy.data.objects.new("Sol", ld)
scn.collection.objects.link(lz)
mt = bpy.data.materials.new("madeira")
mt.use_nodes = True
o, _ = g["caixa"]("mesa", "prop", (1, 1, 1))
o.data.materials.append(mt)
w = bpy.data.worlds.new("W")
scn.world = w
cam = g["add_camera_shot"](1)
cam.rotation_mode = "QUATERNION"
bpy.context.view_layer.update()


def muda(txt, fn):
    s = g["tirar_snapshot"]()
    assert not g["comparar_snapshot"]()["mudou"], (txt, g["comparar_snapshot"]()["relatorio"])
    fn()
    bpy.context.view_layer.update()
    c = g["comparar_snapshot"]()
    assert c["mudou"] and txt in c["relatorio"], (txt, c["relatorio"])
    return s


muda("luz", lambda: setattr(ld, "energy", 500))
muda("luz", lambda: setattr(ld, "color", (1, 0, 0)))
P = mt.node_tree.nodes["Principled BSDF"]
muda("material 'madeira'", lambda: setattr(P.inputs["Roughness"], "default_value", .1))
muda("material 'madeira'", lambda: mt.node_tree.links.new(mt.node_tree.nodes.new("ShaderNodeTexNoise").outputs[1], P.inputs["Base Color"]))
muda("material", lambda: o.data.materials.append(bpy.data.materials.new("tinta")))
muda("mundo", lambda: setattr(w, "color", (1, 0, 0)))
muda("motor", lambda: setattr(scn.render, "engine", "CYCLES"))
s = muda("girado", lambda: setattr(cam, "rotation_quaternion", (.7, .7, .1, 0)))
g["restaurar"](s, ["CAM_S01"])
assert "CAM_S01" not in g["comparar_snapshot"](s)["alterados"], g["comparar_snapshot"](s)["relatorio"]
velho = g["tirar_snapshot"]()                              # registro da versao anterior: nao inventa mudanca
velho.pop("materiais"), velho.pop("versao"), velho["cena"].pop("motor"), velho["cena"].pop("mundo")
for d in velho["objetos"].values():
    for k in ("luz", "materiais", "modificadores", "modo_rot", "sem_keyframe"):
        d.pop(k, None)
c = g["comparar_snapshot"](velho)
assert not c["mudou"] and "registro antigo" in c["relatorio"], c["relatorio"]
print("10 registro: luz, material, mundo, motor e quaternion")

# 11. Shift+D nao passa com a mesma cor
nova()
o, _ = g["caixa"]("cadeira", "prop", (1, 1, 1))
c = o.copy()
scn.collection.objects.link(c)
assert any("cadeira.001" in p for p in g["conferir_setup"]())
g["registrar"](c, "prop")
assert g["conferir_setup"]() == [] and c["hex"] != o["hex"]
print("11 copia com a mesma cor: acusada")

# 12. os passes devolvem a configuracao, e o video comeca no inicio da cena
nova()
g["setup_cena"](resolucao=(480, 270))
g["caixa"]("a", "hero", (1, 1, 1))
g["add_camera_shot"](1)
outra = g["add_camera_shot"](2)
scn.camera = outra
scn.frame_start, scn.frame_end = 101, 104
scn.frame_set(102)
scn.render.engine = "CYCLES"
scn.view_settings.view_transform = "AgX"
scn.view_settings.look = next(i for i in ("AgX - Punchy", "None"))
scn.view_settings.exposure = .5
scn.render.dither_intensity = 1
scn.render.filepath = "/tmp/meu_"
im = scn.render.image_settings
im.file_format, im.color_depth = "OPEN_EXR", "32"
sh = scn.display.shading
ler = lambda: (scn.render.engine, scn.view_settings.view_transform, scn.view_settings.look, round(scn.view_settings.exposure, 3), scn.render.dither_intensity,  # noqa: E731
               scn.render.filepath, im.file_format, im.color_depth, im.color_mode, scn.frame_start, scn.frame_end, scn.frame_current, scn.camera.name,
               sh.light, sh.color_type, tuple(sh.background_color), sh.background_type, scn.display.render_aa, scn.render.use_compositing,
               scn.render.ffmpeg.codec, scn.render.ffmpeg.constant_rate_factor)
antes = ler()
g["render_still"](1, OUT)
assert ler() == antes, (antes, ler())
clay, idp = g["render_shot"](1, OUT)
assert ler() == antes, (antes, ler())
clip = bpy.data.movieclips.load(idp)
assert clip.frame_duration == 4, clip.frame_duration
print("12 passes: configuracao devolvida; video de 4 quadros a partir do 101")

# menores: hero principal, piso elevado, chanfro no modificador
nova()
g["caixa"]("z_principal", "hero", (1, 1, 1))
g["caixa"]("a_segundo", "hero", (1, 1, 1), (5, 0, 0))
g["add_camera_shot"](1)
assert g["dados_camera"](1)["hero"] == "z_principal"
base = lambda o: min((o.matrix_world @ v.co).z for v in o.data.vertices)  # noqa: E731
p, _ = g["proxy_humano"]("no_palco", local=(2, 0, 1))
assert abs(base(p) - 1) < 1e-4 and abs(p.dimensions.z - 1.75) < 1e-3
o, _ = g["caixa"]("tampo", "prop", (1, 1, .1), (0, 3, 0))
o.modifiers.new("Bevel", "BEVEL").width = .003
s = io.StringIO()
with redirect_stdout(s):
    assert g["marcar_arestas"](o) == 0
assert "AVISO" in s.getvalue() and "modificador" in s.getvalue()
assert any("modificador" in x for x in g["conferir_realismo"]([o]))
print("menores: hero certo, gente no palco, chanfro de modificador avisado")

# faltas: gente sentada, duracao, imagem final
nova()
s, _ = g["proxy_humano"]("cliente", pose="sentado", local=(1, 2, 0), altura=1.70, assento=.46)
co = np.array([(s.matrix_world @ v.co)[:] for v in s.data.vertices])
assert abs(co[:, 2].min()) < 1e-4 and 1.28 < co[:, 2].max() < 1.42, (co[:, 2].min(), co[:, 2].max())
assert co[:, 1].min() < 2 - .4 and co[:, 1].max() < 2.25, "sentada olha para -Y, com o joelho na frente"
assert s["categoria"] == "personagem" and s["pose"] == "sentado"
recusa(g["proxy_humano"], "x", pose="deitado")
g["setup_cena"](resolucao=(480, 270), segundos=5)
assert (scn.frame_start, scn.frame_end) == (1, 120)
cam = g["add_camera_shot"](1, 24, (1, -3, 1.4))
cam.keyframe_insert("location", frame=1)
cam.location.y = -2.6
cam.keyframe_insert("location", frame=60)
r = g["gate_shot"](1, OUT)
assert r["ok"] and "5.0 s" in r["relatorio"] and "f60" in r["relatorio"], r["relatorio"]
E = g["antes_do_render"](cam)
assert any(e[0] == "erro" and "Workbench" in e[2] for e in E) or scn.render.engine != "BLENDER_WORKBENCH", E
scn.render.engine = "BLENDER_WORKBENCH"
E = g["antes_do_render"](cam)
assert any(e[0] == "erro" and "Workbench" in e[2] for e in E) and any("dither" in e[2] for e in E), E
g["preparar_final"](32)
assert scn.render.engine == "CYCLES" and scn.render.dither_intensity == 1 and scn.view_settings.view_transform == "AgX" and scn.cycles.samples == 32
E = g["antes_do_render"](cam)
assert not any("Workbench" in e[2] or "dither" in e[2] for e in E), E
print("faltas: sentada, duracao no gate, imagem final preparada")
print("TUDO OK", bpy.app.version_string)
