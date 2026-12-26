import bpy, sys, time
a = sys.argv[sys.argv.index("--")+1:]; blend, cam, out, w, am = a[0], a[1], a[2], int(a[3]), int(a[4]); eng = a[5] if len(a) > 5 else "E"
bpy.ops.wm.open_mainfile(filepath=blend); S = bpy.context.scene; S.camera = bpy.data.objects[cam]
if cam != "CAM_REF": S.render.resolution_x, S.render.resolution_y = 1920, 1080
S.render.resolution_percentage = max(1, round(100*w/S.render.resolution_x)); S.render.filepath = out
if eng == "W": S.render.engine = "BLENDER_WORKBENCH"; sh = S.display.shading; sh.light = "STUDIO"; sh.color_type = "SINGLE"; sh.show_cavity = True; sh.show_backface_culling = True; sh.show_shadows = False; S.display.render_aa = "5"
elif eng == "C": S.render.engine = "CYCLES"; S.cycles.samples = am; S.cycles.use_denoising = True
else: S.eevee.taa_render_samples = am
t = time.time(); bpy.ops.render.render(write_still=True); print("RENDER", cam, eng, round(time.time()-t, 1), "s")
