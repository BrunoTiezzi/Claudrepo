# POV de quem esta em pe na sala olhando em volta: 4 s, 24 fps, 16:9.
# blender -b sala_tv.blend -P pov.py -- saida_dir largura amostras [frame ...]
import bpy, sys, os, math, time
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index("--")+1:]; blend = a.pop(0) if a[0].endswith(".blend") else None
if blend: bpy.ops.wm.open_mainfile(filepath=blend)
out, larg, am = a[0], int(a[1]), int(a[2]); quais = [int(x) for x in a[3:]]; S = bpy.context.scene; N = 96; S.render.fps = 24; S.frame_start, S.frame_end = 1, N
c = bpy.data.objects.get("CAM_POV")
if not c: d = bpy.data.cameras.new("CAM_POV"); c = bpy.data.objects.new("CAM_POV", d); bpy.data.collections["CAMS"].objects.link(c)
c.data.sensor_width = 24.89; c.data.sensor_fit = "HORIZONTAL"; c.data.lens = 21; c.data.clip_start = .05; c.animation_data_clear(); c.rotation_mode = "QUATERNION"
K = [(0, 18, -11), (.30, 18.5, -11), (1.45, 39, -13), (2.10, 41, -12.5), (3.35, 71, -11), (4.0, 72, -10.5)]      # t (s), pan, tilt: foto/poltrona -> TV -> janela/sofa
def alvo(t):
    for (t0, p0, i0), (t1, p1, i1) in zip(K, K[1:]):
        if t <= t1: u = max(0, (t-t0)/(t1-t0)); e = u*u*u*(u*(6*u-15)+10); return p0+(p1-p0)*e, i0+(i1-i0)*e
    return K[-1][1:]
q0 = None
for f in range(1, N+1):
    t = (f-1)/24; pan, tilt = alvo(t); v = (alvo(t+.05)[0]-alvo(t-.05)[0])/.1 if t > .05 else 0
    pan += .35*math.sin(2.1*t+.4)+.16*math.sin(5.3*t+1); tilt += .30*math.sin(1.7*t)+.15*math.sin(4.6*t+2)-1.1*math.sin(math.pi*min(1, abs(v)/40))*.6; roll = .35*math.sin(1.3*t+.7)+v*.022
    px = -3.78+2.5+.016*math.sin(1.25*t)+.10*t/4; py = -3.62+2.5+.012*math.sin(1.7*t+1)+.06*t/4; pz = 1.62+.006*math.sin(2*math.pi*.33*t)
    g = math.radians(pan); px += .085*math.sin(g); py += .085*math.cos(g)            # olhos ficam a frente do eixo do pescoco
    q = (Matrix.Rotation(-g, 3, "Z") @ Matrix.Rotation(math.radians(90+tilt), 3, "X") @ Matrix.Rotation(math.radians(-roll), 3, "Z")).to_quaternion()
    if q0 and q0.dot(q) < 0: q.negate()
    q0 = q; c.location = (px, py, pz); c.rotation_quaternion = q; c.keyframe_insert("location", frame=f); c.keyframe_insert("rotation_quaternion", frame=f)
S.camera = c; S.render.resolution_x, S.render.resolution_y = 1920, 1080; S.render.resolution_percentage = round(larg/19.2); S.eevee.taa_render_samples = am
S.render.use_motion_blur = True; S.render.motion_blur_shutter = .5; S.eevee.motion_blur_steps = 1; os.makedirs(out, exist_ok=True)
if out == "salvar": bpy.ops.wm.save_mainfile()
else:
    for f in quais or range(1, N+1):
        p = os.path.join(os.path.abspath(out), f"pov_{f:04d}.png")
        if os.path.exists(p) and not quais: continue
        S.frame_set(f); S.render.filepath = p; t = time.time(); bpy.ops.render.render(write_still=True); print("POV", f, round(time.time()-t, 1), "s", flush=True)
