import bpy, sys, time
f = sys.argv[sys.argv.index("--")+1]; bpy.ops.wm.open_mainfile(filepath=f); o = bpy.data.objects["Sonda_indireta"]
bpy.context.view_layer.objects.active = o; o.select_set(True); reb = [x for x in bpy.data.objects if x.name.startswith("Rebote_")]; [setattr(x, "hide_render", True) or setattr(x, "hide_viewport", True) for x in reb]; t = time.time()
print("BAKE", bpy.ops.object.lightprobe_cache_bake(subset="ALL"), round(time.time()-t, 1), "s"); [setattr(x, "hide_render", False) or setattr(x, "hide_viewport", False) for x in reb]; bpy.ops.wm.save_mainfile()
