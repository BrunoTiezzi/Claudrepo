# inti-blender / blocar.py
# Vocabulario de blocking. NUNCA usar primitive_add solto: todo objeto entra
# por helper, porque o helper exige o contrato (nome, categoria, dimensoes
# reais, ref_slot) e chama paleta.registrar().
#
# Depende de: paleta.py. A malha e montada direto nos dados (bmesh), sem
# bpy.ops: o operador cria DENTRO do objeto que a pessoa deixou em modo de
# edicao, e muda a selecao dela.
#
# Nome repetido e recusado: rodar o blocking de novo nao dobra nem passa por
# cima do que ja foi ajustado. categoria=None cria sem cor (cenario e imagem
# final, onde nao ha PASS_ID).
#
# Todo helper aceita evidencia / fonte / tol_m (ver paleta.evidencia):
#   caixa('carro', 'hero', (4.6, 1.9, 1.6), (0, 2, 0), ref_slot='@img1',
#         evidencia='medido', fonte='ficha tecnica do modelo', tol_m=0.02)
# Sem declarar, o objeto entra como 'estimado'. 'medido' sem fonte da erro.

import bpy
import bmesh
import math

from mathutils import Matrix, Vector


def _link(obj, colecao="BLOCKING"):
    for col in obj.users_collection:
        col.objects.unlink(obj)
    if colecao not in bpy.data.collections:
        col = bpy.data.collections.new(colecao)
        bpy.context.scene.collection.children.link(col)
    bpy.data.collections[colecao].objects.link(obj)


def _registrar_ou_apaga(obj, categoria, ref_slot, hex_fixo, evid, fonte, tol_m):
    """Registra o contrato; se ele for recusado (faixa esgotada, HEX
    repetido, 'medido' sem fonte), apaga o objeto recem-criado. Objeto sem
    contrato renderiza branco no PASS_ID e reprova o gate."""
    try:
        if categoria is None:
            evidencia(obj, evid, fonte, tol_m)  # noqa: F821
            return None
        return registrar(obj, categoria, ref_slot, hex_fixo,  # noqa: F821
                         evid, fonte, tol_m)
    except Exception:
        me = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(me)
        raise


def _livre(nome):
    if nome in bpy.data.objects:
        raise ValueError(
            f"'{nome}' ja existe: mexer nele no lugar (location, ou dimensao "
            "refeita), ou apagar antes se for mesmo para refazer. Outro "
            "objeto igual pede outro nome."
        )


def _criar(nome, bm, local, rot_z=0.0, colecao="BLOCKING"):
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(nome, me)
    obj.location = local
    obj.rotation_euler[2] = math.radians(rot_z)
    _link(obj, colecao)
    return obj


def _bm():
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    return bm


def _tubo(bm, raio, a, b, lados=64):
    """Cilindro fechado do ponto a ao ponto b."""
    a, b = Vector(a), Vector(b)
    M = Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=lados, radius1=raio,
                          radius2=raio, depth=(b - a).length, matrix=M, calc_uvs=True)


def _folha(bm, cantos):
    f = bm.faces.new([bm.verts.new(c) for c in cantos])
    for laco, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        laco[bm.loops.layers.uv.active].uv = uv


def caixa(nome, categoria, dim, local=(0, 0, 0), rot_z=0.0,
          ref_slot=None, hex_fixo=None,
          evidencia="estimado", fonte="", tol_m=None):
    """Volume retangular. dim=(x, y, z) em METROS, digitado, nunca a olho.
    `local` e o centro da base (z=0 assenta no chao). Ex.:
    caixa('carro', 'hero', (4.6, 1.9, 1.6), (0, 2, 0), ref_slot='@img1')"""
    _livre(nome)
    bm = _bm()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*dim, 1.0)), calc_uvs=True)
    obj = _criar(nome, bm, (local[0], local[1], local[2] + dim[2] / 2.0), rot_z)
    hx = _registrar_ou_apaga(obj, categoria, ref_slot, hex_fixo, evidencia, fonte, tol_m)
    bpy.context.view_layer.update()
    return obj, hx


def _suavizar_lados(obj):
    """Lado do cilindro liso, tampas planas: sem isso o CLAY mostra gomos que
    a IA de video copia como faceta."""
    for p in obj.data.polygons:
        p.use_smooth = len(p.vertices) <= 4


def cilindro(nome, categoria, raio, altura, local=(0, 0, 0),
             ref_slot=None, hex_fixo=None,
             evidencia="estimado", fonte="", tol_m=None):
    """Volume vertical/organico (arvore, poste, garrafa). Base no chao."""
    _livre(nome)
    bm = _bm()
    _tubo(bm, raio, (0, 0, -altura / 2.0), (0, 0, altura / 2.0))
    obj = _criar(nome, bm, (local[0], local[1], local[2] + altura / 2.0))
    _suavizar_lados(obj)
    hx = _registrar_ou_apaga(obj, categoria, ref_slot, hex_fixo, evidencia, fonte, tol_m)
    bpy.context.view_layer.update()
    return obj, hx


def plano(nome, categoria, largura, altura, local=(0, 0, 0), rot_z=0.0,
          ref_slot=None, hex_fixo=None,
          evidencia="estimado", fonte="", tol_m=None):
    """Parede, janela, tela. Vertical, base no chao, normal para -Y antes
    do rot_z. Eixos locais: X largura, Y normal, Z cima. Para tela de croma
    REAL usar categoria='croma' (nunca verde)."""
    _livre(nome)
    x, z = largura / 2.0, altura / 2.0
    bm = _bm()
    _folha(bm, ((-x, 0, -z), (x, 0, -z), (x, 0, z), (-x, 0, z)))
    obj = _criar(nome, bm, (local[0], local[1], local[2] + z), rot_z)
    hx = _registrar_ou_apaga(obj, categoria, ref_slot, hex_fixo, evidencia, fonte, tol_m)
    bpy.context.view_layer.update()
    return obj, hx


def proxy_humano(nome, altura=1.75, local=(0, 0, 0), rot_z=0.0,
                 ref_slot=None, hex_fixo=None, referencia=False,
                 evidencia="estimado", fonte="", tol_m=None,
                 pose="em_pe", assento=0.45):
    """Proxy de personagem: corpo (cilindro) + cabeca (esfera), proporcao
    8 cabecas. `local` e onde pisa (z do piso ou do palco).
    pose='sentado': tronco sobre o `assento` (altura dele em metros), coxas
    para a frente (-Y antes do rot_z) e pernas ate o chao; `altura` continua
    sendo a da pessoa em pe, e `local` fica no chao, embaixo do quadril.
    referencia=True cria o proxy neutro de escala (vai para PROXIES,
    categoria 'neutro', sem consumir ID de personagem)."""
    if pose not in ("em_pe", "sentado"):
        raise ValueError("pose deve ser 'em_pe' ou 'sentado'")
    _livre(nome)
    cab = altura / 8.0
    bm = _bm()
    if pose == "em_pe":
        corpo_h = altura - cab
        _tubo(bm, 0.18, (0, 0, -corpo_h / 2.0), (0, 0, corpo_h / 2.0), 32)
        topo, z0 = altura - corpo_h / 2.0, corpo_h / 2.0
    else:
        # proporcoes medias de adulto: sentado acima do assento 0,52 da
        # altura; costas ao joelho 0,34; joelho ao chao 0,25
        topo, z0 = assento + 0.52 * altura, 0.0
        _tubo(bm, 0.16, (0, 0, assento), (0, 0, topo - cab), 32)
        joelho, r = -(0.34 * altura - 0.16), 0.075
        pe = 0.0 if assento <= 0.30 * altura else assento - 0.25 * altura   # banco alto: pe no ar
        for x in (-0.10, 0.10):
            _tubo(bm, r, (x, 0, assento + r), (x, joelho, assento + r), 24)
            _tubo(bm, r * .8, (x, joelho + r * .8, assento + r), (x, joelho + r * .8, pe), 24)
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=cab / 2.0,
                              matrix=Matrix.Translation((0, 0, topo - cab / 2.0)), calc_uvs=True)
    obj = _criar(nome, bm, (local[0], local[1], local[2] + z0), rot_z,
                 "PROXIES" if referencia else "BLOCKING")
    _suavizar_lados(obj)
    if referencia:
        hx = _registrar_ou_apaga(obj, "neutro", None, None, "estimado", "", None)
    else:
        hx = _registrar_ou_apaga(obj, "personagem", ref_slot, hex_fixo,
                                 evidencia, fonte, tol_m)
    obj["altura"], obj["pose"] = altura, pose
    bpy.context.view_layer.update()
    return obj, hx


def chao(tamanho=30.0):
    """Chao neutro. Sempre presente — ancora de sombra visual no clay e
    horizonte de escala."""
    _livre("chao")
    t = tamanho / 2.0
    bm = _bm()
    _folha(bm, ((-t, -t, 0), (t, -t, 0), (t, t, 0), (-t, t, 0)))
    obj = _criar("chao", bm, (0, 0, 0))
    hx = _registrar_ou_apaga(obj, "neutro", None, None, "estimado", "", None)
    bpy.context.view_layer.update()
    return obj, hx
