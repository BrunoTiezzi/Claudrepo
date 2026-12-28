# inti-blender / blocar.py
# Vocabulario de blocking. NUNCA usar primitive_add solto: todo objeto entra
# por helper, porque o helper exige o contrato (nome, categoria, dimensoes
# reais, ref_slot) e chama paleta.registrar().
#
# Depende de: paleta.py (colar antes na mesma sessao MCP).

import bpy
import math

# paleta.py deve estar carregado no mesmo namespace da sessao
# (via execute_code em chamadas anteriores): registrar, _colecao etc.
#
# Todo helper aceita evidencia / fonte / tol_m (ver paleta.evidencia):
#   caixa('carro', 'hero', (4.6, 1.9, 1.6), (0, 2, 0), ref_slot='@img1',
#         evidencia='medido', fonte='ficha tecnica do modelo', tol_m=0.02)
# Sem declarar, o objeto entra como 'estimado'. 'medido' sem fonte da erro.


def _link(obj, colecao="BLOCKING"):
    for col in obj.users_collection:
        col.objects.unlink(obj)
    if colecao not in bpy.data.collections:
        col = bpy.data.collections.new(colecao)
        bpy.context.scene.collection.children.link(col)
    bpy.data.collections[colecao].objects.link(obj)


def _registrar_ou_apaga(obj, categoria, ref_slot, hex_fixo, evidencia, fonte, tol_m):
    """Registra o contrato; se ele for recusado (faixa esgotada, HEX
    repetido, 'medido' sem fonte), apaga o objeto recem-criado. Objeto sem
    contrato renderiza branco no PASS_ID e reprova o gate."""
    try:
        return registrar(obj, categoria, ref_slot, hex_fixo,  # noqa: F821
                         evidencia, fonte, tol_m)
    except Exception:
        bpy.data.objects.remove(obj, do_unlink=True)
        raise


def caixa(nome, categoria, dim, local=(0, 0, 0), rot_z=0.0,
          ref_slot=None, hex_fixo=None,
          evidencia="estimado", fonte="", tol_m=None):
    """Volume retangular. dim=(x, y, z) em METROS, digitado, nunca a olho.
    Origem na base (z=0 assenta no chao). Ex.:
    caixa('carro', 'hero', (4.6, 1.9, 1.6), (0, 2, 0), ref_slot='@img1')"""
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    obj = bpy.context.active_object
    obj.name = nome
    obj.scale = (dim[0], dim[1], dim[2])
    obj.location = (local[0], local[1], local[2] + dim[2] / 2.0)
    obj.rotation_euler[2] = math.radians(rot_z)
    # so a escala: transform_apply sem argumentos aplica tambem posicao e
    # rotacao, e a origem do objeto iria para (0, 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    _link(obj)
    hx = _registrar_ou_apaga(obj, categoria, ref_slot, hex_fixo, evidencia, fonte, tol_m)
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
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=raio, depth=altura)
    obj = bpy.context.active_object
    _suavizar_lados(obj)
    obj.name = nome
    obj.location = (local[0], local[1], local[2] + altura / 2.0)
    _link(obj)
    hx = _registrar_ou_apaga(obj, categoria, ref_slot, hex_fixo, evidencia, fonte, tol_m)
    return obj, hx


def plano(nome, categoria, largura, altura, local=(0, 0, 0), rot_z=0.0,
          ref_slot=None, hex_fixo=None,
          evidencia="estimado", fonte="", tol_m=None):
    """Parede, janela, tela. Vertical, base no chao, normal para -Y antes
    do rot_z. Para tela de croma REAL usar categoria='croma' (nunca verde)."""
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    obj = bpy.context.active_object
    obj.name = nome
    # Em pe: a rotacao de 90 em X e a escala entram na malha; o rot_z e a
    # posicao ficam no objeto. Eixos locais: X largura, Y normal, Z cima.
    obj.rotation_euler[0] = math.radians(90)
    obj.scale = (largura, altura, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.rotation_euler[2] = math.radians(rot_z)
    obj.location = (local[0], local[1], local[2] + altura / 2.0)
    _link(obj)
    hx = _registrar_ou_apaga(obj, categoria, ref_slot, hex_fixo, evidencia, fonte, tol_m)
    return obj, hx


def proxy_humano(nome, altura=1.75, local=(0, 0, 0), rot_z=0.0,
                 ref_slot=None, hex_fixo=None, referencia=False,
                 evidencia="estimado", fonte="", tol_m=None):
    """Proxy de personagem: corpo (cilindro) + cabeca (esfera), proporcao
    8 cabecas. referencia=True cria o proxy neutro de escala (vai para
    PROXIES, categoria 'neutro', sem consumir ID de personagem)."""
    cab = altura / 8.0
    corpo_h = altura - cab
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=corpo_h)
    corpo = bpy.context.active_object
    corpo.location = (local[0], local[1], corpo_h / 2.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=cab / 2.0)
    cabeca = bpy.context.active_object
    cabeca.location = (local[0], local[1], corpo_h + cab / 2.0)
    corpo.select_set(True)
    cabeca.select_set(True)
    bpy.context.view_layer.objects.active = corpo
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = nome
    _suavizar_lados(obj)
    obj.rotation_euler[2] = math.radians(rot_z)
    if referencia:
        _link(obj, "PROXIES")
        hx = registrar(obj, "neutro", None, None)  # noqa: F821
    else:
        _link(obj)
        hx = _registrar_ou_apaga(obj, "personagem", ref_slot, hex_fixo,
                       evidencia, fonte, tol_m)
    obj["altura"] = altura
    return obj, hx


def chao(tamanho=30.0):
    """Chao neutro. Sempre presente — ancora de sombra visual no clay e
    horizonte de escala."""
    bpy.ops.mesh.primitive_plane_add(size=tamanho)
    obj = bpy.context.active_object
    obj.name = "chao"
    _link(obj)
    hx = registrar(obj, "neutro")  # noqa: F821
    return obj, hx
