# Casa uma camera do blocking com a camera do plano filmado (plates/greybox_mc, frame 0).
# Usa um balcao "real" de validacao (2,0 m, o balcao do estudio) so para sobrepor ao frame filmado.
import bpy, math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
NS = globals()
for mod in ("setup_cena", "paleta", "blocar", "passes"):
    exec(open(os.path.join(AQUI, "lib", mod + ".py")).read(), NS)
bpy.ops.wm.open_mainfile(filepath=os.path.join(AQUI, os.environ.get("BLEND", "loja_S01.blend")))

cx, cy, cz, rx, rz, lens = [float(v) for v in sys.argv[sys.argv.index("--") + 1:]]
cam = bpy.data.objects.get("CAM_S04") or add_camera_shot(4, lens, (cx, cy, cz), (rx, 0, rz))
cam.data.lens = lens
if os.environ.get('SENSOR'):
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = float(os.environ['SENSOR'])   # ex.: Alexa open gate cropado para 16:9 na largura inteira
cam.location = (cx, cy, cz)
cam.rotation_euler = (math.radians(rx), 0, math.radians(rz))

# balcao real do estudio (2,0 m), pontas em x = 4,9 e 6,9: so validacao
real = bpy.data.objects.get("balcao_hero_estudio")
real.hide_render = True
me = bpy.data.meshes.new("real")
def caixa(cx_, cy_, z0, dx, dy, dz):
    v = []
    for z in (z0, z0 + dz):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append((cx_ + sx * dx / 2, cy_ + sy * dy / 2, z))
    return v
F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
vs, fs = [], []
L = 2.85                                   # comprimento do balcao real, resolvido em solve_cam.py
LEXT = float(os.environ.get('LEXT', '0'))  # prolongamento pintado na ponta proxima (diretor: nao ver o inicio)
XC = 4.85 + (L + LEXT) / 2
L = L + LEXT
for c in [(XC, 0.10, 0.0, L - 0.1, 0.60, 1.00), (XC, 0.10, 1.00, L, 0.70, 0.05), (XC, -0.425, 0.0, L - 0.1, 0.45, 0.68), (XC, -0.425, 0.68, L - 0.05, 0.50, 0.04)]:
    b = len(vs); vs += caixa(*c); fs += [tuple(b + i for i in f) for f in F]
me.from_pydata(vs, [], fs); me.update()
ob = bpy.data.objects.new("balcao_real_validacao", me); bpy.context.scene.collection.objects.link(ob)
for o in bpy.data.objects:
    if o.name.startswith(("proxy", "copo", "fig_")): o.hide_render = True
scn = bpy.context.scene
scn.camera = cam; config_pass_clay()
scn.render.resolution_x, scn.render.resolution_y = 1920, 1080
scn.render.image_settings.file_format = "PNG"
scn.render.filepath = os.path.join(AQUI, os.environ.get("RDIR", "renders"), "VALID_PLATE_f0.png")
bpy.ops.render.render(write_still=True)
# quadro completo do plano filmado: balcao real + saco + funcionario (posicoes projetadas do frame 0)
registrar(ob, "hero", hex_fixo="#66FF00")
saco, _ = caixa_obj = (None, None)
sm = bpy.data.meshes.new("saco"); sv = caixa(5.30, 0.41, 1.05, 0.26, 0.16, 0.34)
sm.from_pydata(sv, [], F); sm.update(); saco = bpy.data.objects.new("saco_filmado", sm)
bpy.context.scene.collection.objects.link(saco); registrar(saco, "prop", hex_fixo="#66CCFF")
homem, _ = proxy_humano("funcionario_filmado", 1.78, (6.30, 1.20, 0))
for o in (ob, saco, homem):
    o.hide_render = False
for passe, cfg in (("CLAY", config_pass_clay), ("ID", config_pass_id)):
    cfg(); scn.render.filepath = os.path.join(AQUI, os.environ.get("RDIR", "renders"), "PLATE_f0_completo_%s.png" % passe)
    bpy.ops.render.render(write_still=True)
config_pass_clay()
for o in (saco, homem):
    o.hide_render = True                         # so existem para o plano filmado

# o que fica atras do balcao filmado, com a figuracao: base para o fundo novo
ob.hide_render = True
for o in bpy.data.objects:
    if o.name.startswith("fig_"): o.hide_render = False
scn.render.filepath = os.path.join(AQUI, os.environ.get("RDIR", "renders"), "PLATE_f0_fundo_CLAY.png")
bpy.ops.render.render(write_still=True)
config_pass_id(); scn.render.filepath = os.path.join(AQUI, os.environ.get("RDIR", "renders"), "PLATE_f0_fundo_ID.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, os.environ.get("BLEND", "loja_S01.blend")))
print("CAM OK")
