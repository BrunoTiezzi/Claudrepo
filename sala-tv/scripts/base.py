# Sala de TV - utilitarios de modelagem. Tudo em metros, malha final (sem
# modificador pendente), UV em escala real e material so com textura de imagem.
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
TEX = os.environ.get("SALA_TEX", "tex")
R = random.Random(4)
_mats, _imgs = {}, {}

def col(nome, pai=None):
    c = bpy.data.collections.get(nome)
    if not c:
        c = bpy.data.collections.new(nome); (pai or bpy.context.scene.collection).children.link(c)
    return c

def img(f, dado=False):
    if f not in _imgs:
        _imgs[f] = bpy.data.images.load(os.path.join(TEX, f))
        if dado: _imgs[f].colorspace_settings.name = "Non-Color"
    return _imgs[f]

def mat(nome, cor=None, rug=.5, nor=None, forca=1.0, metal=0.0, emis=None, alpha=1.0, rugtex=None, cortex=None, culling=False, coat=0.0, sheen=0.0, transl=0.0, coatrug=.12, vidro=False, tinta=None):
    """Material Principled com texturas de imagem: passa para glTF/FBX."""
    if nome in _mats: return _mats[nome]
    m = bpy.data.materials.new("M_" + nome); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; I = b.inputs
    if cortex:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(cortex); t.location = (-700, 300); nt.links.new(t.outputs["Color"], I["Base Color"])
        if emis: nt.links.new(t.outputs["Color"], I["Emission Color"])
    else: I["Base Color"].default_value = (*lin(cor), 1)
    if rugtex:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(rugtex, True); t.location = (-700, 0); nt.links.new(t.outputs["Color"], I["Roughness"])
    else: I["Roughness"].default_value = rug
    if nor:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(nor, True); t.location = (-700, -300)
        n = nt.nodes.new("ShaderNodeNormalMap"); n.inputs["Strength"].default_value = forca; n.location = (-350, -300)
        nt.links.new(t.outputs["Color"], n.inputs["Color"]); nt.links.new(n.outputs["Normal"], I["Normal"])
    I["Metallic"].default_value = metal; I["Alpha"].default_value = alpha; I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = coatrug; I["Sheen Weight"].default_value = sheen
    if emis:
        I["Emission Strength"].default_value = emis
        if not cortex: I["Emission Color"].default_value = (*lin(cor), 1)
    if transl:
        o = nt.nodes["Material Output"]; tr = nt.nodes.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (*lin(cor or (240, 226, 190)), 1); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = transl
        nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    if vidro:                                 # copo fino: quase so borda e brilho. Nao exporta: refazer no Unreal
        o = nt.nodes["Material Output"]; tr_ = nt.nodes.new("ShaderNodeBsdfTransparent"); tr_.inputs[0].default_value = (.97, .97, .955, 1); gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .03; gl.inputs["Color"].default_value = (.60, .55, .48, 1)
        fr = nt.nodes.new("ShaderNodeLayerWeight"); fr.inputs[0].default_value = .28; mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(fr.outputs["Fresnel"], mx.inputs[0]); nt.links.new(tr_.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
        if hasattr(m, "surface_render_method"): m.surface_render_method = "BLENDED"
    if tinta:                                 # cor por vertice multiplica a cor (vai junto no glTF e no FBX)
        q = nt.nodes.new("ShaderNodeVertexColor"); q.layer_name = tinta; q.location = (-700, 500)
        for alvo in [I["Base Color"]]+([tr.inputs["Color"]] if transl else []):
            x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; x.inputs[6].default_value = alvo.default_value; nt.links.new(q.outputs["Color"], x.inputs[7]); nt.links.new(x.outputs[2], alvo)
    m.use_backface_culling = culling
    if hasattr(m, "use_backface_culling_shadow"): m.use_backface_culling_shadow = False
    if alpha < 1 and hasattr(m, "surface_render_method"): m.surface_render_method = "BLENDED" if nome == "vidro" else "DITHERED"      # so o copo: vidro de janela BLENDED bloqueia a luz rebatida da sonda
    _mats[nome] = m; return m

def lin(c): return tuple((v/255/12.92 if v/255 <= .04045 else ((v/255+.055)/1.055)**2.4) for v in c)

class Peca:
    """Junta partes numa malha so, com varios materiais."""
    def __init__(s, nome): s.nome = nome; s.bm = bmesh.new(); s.uv = s.bm.loops.layers.uv.new("UVMap"); s.mats = []; s.degrau = 0.0; s.k = 0
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def _add(s, bm, m, M):
        bm.transform(M); bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if False else None
        i = s.mi(m)
        for f in bm.faces: f.material_index = i; f.smooth = True
        me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free(); s.bm.from_mesh(me); bpy.data.meshes.remove(me)
    def caixa(s, dim, pos, m, bev=.003, seg=2, veio="x", tile=1.0, rot=(0, 0, 0), M=None, grao="u"):
        if s.degrau: g = 2*s.degrau*(s.k % 7); s.k += 1; dim = [max(d*.5, d-g) for d in dim]       # caixas que se cruzam nunca ficam no mesmo plano (pisca no Unreal)
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=dim, verts=bm.verts)
        if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, min(dim)*.45), segments=seg, profile=.5, affect="EDGES", clamp_overlap=True)
        uvbox(bm, veio, tile, grao); s._add(bm, m, (M or Matrix()) @ Matrix.Translation(pos) @ rotm(rot))
    def perna(s, a, b, r0, r1, m, n=14, tile=1.0, M=None, grao="v"):
        """Perna conica de a (topo) a b (pe)."""
        a, b = Vector(a), Vector(b); L = (b-a).length; q = Vector((0, 0, 1)).rotation_difference(b-a).to_matrix().to_4x4()
        s.torno([(0, 0), (r0, 0), (r0, .004), ((r0+r1)/2, L/2), (r1, L-.003), (r1*.85, L), (0, L)], m, n, (M or Matrix()) @ Matrix.Translation(a) @ q, tile=tile, grao=grao)
    def torno(s, perfil, m, n=32, M=None, tile=1.0, mod=None, grao="u"):
        """Solido de revolucao: perfil [(r, z)], de baixo para cima."""
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); an = []; off = R.random()
        for r, z in perfil:
            if r < 1e-6: an.append([bm.verts.new((0, 0, z))]); continue
            an.append([bm.verts.new(((r*(mod(a, z) if mod else 1))*math.cos(a), (r*(mod(a, z) if mod else 1))*math.sin(a), z)) for a in (2*math.pi*k/n for k in range(n))])
        L = [0]
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]): L.append(L[-1]+math.hypot(r1-r0, z1-z0))
        rm = max(p[0] for p in perfil)
        for i in range(len(an)-1):
            A, B = an[i], an[i+1]
            for k in range(n):
                k2 = (k+1) % n
                if len(A) == 1 and len(B) == 1: continue
                if len(A) == 1: v = [A[0], B[k2], B[k]]; t = [(k+.5, i), (k+1, i+1), (k, i+1)]
                elif len(B) == 1: v = [A[k], A[k2], B[0]]; t = [(k, i), (k+1, i), (k+.5, i+1)]
                else: v = [A[k], A[k2], B[k2], B[k]]; t = [(k, i), (k+1, i), (k+1, i+1), (k, i+1)]
                f = bm.faces.new(v)
                for lo, (u, w) in zip(f.loops, t):
                    c = (u/n*2*math.pi*rm/tile+off, L[int(w)]/tile); lo[uv].uv = c if grao == "v" else c
        if perfil[-1][1] < perfil[0][1]: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        s._add(bm, m, M or Matrix())
    def tubo(s, pts, r, m, n=10, fechado=False, M=None):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); P = [Vector(p) for p in pts]; an = []; N = len(P); ref = Vector((0, 0, 1))
        for i, p in enumerate(P):
            t = (P[(i+1) % N]-P[i-1]) if fechado else (P[min(i+1, N-1)]-P[max(i-1, 0)]); t.normalize()
            u = t.cross(ref); u = t.cross(Vector((1, 0, 0))) if u.length < 1e-3 else u; u.normalize(); v = t.cross(u)
            an.append([bm.verts.new(p+(u*math.cos(a)+v*math.sin(a))*r) for a in (2*math.pi*k/n for k in range(n))])
        for i in range(N if fechado else N-1):
            A, B = an[i], an[(i+1) % N]
            for k in range(n):
                f = bm.faces.new([A[k], A[(k+1) % n], B[(k+1) % n], B[k]])
                for lo, c in zip(f.loops, ((0, i), (1, i), (1, i+1), (0, i+1))): lo[uv].uv = (c[0]*.03, c[1]*.05)
        if not fechado: bm.faces.new(an[0][::-1]); bm.faces.new(an[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); s._add(bm, m, M or Matrix())
    def grade(s, P, m, UV, fecha_u=False, M=None, inv=False):
        """Superficie a partir de matriz de pontos P[i][j] e uv UV[i][j]."""
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); V = [[bm.verts.new(p) for p in li] for li in P]; ni, nj = len(P), len(P[0])
        for i in range(ni-1):
            for j in range(nj if fecha_u else nj-1):
                q = [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]
                if inv: q = q[::-1]
                f = bm.faces.new([V[a][b % nj] for a, b in q])
                for lo, (a, b) in zip(f.loops, q): lo[uv].uv = UV[a][b] if b < len(UV[a]) else (UV[a][-1][0], UV[a][-1][1])
        s._add(bm, m, M or Matrix())
    def poli(s, pts, m, uvs, M=None):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); f = bm.faces.new([bm.verts.new(p) for p in pts])
        for lo, c in zip(f.loops, uvs): lo[uv].uv = c
        s._add(bm, m, M or Matrix())
    def normais(s):
        """Solda pontos coincidentes e vira as faces para fora (pecas fechadas)."""
        bmesh.ops.remove_doubles(s.bm, verts=s.bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(s.bm, faces=s.bm.faces)
    def fim(s, colecao, evid="estimado", fonte="", pos=None, ang=35, tol=None, M=None):
        me = bpy.data.meshes.new(s.nome); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        me.set_sharp_from_angle(angle=math.radians(ang))
        o = bpy.data.objects.new(s.nome, me); col(colecao).objects.link(o)
        if pos is None:                       # pivo no chao, no centro da peca
            v = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); a, b = v.min(0), v.max(0); pos = ((a[0]+b[0])/2, (a[1]+b[1])/2, a[2])
        me.transform(Matrix.Translation(-Vector(pos))); o.location = pos
        o["evidencia"] = evid; o["fonte"] = fonte
        if tol: o["tol_m"] = tol
        return o

def rotm(r): return (Matrix.Rotation(math.radians(r[2]), 4, "Z") @ Matrix.Rotation(math.radians(r[1]), 4, "Y") @ Matrix.Rotation(math.radians(r[0]), 4, "X"))

def uvbox(bm, veio="x", tile=1.0, grao="u", off=None):
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap"); g = "xyz".index(veio); ou, ov = off or (R.random(), R.random())
    for f in bm.faces:
        n = f.normal; d = max(range(3), key=lambda i: abs(n[i])); ax = [i for i in range(3) if i != d]
        if g in ax: a, b = g, [i for i in ax if i != g][0]
        else: a, b = ax
        for lo in f.loops:
            p = lo.vert.co; u, v = p[a]/tile+ou, p[b]/tile+ov; lo[uv].uv = (u, v) if grao == "u" else (v, u)

def almofada(w, d, h, bev=.035, puff=.02, n=14, tile=.42):
    """Caixa estofada: cantos redondos e faces abauladas. Devolve bmesh."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=n, use_grid_fill=True)
    a = Vector((w/2, d/2, h/2))
    for v in bm.verts:
        q = Vector((v.co.x*2, v.co.y*2, v.co.z*2)); p = Vector((q.x*a.x, q.y*a.y, q.z*a.z))
        c = Vector([max(-a[i]+bev, min(a[i]-bev, p[i])) for i in range(3)]); e = p-c
        if e.length > 1e-9: p = c+e.normalized()*bev*min(1, e.length/bev*1.0) if e.length > bev else p
        k = [(1-abs(q[i])**4) for i in range(3)]
        p.z += math.copysign(puff*k[0]*k[1], q.z)*abs(q.z)**3; p.y += math.copysign(puff*.5*k[0]*k[2], q.y)*abs(q.y)**3; p.x += math.copysign(puff*.4*k[1]*k[2], q.x)*abs(q.x)**3
        v.co = p
    bm.normal_update(); uvbox(bm, "x", tile); return bm
