# Exporta para o Unreal: glTF (.glb, com texturas) e FBX. Luz e cartao externo ficam de fora do FBX.
import bpy, sys, os
f, out = sys.argv[sys.argv.index("--")+1:][:2]; bpy.ops.wm.open_mainfile(filepath=f); os.makedirs(out, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, "sala_tv.glb"), export_format="GLB", export_apply=True, export_cameras=True, export_lights=False, export_extras=True, export_tangents=False)
bpy.ops.object.select_all(action="DESELECT")
for o in bpy.data.objects: o.select_set(o.type == "MESH") if not o.hide_viewport else None
bpy.ops.export_scene.fbx(filepath=os.path.join(out, "sala_tv.fbx"), use_selection=True, apply_unit_scale=True, mesh_smooth_type="FACE", path_mode="STRIP", use_custom_props=True, bake_anim=False)
n = sum(o.type == "MESH" for o in bpy.data.objects); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(out, "sala_tv.glb"))
m = [o for o in bpy.data.objects if o.type == "MESH"]; sem = [x.name for x in bpy.data.materials if x.node_tree and not any(k.type == "TEX_IMAGE" for k in x.node_tree.nodes)]
print("EXPORT malhas", n, "->", len(m), "| materiais", len(bpy.data.materials), "| imagens", len(bpy.data.images), "| so cor:", len(sem)); d = next(o for o in m if o.name.startswith("Movel_TV")).dimensions; print("EXPORT Movel_TV (m)", [round(v, 3) for v in d])
for n in ("M_voil", "M_teca", "M_linho_creme", "M_papel_parede", "M_cupula"): x = bpy.data.materials.get(n); print("EXPORT", n, bool(x), [k.image.name for k in x.node_tree.nodes if k.type == "TEX_IMAGE"] if x else "")
