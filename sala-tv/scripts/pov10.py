# POV de 10 s, 24 fps (240 quadros): a pessoa entra, olha as fotos, a TV, a mesa e termina na janela, andando devagar.
# exec depois de abrir a cena; cria e devolve a camera em `pov`. Alvos e passos em metros.
import bpy, math
from mathutils import Matrix, Vector
N10 = 240
PES = [(0, -1.75, -1.62), (1.2, -1.72, -1.55), (6.2, -.82, -.28), (10, -.78, -.22)]                  # t, x, y: onde o corpo esta
OLHO = [(0, .55, 2.5, 1.86), (1.5, .75, 2.5, 1.84), (2.7, 1.45, 2.2, .86), (4.3, 1.50, 2.2, .82), (5.4, .55, .62, .40), (6.8, .60, .62, .42), (8.3, 2.2, -.05, 1.12), (10, 2.3, -.12, 1.14)]      # t, alvo do olhar
def _entre(K, t):
    for a, b in zip(K, K[1:]):
        if t <= b[0]: u = max(0, (t-a[0])/(b[0]-a[0])); e = u*u*u*(u*(6*u-15)+10); return Vector([p+(q-p)*e for p, q in zip(a[1:], b[1:])])
    return Vector(K[-1][1:])
def pov10():
    c = bpy.data.cameras.new("CAM_POV10"); o = bpy.data.objects.new("CAM_POV10", c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 24.89; c.lens = 21; c.clip_start = .03; o.rotation_mode = "QUATERNION"; q0 = None; fase = 0
    for f in range(1, N10+1):
        t = (f-1)/24; p = _entre(PES, t); v = (_entre(PES, min(10, t+.04))-_entre(PES, max(0, t-.04))).length/.08; anda = min(1, v/.35); fase += 2*math.pi*1.55*anda/24      # passo so existe quando anda
        pos = Vector((p.x+.010*math.sin(fase/2)*anda+.010*math.sin(1.2*t), p.y+.008*math.sin(1.6*t+1), 1.60+.014*math.sin(fase)*anda+.005*math.sin(2*math.pi*.3*t)))
        d = _entre(OLHO, t)-pos; pan = math.atan2(d.x, d.y)+math.radians(.30*math.sin(2.0*t+.4)+.14*math.sin(5.1*t+1)); tilt = math.atan2(d.z, math.hypot(d.x, d.y))+math.radians(.26*math.sin(1.7*t)+.13*math.sin(4.4*t+2)+.18*anda*math.sin(fase+.6)); rol = math.radians(.35*math.sin(1.3*t+.7)+.25*anda*math.sin(fase/2))
        q = (Matrix.Rotation(-pan, 3, "Z") @ Matrix.Rotation(math.pi/2+tilt, 3, "X") @ Matrix.Rotation(-rol, 3, "Z")).to_quaternion()
        if q0 and q0.dot(q) < 0: q.negate()
        q0 = q; o.location = pos; o.rotation_quaternion = q; o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
        c.dof.focus_distance = max(.5, d.length); c.dof.keyframe_insert("focus_distance", frame=f)
    c.dof.use_dof = True; c.dof.aperture_fstop = 4.0; S = bpy.context.scene; S.camera = o; S.frame_start, S.frame_end, S.render.fps = 1, N10, 24; return o
