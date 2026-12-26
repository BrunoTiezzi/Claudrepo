import bpy, sys, collections
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); V, F, dono, N = [], [], [], []
for o in bpy.data.objects:
    if o.type != "MESH": continue
    b = len(V); M = o.matrix_world; R = M.to_3x3(); V += [M @ v.co for v in o.data.vertices]
    for p in o.data.polygons: F.append([b+i for i in p.vertices]); dono.append(o.name); N.append((R @ p.normal).normalized())
T = BVHTree.FromPolygons(V, F); R = collections.Counter(); ex = {}
for i, f in enumerate(F):
    q = [V[k] for k in f]; A = sum(((q[k]-q[0]).cross(q[k+1]-q[0])).length/2 for k in range(1, len(q)-1))
    if A < 2e-5: continue
    c = sum(q, Vector())/len(q)
    for p in [c]+[c*.4+v*.6 for v in q]:
        for h, n, j, d in T.find_nearest_range(p, .00008):
            if j != i and N[i].dot(N[j]) > .9995 and not set(F[j]) & set(f): k = tuple(sorted((dono[i], dono[j]))); R[k] += 1; ex.setdefault(k, tuple(round(x, 3) for x in p))
for k, n in R.most_common(25): print("COPL", k, n, ex[k])
print("COPL total pares", len(R))
