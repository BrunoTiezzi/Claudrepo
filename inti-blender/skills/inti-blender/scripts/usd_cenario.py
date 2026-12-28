# inti-blender / usd_cenario.py
# USD do cenario: exportar, conferir contra a cena, e montar versoes (variantes)
# por cima sem tocar no arquivo exportado. Usa o pxr que ja vem no Blender 4.4+.
#
#   print(exportar_usd('/caminho/sala.usdc')['relatorio'])
#   variantes_usd('/caminho/sala_versoes.usda', 'sala.usdc', '/root/Mesa', 'posicao',
#                 {'centro': {}, 'canto': {'loc': (1.8, 2, .4)}, 'sem': {'visivel': False}})

import os

import bpy

# usa _nos_todos de antes_do_render.py


def _pxr():
    if hasattr(bpy.utils, "expose_bundled_modules"):
        bpy.utils.expose_bundled_modules()
    try:
        import pxr
    except ImportError as e:
        raise RuntimeError("este Blender nao traz o pxr (precisa de 4.4 ou mais novo)") from e
    return pxr


NOS_QUE_EXPORTAM = {"BSDF_PRINCIPLED", "OUTPUT_MATERIAL", "TEX_IMAGE", "UVMAP", "TEX_COORD", "MAPPING", "NORMAL_MAP", "FRAME", "REROUTE", "SEPARATE_COLOR"}


def materiais_que_se_perdem(objs=None):
    """{material: [nos]} que USD, FBX e glTF nao levam: assar em textura antes."""
    R = {}
    for o in (objs or bpy.context.scene.objects):
        for sl in getattr(o, "material_slots", ()):
            m = sl.material
            if m and m.node_tree and m.name not in R:
                ruins = sorted({n.type for n in _nos_todos(m.node_tree) if n.type not in NOS_QUE_EXPORTAM and any(s.is_linked for s in n.outputs)})  # noqa: F821
                if ruins:
                    R[m.name] = ruins
    return R


def exportar_usd(caminho, so_selecao=False, animacao=True):
    """Exporta em metros, Z para cima, e confere o arquivo."""
    props = bpy.ops.wm.usd_export.get_rna_type().properties.keys()
    k = {"export_animation": animacao, "selected_objects_only": so_selecao, "generate_preview_surface": True,
         "convert_scene_units": "METERS", "root_prim_path": "/root", "use_instancing": False}
    if caminho.lower().endswith(".usd"):
        raise ValueError("usar .usdc (compacto) ou .usda (texto), para o tipo ficar explicito")
    bpy.ops.wm.usd_export(filepath=caminho, **{a: b for a, b in k.items() if a in props})
    return conferir_usd(caminho)


def conferir_usd(caminho, tol_m=.002):
    """Reabre o arquivo e compara com a cena: unidade, eixo, tamanho e posicao de
    cada objeto, camera e luz."""
    pxr = _pxr()
    from pxr import Usd, UsdGeom, UsdLux
    st = Usd.Stage.Open(caminho)
    P, L = [], []
    if abs(UsdGeom.GetStageMetersPerUnit(st) - 1) > 1e-9:
        P.append(f"metersPerUnit = {UsdGeom.GetStageMetersPerUnit(st)}")
    if UsdGeom.GetStageUpAxis(st) != "Z":
        P.append(f"eixo para cima = {UsdGeom.GetStageUpAxis(st)}")
    if not st.GetDefaultPrim():
        P.append("sem prim padrao: nao da para referenciar")
    scn = bpy.context.scene
    # Transform.GetName() troca ponto e espaco por _
    limpo = lambda n: pxr.Tf.MakeValidIdentifier(n)  # noqa: E731
    X = {}
    for p in st.Traverse():
        if p.IsA(UsdGeom.Xform):
            X.setdefault(p.GetName(), p)
    t = Usd.TimeCode(scn.frame_current)
    cache = UsdGeom.BBoxCache(t, ["default", "render"])
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in scn.objects:
        p = X.get(limpo(o.name))
        if p is None:
            continue
        if o.type == "MESH" and not o.children:
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            cs = [o.matrix_world @ v.co for v in me.vertices]
            ev.to_mesh_clear()
            if not cs:
                continue
            r = cache.ComputeWorldBound(p).ComputeAlignedRange()
            a = [min(c[i] for c in cs) for i in range(3)] + [max(c[i] for c in cs) for i in range(3)]
            b = [*r.GetMin(), *r.GetMax()]
            n += 1
            e = max(abs(x - y) for x, y in zip(a, b))
            if e > tol_m:
                P.append(f"{o.name}: {e * 1000:.0f} mm de diferenca")
        elif o.type == "CAMERA":
            c = next((UsdGeom.Camera(q) for q in Usd.PrimRange(p) if q.IsA(UsdGeom.Camera)), None)
            if c:
                u = c.GetFocalLengthAttr().Get(t) / c.GetHorizontalApertureAttr().Get(t)
                if abs(u - o.data.lens / o.data.sensor_width) > 1e-3:
                    P.append(f"{o.name}: lente/sensor {u:.4f} no USD")
        elif o.type == "LIGHT":
            q = next((q for q in Usd.PrimRange(p) if q.HasAPI(UsdLux.LightAPI)), None)
            if q:
                L.append((o.name, q.GetTypeName(), o.data.energy, UsdLux.LightAPI(q).GetIntensityAttr().Get(t)))
    perde = materiais_que_se_perdem()
    rel = [f"USD {os.path.basename(caminho)}: " + ("CONFERE" if not P else "DIVERGE") + f" ({n} malhas comparadas)"] + ["  " + p for p in P]
    if L:
        rel.append("  Luzes (potencia no Blender -> intensidade gravada; a escala NAO e a mesma, acertar no destino):")
        rel += [f"    {a} ({b}): {c:g} -> {d:g}" for a, b, c, d in L]
    if perde:
        rel.append("  Materiais que perdem o procedural (assar antes): " + ", ".join(sorted(perde)))
    return {"ok": not P, "problemas": P, "luzes": L, "perde": perde, "relatorio": "\n".join(rel)}


def variantes_usd(destino, base, prim, conjunto, versoes, inicial=None):
    """Arquivo leve com versoes de um objeto. O cenario entra por REFERENCIA:
    por subcamada a opiniao dele venceria a variante e nada mudaria.

    base: caminho do USD exportado, relativo ao destino. prim: caminho dentro
    dele ('/root/Mesa'). versoes: {nome: {'loc': (x, y, z), 'visivel': bool,
    'arquivo': 'outro.usdc'}}. {} = como esta. Chamar de novo com o mesmo
    destino soma outro conjunto ou outro objeto."""
    _pxr()
    from pxr import Gf, Sdf, Usd, UsdGeom
    pasta = os.path.dirname(os.path.abspath(destino))
    if not os.path.exists(os.path.join(pasta, base)):
        raise ValueError(f"nao achei {base} ao lado de {destino}")
    if os.path.exists(destino):
        st = Usd.Stage.Open(destino)
    else:
        st = Usd.Stage.CreateNew(destino)
        UsdGeom.SetStageMetersPerUnit(st, 1.0)
        UsdGeom.SetStageUpAxis(st, UsdGeom.Tokens.z)
        r = UsdGeom.Xform.Define(st, "/cenario").GetPrim()
        r.GetReferences().AddReference("./" + base.replace(os.sep, "/"))
        st.SetDefaultPrim(r)
    raiz = str(Usd.Stage.Open(os.path.join(pasta, base)).GetDefaultPrim().GetPath())
    if not prim.startswith(raiz + "/"):
        raise ValueError(f"prim tem de comecar por {raiz}/")
    alvo = st.GetPrimAtPath("/cenario" + prim[len(raiz):])
    if not alvo:
        raise ValueError(f"{prim} nao existe em {base}")
    for v in versoes.values():
        if set(v) - {"loc", "visivel", "arquivo"}:
            raise ValueError(f"opcao desconhecida: {sorted(set(v) - {'loc', 'visivel', 'arquivo'})}")
        if "loc" in v and not alvo.GetAttribute("xformOp:translate"):
            raise ValueError(f"{prim} nao tem translacao gravada")
        if "loc" in v and alvo.GetAttribute("xformOp:translate").GetNumTimeSamples():
            raise ValueError(f"{prim} e animado: a versao apagaria o movimento")
    vs = alvo.GetVariantSets().AddVariantSet(conjunto)
    for nome, v in versoes.items():
        vs.AddVariant(nome)
        vs.SetVariantSelection(nome)
        with vs.GetVariantEditContext():
            if "loc" in v:
                a = alvo.GetAttribute("xformOp:translate")
                a.Set(Gf.Vec3f(*v["loc"]) if a.GetTypeName() == Sdf.ValueTypeNames.Float3 else Gf.Vec3d(*v["loc"]))
            if "visivel" in v:
                UsdGeom.Imageable(alvo).CreateVisibilityAttr().Set("inherited" if v["visivel"] else "invisible")
            if "arquivo" in v:
                alvo.GetReferences().AddReference("./" + v["arquivo"])
    vs.SetVariantSelection(inicial or next(iter(versoes)))
    st.GetRootLayer().Save()
    return {"arquivo": destino, "prim": str(alvo.GetPath()), "conjunto": conjunto, "versoes": vs.GetVariantNames()}
