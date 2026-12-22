# Resolve a camera do plano novo (plates/novo_plano/key_00.png, 1920x1080) com o balcao real de 2,85 m
# (mesmo balcao do greybox_mc, medido em solve_cam.py). Incognitas: posicao, tilt, yaw, lente.
import numpy as np, math, sys
from scipy.optimize import least_squares
UV = np.array([[161, 677],    # A: ponta distante, quina frente-topo
               [1319, 700],   # B: ponta proxima, quina frente-topo
               [1622, 703],   # C: ponta proxima, quina fundo-topo
               [161, 808]], float)  # D: ponta distante, frente na altura do degrau (0,72 m)
X0, L = 4.85, 2.85
P = np.array([[X0, -0.25, 1.05], [X0 + L, -0.25, 1.05], [X0 + L, 0.45, 1.05], [X0 + 0.05, -0.20, 0.72]])
def R(rx, rz):
    a, b = math.radians(rx), math.radians(rz)
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Rz = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
    return Rz @ Rx
def proj(x):
    cx, cy, cz, rx, rz, lens = x; f = lens / 24.89 * 1920
    q = (R(rx, rz).T @ (P - [cx, cy, cz]).T).T
    return np.c_[960 + f * q[:, 0] / -q[:, 2], 540 - f * q[:, 1] / -q[:, 2]]
best = None
for lens0 in (18, 24, 32, 40):
    for cy0 in (-1.0, -2.0, -3.5):
        for rz0 in (0, 20, 45, 70):
            for cx0 in (5.5, 7.0, 9.0):
                r = least_squares(lambda x: (proj(x) - UV).ravel(), [cx0, cy0, 1.1, 92, rz0, lens0],
                                  bounds=([0, -10, 0.5, 70, -60, 12], [16, -0.3, 2.2, 115, 150, 90]))
                if best is None or r.cost < best.cost: best = r
x = best.x
print("cam x=%.2f y=%.2f z=%.2f rx=%.1f rz=%.1f lente=%.1fmm erro=%.1f px" % (*x, math.sqrt(2 * best.cost / 8)))
print(np.round(proj(x)))
open("cam_novo_solucao.txt", "w").write(" ".join("%.3f" % v for v in x))
