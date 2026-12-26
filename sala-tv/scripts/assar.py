import bpy, sys, time
f = sys.argv[sys.argv.index("--")+1]; bpy.ops.wm.open_mainfile(filepath=f); o = bpy.data.objects["Sonda_indireta"]
bpy.context.view_layer.objects.active = o; o.select_set(True); t = time.time()
print("BAKE", bpy.ops.object.lightprobe_cache_bake(subset="ALL"), round(time.time()-t, 1), "s"); bpy.ops.wm.save_mainfile()
