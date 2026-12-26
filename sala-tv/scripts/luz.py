# Luz, cameras e EEVEE. Le cena ja construida por construir.py.
def luz(nome, tipo, pos, alvo, e, cor, **k):
    d = bpy.data.lights.new(nome, tipo); d.energy = e; d.color = cor
    for a, b in k.items(): setattr(d, a, b)
    o = bpy.data.objects.new(nome, d); o.location = pos; o.rotation_euler = (Vector(alvo)-Vector(pos)).to_track_quat("-Z", "Y").to_euler(); col("LUZ_DIA").objects.link(o); return o
SOL_AZ, SOL_EL = 47, 15.5            # graus: para onde o sol caminha (0 = -X, 90 = +Y) e altura
a, e = math.radians(SOL_AZ), math.radians(SOL_EL); dirs = Vector((-math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), -math.sin(e)))
luz("Sol", "SUN", P(0, -2.1, 1.6)-dirs*6, P(0, -2.1, 1.6), 17, (1, .74, .44), angle=math.radians(.9))
luz("Ceu_janela", "AREA", P(.20, -2.17, 1.62), P(-2, -2.17, 1.2), 85, (1.0, .95, .87), shape="RECTANGLE", size=1.9, size_y=1.5)
luz("Ceu_janela_2", "AREA", P(.20, -4.17, 1.62), P(-2, -4.17, 1.2), 12, (1.0, .95, .87), shape="RECTANGLE", size=1.05, size_y=1.5)
sp = luz("Reforco_sol_tapete", "SPOT", P(-.35, -4.15, 2.62), P(-2.45, -1.30, 0), 620, (1, .72, .42), spot_size=math.radians(24), spot_blend=.35, shadow_soft_size=.03)
w = bpy.data.worlds.new("Mundo"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.76, .76, .76, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .35
def camera(nome, pos, tilt, pan, mm, sensor=24.89, roll=0):
    d = bpy.data.cameras.new(nome); d.sensor_width = sensor; d.lens = mm; d.sensor_fit = "HORIZONTAL"; d.clip_start = .05; o = bpy.data.objects.new(nome, d); o.location = pos; o.rotation_euler = (math.radians(90+tilt), math.radians(roll), math.radians(-pan)); col("CAMS").objects.link(o); return o
for n, p_, e_, r_ in (("Pratica_abajur", P(-.32, -.58, 1.10), 28, .05), ("Pratica_globo", P(-2.33, -2.11, 2.345), 60, .17)):   # luzes de cena, desligadas
    o = luz(n, "POINT", p_, P(0, 0, 0), e_, (1, .66, .36), shadow_soft_size=r_); col("LUZ_DIA").objects.unlink(o); col("LUZ_PRATICAS").objects.link(o); o.hide_render = o.hide_viewport = True
S.camera = camera("CAM_REF", P(-5.564, -5.181, 1.294), -4.6, 44.54, 39.4); S.camera.rotation_euler = (S.camera.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(-.66), 3, "Z")).to_euler()
camera("CAM_S01_interna_24mm", P(-4.6, -4.45, 1.35), -5, 44, 24); camera("CAM_S02_TV_35mm", P(-1.9, -4.7, 1.15), -4, 6, 35); camera("CAM_S03_sofa_24mm", P(-3.55, -.62, 1.50), -13, 133, 24)
# Rebatedores so para o EEVEE: a luz indireta dele nao alcanca o lado do sofa. Calibrados contra o Cycles (160 amostras).
# Desligar a colecao LUZ_REBOTE_EEVEE no Cycles e no Unreal, que ja calculam o rebote.
for n, p_, a_, sx, sy, e_ in (("Rebote_teto", (.2, -.2, 2.68), (.2, -.2, 0), 4.2, 4.2, 52), ("Rebote_oeste", (-2.4, -1.6, 1.5), (1.5, .6, .9), 2.6, 2.0, 22)):
    o = luz(n, "AREA", p_, a_, e_, (1, .80, .54), shape="RECTANGLE", size=sx, size_y=sy, specular_factor=0); col("LUZ_DIA").objects.unlink(o); col("LUZ_REBOTE_EEVEE").objects.link(o)
for o in bpy.data.objects:
    if "removivel" in o.name: o.visible_camera = False      # no Cycles a camera de fora tambem enxerga a sala
d = bpy.data.lightprobes.new("Sonda_indireta", "VOLUME"); o = bpy.data.objects.new("Sonda_indireta", d); col("LUZ_DIA").objects.link(o); o.location = (0, 0, PD/2); o.scale = (C-.06, C-.06, PD/2-.05)
d.resolution_x = d.resolution_y = 12; d.resolution_z = 7; d.bake_samples = 512; d.surfel_density = 12; d.clamp_direct = 0; d.capture_world = True; d.capture_emission = True; d.intensity = .85
ids = [x.identifier for x in S.render.bl_rna.properties["engine"].enum_items]; S.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"
E = S.eevee; E.taa_render_samples = 64; E.use_raytracing = True; E.use_shadows = True; E.shadow_ray_count = 2; E.shadow_step_count = 8
E.fast_gi_distance = 0; E.ray_tracing_options.resolution_scale = "2"; E.ray_tracing_options.trace_max_roughness = .5
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = 0.12
S.render.resolution_x, S.render.resolution_y = 1578, 1564
