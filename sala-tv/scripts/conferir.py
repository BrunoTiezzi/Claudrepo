# Gate da reconstrucao: pontos dos moveis projetados na foto. Limite 1 % da largura.
import bpy, sys, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as wc
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--")+1]); S = bpy.context.scene; S.camera = bpy.data.objects["CAM_REF"]; bpy.context.view_layer.update(); W, H = 1578, 1564; ok = 0; PT = []
def c(n, sx, sy, sz):
    o = bpy.data.objects[n]; b = [Vector(v) for v in o.bound_box]; lo = [min(v[i] for v in b) for i in range(3)]; hi = [max(v[i] for v in b) for i in range(3)]; return o.matrix_world @ Vector([(lo[i]+hi[i])/2+s*(hi[i]-lo[i])/2 for i, s in enumerate((sx, sy, sz))])
def fr(n, sx, y, z): return Vector((c(n, sx, 0, 0).x, y, z))
Q = [("canto parede/sanca", Vector((2.5, 2.5, 2.70)), (905, 107)), ("Foto_grande sup-esq", c("Foto_grande", -1, -1, 1), (166, 200)), ("Foto_menina inf-dir", c("Foto_menina", 1, -1, -1), (472, 328)), ("Foto_d inf-dir", c("Foto_d", 1, -1, -1), (470, 542)), ("Quadro_abstrato inf-dir", c("Quadro_abstrato", 1, -1, -1), (834, 517)), ("Quadro_abstrato sup-esq", c("Quadro_abstrato", -1, -1, 1), (664, 258)), ("Televisor frente sup-dir", fr("Televisor", 1, 2.13, 1.005), (855, 688)), ("Televisor frente inf-esq", fr("Televisor", -1, 2.13, .585), (634, 862)), ("Movel_TV frente inf-esq", fr("Movel_TV", -1, 2.09, .25), (632, 988)), ("Movel_TV frente sup-dir", fr("Movel_TV", 1, 2.09, .565), (880, 845)), ("Movel_som frente sup-dir", fr("Movel_som", 1, 2.12, .61), (532, 866)), ("Mesa_centro ponta esq", c("Mesa_centro", -1, 1, 1), (632, 1085)), ("Mesa_centro ponta dir", c("Mesa_centro", 1, -1, 1), (1235, 1050)), ("Mesa_centro ponta baixo", c("Mesa_centro", -1, -1, 1), (860, 1145)), ("Abajur topo", c("Abajur", 0, 0, 1), (980, 572)), ("Sofa ponta do assento", Vector((1.53, 1.23, .38)), (1008, 957)), ("Sofa perto, canto", Vector((c("Sofa_curvo", -1, 0, 0).x, -.5, .38)), (1090, 1225)), ("Janela peitoril esq", Vector((2.5, 1.33-.57, .80)), (1400, 770)), ("Globo base", c("Luminaria_globo", 0, 0, -1), (882, 87)), ("Tapete canto", c("Tapete", -1, 1, -1), (105, 1285))]
for n, p, (u, v) in Q:
    q = wc(S, S.camera, p); e = math.hypot(q.x*W-u, (1-q.y)*H-v); ok += e <= 16; PT.append((n, *p, u, v)); print(f"GATE {n:28s} {e:5.1f} px {'ok' if e <= 16 else 'FORA'}")
print(f"GATE {ok}/{len(Q)} dentro de 16 px")
import json, os
if os.environ.get("PONTOS"): json.dump(PT, open(os.environ["PONTOS"], "w"))
