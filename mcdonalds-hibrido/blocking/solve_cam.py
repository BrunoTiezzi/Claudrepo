# Resolve a camera do plano filmado a partir do balcao real no frame 0 (1920x1080).
# Incognitas: posicao (3), tilt, yaw, lente e o comprimento L do balcao real.
import numpy as np, math
from scipy.optimize import least_squares
UV = np.array([[187, 703],    # A: ponta distante, quina frente-topo (lado do cliente)
               [1391, 808],   # B: ponta proxima, quina frente-topo
               [1710, 728],   # C: ponta proxima, quina fundo-topo
               [187, 853]],   # D: ponta distante, frente do corpo alto na altura do degrau (0,72 m)
              float)
X0 = 4.85
def pts(L):
    return np.array([[X0, -0.25, 1.05], [X0 + L, -0.25, 1.05], [X0 + L, 0.45, 1.05], [X0 + 0.05, -0.20, 0.72]])
def R(rx, rz):
    a, b = math.radians(rx), math.radians(rz)
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Rz = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
    return Rz @ Rx
def proj(P, x):
    cx, cy, cz, rx, rz, lens, L = x
    f = lens / 24.89 * 1920
    q = (R(rx, rz).T @ (P - [cx, cy, cz]).T).T
    return np.c_[960 + f * q[:, 0] / -q[:, 2], 540 - f * q[:, 1] / -q[:, 2]]
def res(x):
    return (proj(pts(x[6]), x) - UV).ravel()
best = None
for lens in (18, 24, 28, 32, 35, 40, 50):
    for cy0 in (-1.0, -1.8, -3.0):
        for rz0 in (50, 70, 90):
            x0 = [X0 + 2.6, cy0, 1.15, 92, rz0, lens, 2.1]
            try:
                r = least_squares(res, x0, bounds=([X0, -8, 0.5, 70, 0, 12, 1.5], [14, -0.7, 2.2, 115, 150, 90, 3.5]))
            except Exception:
                continue
            if best is None or r.cost < best.cost: best = r
x = best.x
print("cam x=%.2f y=%.2f z=%.2f  rx=%.1f rz=%.1f  lente=%.1fmm  balcao L=%.2fm  erro rms=%.1f px" % (*x, math.sqrt(2 * best.cost / 8)))
print(np.round(proj(pts(x[6]), x)))
open("cam_plate_solucao.txt", "w").write(" ".join("%.3f" % v for v in x))

print("\n-- lente fixa --")
for lens in (18, 21, 24, 28, 32, 35):
    def res2(y):
        return res([y[0], y[1], y[2], y[3], y[4], lens, y[5]])
    bb = None
    for cy0 in (-1.0, -1.8, -3.0, -4.5):
        for rz0 in (40, 60, 80):
            r = least_squares(res2, [X0 + 2.6, cy0, 1.15, 92, rz0, 2.1], bounds=([X0, -10, 0.5, 70, 0, 1.5], [16, -0.7, 2.2, 115, 150, 3.5]))
            if bb is None or r.cost < bb.cost: bb = r
    y = bb.x
    print("%2dmm: cam x=%.2f y=%.2f z=%.2f rx=%.1f rz=%.1f L=%.2f  erro=%.1f px" % (lens, y[0], y[1], y[2], y[3], y[4], y[5], math.sqrt(2 * bb.cost / 8)))
