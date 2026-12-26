# Exporta para o Unreal a cena com texturas assadas (assar_texturas.py montar).
#   GLB: geometria + materiais + texturas (normal OpenGL, padrao do glTF).
#   FBX: geometria, com texturas/ ao lado; ali o _N ja vai com o verde invertido (DirectX, padrao do Unreal).
#   luzes_unreal.txt: posicao em cm nos eixos do Unreal (X, -Y, Z do Blender).
import bpy, sys, os, math, shutil
import numpy as np
from mathutils import Vector
f, out, assado = sys.argv[sys.argv.index("--")+1:][:3]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(f)); D = bpy.data; out = os.path.abspath(out); T = os.path.join(out, "texturas"); os.makedirs(T, exist_ok=True)
malhas = [o for o in D.objects if o.type == "MESH"]; antes = {o.name: tuple(round(v, 3) for v in o.dimensions) for o in malhas}
for m in D.materials:                          # vidro fino e mistura de shaders: sem isto exporta branco e opaco
    if m.name.startswith("M_vidro") and m.use_nodes:
        t = m.node_tree; p = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None); s = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
        if p and s.inputs[0].is_linked and s.inputs[0].links[0].from_node != p and s.inputs[0].links[0].from_node.type == "MIX_SHADER" and not any(l.from_node == p for i in s.inputs[0].links[0].from_node.inputs for l in i.links):
            t.links.new(p.outputs[0], s.inputs[0]); p.inputs["Alpha"].default_value = .14; p.inputs["Roughness"].default_value = .03; m.blend_method = "BLEND"
bpy.ops.export_scene.gltf(filepath=os.path.join(out, "sala_tv.glb"), export_format="GLB", export_apply=True, export_cameras=True, export_lights=False, export_extras=True, export_image_format="AUTO")
bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in malhas]
bpy.ops.export_scene.fbx(filepath=os.path.join(out, "sala_tv.fbx"), use_selection=True, apply_unit_scale=True, mesh_smooth_type="FACE", path_mode="STRIP", use_custom_props=True, bake_anim=False, use_tspace=False)
for n in sorted(os.listdir(assado)):
    if n.endswith(("_BC.jpg", "_ORM.jpg")): shutil.copy(os.path.join(assado, n), T)
    elif n.endswith("_N.jpg"):
        i = D.images.load(os.path.abspath(os.path.join(assado, n))); i.colorspace_settings.name = "Non-Color"; v = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(v); v[1::4] = 1-v[1::4]; i.pixels.foreach_set(v); i.filepath_raw = os.path.join(T, n); i.file_format = "JPEG"; i.save(quality=95); D.images.remove(i)
u = lambda v: tuple(round(100*x, 1) for x in (v[0], -v[1], v[2]))
with open(os.path.join(out, "luzes_unreal.txt"), "w") as h:
    h.write("Posicao em cm e direcao nos eixos do Unreal (X, -Y, Z do Blender). Energia e a do Blender: serve de proporcao entre as luzes, nao de valor.\n\n")
    for o in D.objects:
        if o.type == "LIGHT" and not o.name.startswith("Rebote_"):
            d = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized(); x, y, z = d.x, -d.y, d.z; pit, yaw = math.degrees(math.asin(z)), math.degrees(math.atan2(y, x)); t = {"SUN": "Directional Light", "AREA": "Rect Light", "SPOT": "Spot Light", "POINT": "Point Light"}[o.data.type]
            ex = f", {o.data.size*100:.0f} x {o.data.size_y*100:.0f} cm" if o.data.type == "AREA" else f", cone externo {math.degrees(o.data.spot_size)/2:.0f} graus" if o.data.type == "SPOT" else ""
            h.write(f"{o.name}: {t}{ex} | local {u(o.location)} | pitch {pit:.1f}, yaw {yaw:.1f} | energia {o.data.energy:.0f} | cor linear {tuple(round(c, 2) for c in o.data.color)}{' | APAGADA' if o.hide_render else ''}\n")
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(out, "sala_tv.glb")); m = {o.name: o for o in D.objects if o.type == "MESH"}
dif = [n for n, d in antes.items() if n not in m or max(abs(a-b) for a, b in zip(d, m[n].dimensions)) > .002]; sem = [x.name for x in D.materials if x.name.startswith("MA_") and sum(k.type == "TEX_IMAGE" for k in x.node_tree.nodes) < 3]
print("EXPORT malhas", len(antes), "->", len(m), "| tamanho diferente:", dif, "| assados sem as 3 texturas:", sem, "| materiais", len(D.materials), "| imagens", len(D.images))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=os.path.join(out, "sala_tv.fbx")); k = [o for o in D.objects if o.type == "MESH"]; print("EXPORT fbx malhas", len(k), "Movel_TV", [round(v, 3) for v in D.objects["Movel_TV"].dimensions], "uv", [l.name for l in D.objects["Movel_TV"].data.uv_layers])
