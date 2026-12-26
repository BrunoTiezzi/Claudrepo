# Assa os materiais com camadas de uso em textura: um material por objeto.
#   assar : python assar_texturas.py -- cena.blend pasta assar PARTE DE      (bpy; roda em paralelo)
#   montar: python assar_texturas.py -- cena.blend pasta montar saida.blend
# Saida por objeto: _BC (cor), _ORM (oclusao=1, rugosidade, metal), _N (normal OpenGL, a do glTF).
# UV "UVMap" passa a ser unica, sem sobreposicao: serve tambem de lightmap no Unreal.
import bpy, sys, os, math, time, json
import numpy as np
a = sys.argv[sys.argv.index("--")+1:]; cena, pasta, modo = os.path.abspath(a[0]), os.path.abspath(a[1]), a[2]; os.makedirs(pasta, exist_ok=True)
FORA = {"Copo", "Janela_vidro", "Janela_2_vidro", "Exterior_cartao", "Cortina_esq", "Cortina_dir"}       # vidro, emissao e translucido ficam como estao
FOLHA = ("Parede_", "Piso", "Teto", "Tapete")                      # superficie unica: a UV original ja nao se sobrepoe
bpy.ops.wm.open_mainfile(filepath=cena); S = bpy.context.scene
objs = sorted((o for o in bpy.data.objects if o.type == "MESH" and o.name not in FORA and o.users_collection[0].name != "BLOQUEIO_LUZ"), key=lambda o: o.name)
def lado(o):
    A = sum(p.area for p in o.data.polygons); n = o.name
    if n in ("Piso", "Parede_TV", "Sofa_curvo"): return 4096
    if n.startswith(("Parede_", "Teto")): return 2048
    dens = 1100 if n in ("Mesa_centro", "Movel_TV", "Movel_som", "Televisor", "Receiver", "Prato", "Livros", "Abajur") else 750
    return int(min(2048, max(512, 2**round(math.log2(math.sqrt(A/.55)*dens)))))
def uv_unica(o):
    me = o.data; velha = me.uv_layers[0]; velha.name = "UVorig"; nova = me.uv_layers.new(name="UVMap", do_init=True)
    if o.name.startswith(FOLHA):
        v = np.empty(len(me.loops)*2, np.float32); velha.data.foreach_get("uv", v); v = v.reshape(-1, 2); lo, hi = v.min(0), v.max(0); v = (v-lo)/(hi-lo).max()*.996+.002 if o.name == "Tapete" else (v-lo)/(hi-lo)*.998+.001; nova.data.foreach_set("uv", v.astype(np.float32).ravel()); me.uv_layers.active = nova
    else:
        me.uv_layers.active = nova; bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.002, area_weight=.3, correct_aspect=False); bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers["UVorig"].active_render = True; me.uv_layers.active = me.uv_layers["UVMap"]
if modo == "assar":
    k, de = int(a[3]), int(a[4]); S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 1; S.cycles.use_denoising = False; S.render.threads_mode = "FIXED"; S.render.threads = 2; B = S.render.bake; B.margin = 6; B.use_clear = True; B.normal_space = "TANGENT"
    # Poucos objetos por processo: o bake do Blender derruba o processo depois de varios seguidos. Chamar de novo ate acabar.
    fila = [o for o in sorted(objs, key=lado, reverse=True)[k::de] if not os.path.exists(os.path.join(pasta, o.name+".ok"))]; print("FALTAM", len(fila))
    for o in fila[:2]:
        print("COMECA", o.name, flush=True)
        S.cycles.samples = 6 if o.name in ("Sofa_curvo", "Poltrona", "Tapete") else 1       # trama fina serrilha com uma amostra
        t0 = time.time(); L = lado(o); uv_unica(o); o.hide_render = False; mats = []
        for s in o.material_slots:
            m = s.material.copy(); s.material = m; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); al = nt.nodes.new("ShaderNodeTexImage"); al.select = True; nt.nodes.active = al; em = nt.nodes.new("ShaderNodeEmission"); mats.append((m, p, al, em, nt.nodes["Material Output"]))
            for n in nt.nodes:
                if n.type == "TEX_IMAGE" and n is not al and not n.inputs[0].is_linked: q = nt.nodes.new("ShaderNodeUVMap"); q.uv_map = "UVorig"; nt.links.new(q.outputs[0], n.inputs[0])
                if n.type == "NORMAL_MAP": n.uv_map = "UVorig"
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        def passe(nome, tipo, soq=None, srgb=False):
            im = bpy.data.images.new(nome, L, L, alpha=False, float_buffer=False); im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
            for m, p, al, em, out in mats:
                al.image = im; nt = m.node_tree
                if soq:
                    s = p.inputs[soq]
                    for l in list(em.inputs[0].links): nt.links.remove(l)
                    if s.is_linked: nt.links.new(s.links[0].from_socket, em.inputs[0])
                    else: v = s.default_value; em.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
                    nt.links.new(em.outputs[0], out.inputs[0])
                else: nt.links.new(p.outputs[0], out.inputs[0])
            bpy.ops.object.bake(type=tipo); v = np.empty(L*L*4, np.float32); im.pixels.foreach_get(v); return im, v
        def grava(im, arq): im.filepath_raw = os.path.join(pasta, arq); im.file_format = "JPEG"; S.render.image_settings.quality = 95; im.save(quality=95); bpy.data.images.remove(im)
        im, _ = passe("bc", "EMIT", "Base Color", True); grava(im, f"T_{o.name}_BC.jpg")
        im, _ = passe("n", "NORMAL"); grava(im, f"T_{o.name}_N.jpg")
        im, r = passe("r", "EMIT", "Roughness"); mt = {round(p.inputs["Metallic"].default_value, 3) for _, p, *_ in mats}
        if len(mt) > 1: i2, me_ = passe("m", "EMIT", "Metallic"); bpy.data.images.remove(i2)
        else: me_ = np.full_like(r, mt.pop())
        r[0::4], r[1::4], r[2::4], r[3::4] = 1, np.clip(r[1::4], .04, 1), me_[2::4], 1; im.pixels.foreach_set(r); grava(im, f"T_{o.name}_ORM.jpg")
        uv = np.empty(len(o.data.loops)*2, np.float32); o.data.uv_layers["UVMap"].data.foreach_get("uv", uv); np.save(os.path.join(pasta, o.name+".npy"), uv); open(os.path.join(pasta, o.name+".ok"), "w").write(str(L)); print("ASSADO", o.name, L, len(mats), "mat", round(time.time()-t0, 1), "s", flush=True)
else:
    falta = [o.name for o in objs if not os.path.exists(os.path.join(pasta, o.name+".ok"))]; assert not falta, falta
    VERNIZ = {"Mesa_centro": (1.0, .045)}
    for o in objs:
        me = o.data; uv = np.load(os.path.join(pasta, o.name+".npy")); cull = any(s.material.use_backface_culling for s in o.material_slots); me.uv_layers[0].data.foreach_set("uv", uv); me.uv_layers[0].name = "UVMap"
        m = bpy.data.materials.new("MA_"+o.name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        def tx(suf, dado, y): n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(os.path.join(pasta, f"T_{o.name}_{suf}.jpg")); n.image.colorspace_settings.name = "Non-Color" if dado else "sRGB"; n.location = (-800, y); return n.outputs[0]
        nt.links.new(tx("BC", 0, 300), b.inputs["Base Color"]); s = nt.nodes.new("ShaderNodeSeparateColor"); s.location = (-450, 0); nt.links.new(tx("ORM", 1, 0), s.inputs[0]); nt.links.new(s.outputs[1], b.inputs["Roughness"]); nt.links.new(s.outputs[2], b.inputs["Metallic"])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (-450, -300); nt.links.new(tx("N", 1, -300), nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"]); m.use_backface_culling = cull; m.use_backface_culling_shadow = False
        if o.name in VERNIZ: b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = VERNIZ[o.name]     # camada de verniz nao cabe em BC/ORM/N: fica como valor (o GLB leva em KHR_materials_clearcoat)
        me.materials.clear(); me.materials.append(m); [me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))]
        for n in ("quina", "canto"):
            if n in me.attributes: me.attributes.remove(me.attributes[n])
        me.update()
    for d in (bpy.data.materials, bpy.data.images):
        for x in list(d):
            if x.users == 0: d.remove(x)
    if len(a) < 5: bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[3])); print("MONTADO", len(objs), "objetos |", len(bpy.data.materials), "materiais |", len(bpy.data.images), "imagens")
