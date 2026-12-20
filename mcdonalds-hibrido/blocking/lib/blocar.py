# inti-blocking / blocar.py
# Vocabulario de blocking. NUNCA usar primitive_add solto: todo objeto entra
# por helper, porque o helper exige o contrato (nome, categoria, dimensoes
# reais, ref_slot) e chama paleta.registrar().
#
# Depende de: paleta.py (colar antes na mesma sessao MCP).

import bpy
import math

# paleta.py deve estar carregado no mesmo namespace da sessao
# (via execute_code em chamadas anteriores): registrar, _colecao etc.


def _link(obj, colecao="BLOCKING"):
    for col in obj.users_collection:
        col.objects.unlink(obj)
    if colecao not in bpy.data.collections:
        col = bpy.data.collections.new(colecao)
        bpy.context.scene.collection.children.link(col)
    bpy.data.collections[colecao].objects.link(obj)


def caixa(nome, categoria, dim, local=(0, 0, 0), rot_z=0.0,
          ref_slot=None, hex_fixo=None):
    """Volume retangular. dim=(x, y, z) em METROS, digitado, nunca a olho.
    Origem na base (z=0 assenta no chao). Ex.:
    caixa('carro', 'hero', (4.6, 1.9, 1.6), (0, 2, 0), ref_slot='@img1')"""
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    obj = bpy.context.active_object
    obj.name = nome
    obj.scale = (dim[0], dim[1], dim[2])
    obj.location = (local[0], local[1], local[2] + dim[2] / 2.0)
    obj.rotation_euler[2] = math.radians(rot_z)
    bpy.ops.object.transform_apply(scale=True)
    _link(obj)
    hx = registrar(obj, categoria, ref_slot, hex_fixo)  # noqa: F821
    return obj, hx


def cilindro(nome, categoria, raio, altura, local=(0, 0, 0),
             ref_slot=None, hex_fixo=None):
    """Volume vertical/organico (arvore, poste, garrafa). Base no chao."""
    bpy.ops.mesh.primitive_cylinder_add(radius=raio, depth=altura)
    obj = bpy.context.active_object
    obj.name = nome
    obj.location = (local[0], local[1], local[2] + altura / 2.0)
    _link(obj)
    hx = registrar(obj, categoria, ref_slot, hex_fixo)  # noqa: F821
    return obj, hx


def plano(nome, categoria, largura, altura, local=(0, 0, 0), rot_z=0.0,
          ref_slot=None, hex_fixo=None):
    """Parede, janela, tela. Vertical, base no chao, normal para -Y antes
    do rot_z. Para tela de croma REAL usar categoria='croma' (nunca verde)."""
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    obj = bpy.context.active_object
    obj.name = nome
    obj.rotation_euler[0] = math.radians(90)
    obj.rotation_euler[2] = math.radians(rot_z)
    obj.scale = (largura, altura, 1.0)
    obj.location = (local[0], local[1], local[2] + altura / 2.0)
    bpy.ops.object.transform_apply(scale=True)
    _link(obj)
    hx = registrar(obj, categoria, ref_slot, hex_fixo)  # noqa: F821
    return obj, hx


def proxy_humano(nome, altura=1.75, local=(0, 0, 0), rot_z=0.0,
                 ref_slot=None, hex_fixo=None, referencia=False):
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
    obj.rotation_euler[2] = math.radians(rot_z)
    if referencia:
        _link(obj, "PROXIES")
        hx = registrar(obj, "neutro", None, None)  # noqa: F821
    else:
        _link(obj)
        hx = registrar(obj, "personagem", ref_slot, hex_fixo)  # noqa: F821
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
