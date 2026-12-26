# Faces no mesmo plano e uma sobre a outra: piscam no Unreal e saem pretas no Cycles.
#   python conferir_coplanar.py cena.blend
# Teste exato (eixos separadores) entre faces de mesma normal e mesmo plano, nao por amostra de pontos.
import bpy, sys, collections
import numpy as np
from mathutils import Vector
FOLGA, MINIMO = 6e-5, 4e-4          # planos a menos de 0,06 mm; sobreposicao de mais de 0,4 mm nas duas direcoes
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1]); G = collections.defaultdict(list)
for o in bpy.data.objects:
    if o.type != "MESH": continue
    M = o.matrix_world; R = M.to_3x3().inverted().transposed(); V = [M @ v.co for v in o.data.vertices]
    for p in o.data.polygons:
        if p.area < 2e-6: continue
        n = (R @ p.normal).normalized(); G[tuple(round(c*200) for c in n)].append((n.dot(V[p.vertices[0]]), n, [V[i] for i in p.vertices], o.name, p.index))
def penetra(A, B, n):
    menor = 1e9
    for P in (A, B):
        for i in range(len(P)):
            e = P[i]-P[i-1]
            if e.length < 1e-7: continue
            x = n.cross(e).normalized(); a = [x.dot(v) for v in A]; b = [x.dot(v) for v in B]; menor = min(menor, min(max(a), max(b))-max(min(a), min(b)))
            if menor < MINIMO: return 0
    return menor
R = collections.Counter(); ex = {}
for g in G.values():
    g.sort(key=lambda f: f[0]); d = np.array([f[0] for f in g]); lo = np.array([[min(v[k] for v in f[2]) for k in range(3)] for f in g]); hi = np.array([[max(v[k] for v in f[2]) for k in range(3)] for f in g])
    for i in range(len(g)):
        j1 = np.searchsorted(d, d[i]+FOLGA, "right")
        if j1 <= i+1: continue
        for j in i+1+np.nonzero(((np.minimum(hi[i], hi[i+1:j1])-np.maximum(lo[i], lo[i+1:j1])) > -1e-4).all(1))[0]:
            if g[i][1].dot(g[j][1]) < .9999: continue
            m = penetra(g[i][2], g[j][2], g[i][1])
            if m: k = tuple(sorted((g[i][3], g[j][3]))); R[k] += 1; c = sum(g[i][2], Vector())/len(g[i][2]); ex.setdefault(k, []).append((round(m*1000, 1), g[i][4], g[j][4], tuple(round(x, 3) for x in c), tuple(round(x, 2) for x in g[i][1])))
for k, n in R.most_common(): print("COPL", k, n, "| sobreposicao mm, faces, centro, normal:", sorted(ex[k], reverse=True)[:4])
print("COPL total de pares de faces", sum(R.values()))
