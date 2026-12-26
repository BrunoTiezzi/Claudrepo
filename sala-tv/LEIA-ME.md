# Sala de TV, 5 x 5 m

- `sala_tv.blend`: Blender 4.5, EEVEE, texturas embutidas, luz indireta ja assada.
- `sala_tv_unreal_glb.zip`: um arquivo so, com geometria, materiais e texturas. **Comecar por este.**
- `sala_tv_unreal_fbx.zip`: FBX + texturas soltas, para montar os materiais a mao. Traz tambem os scripts.
- `medidas.md`: tamanho de cada objeto e como se sabe. `luzes_unreal.txt`: luzes em cm, nos eixos do Unreal.

**Nada disto foi aberto no Unreal ainda.** A conferencia foi reabrir GLB e FBX no Blender: 59 objetos, tamanhos iguais, texturas ligadas.

## Texturas
Cada objeto tem um material (`MA_...`) e tres imagens, ja com poeira, dedos e desgaste:
`_BC` cor (sRGB) | `_ORM` G = rugosidade, B = metal (desligar sRGB) | `_N` normal (na pasta solta, padrao DirectX do Unreal; no GLB, OpenGL, que e o do glTF).
Piso, parede da TV e sofa em 4K; moveis em 2K; o resto em 1K ou 512. A UV nao se sobrepoe: serve de lightmap.

## No Unreal
1. Projeto UE5: arrastar o `.glb` para o Content Browser e a cena para o nivel.
2. **Escala:** Movel_TV tem de medir 92,5 cm de largura.
3. **Luz:** refazer pelas posicoes de `luzes_unreal.txt`. As intensidades sao proporcao, nao valor.
4. **Refazer materiais:** Copo, Janela_vidro, Janela_2_vidro (vidro) e as duas cortinas (Two Sided Foliage, para o sol acender o pano). As cortinas trazem **cor por vertice**: multiplicar a cor e a Subsurface Color por ela (no Vertex Color); e o que escurece o pano de lado e desenha a dobra.
   Na `MA_Mesa_centro`, conferir Clear Coat 1 e Clear Coat Roughness 0,05 (o verniz): o GLB leva esses valores, o FBX nao.
5. **Paredes:** sao de uma face, visiveis so por dentro. Sul e Oeste (`_removivel`) nao tem espessura: se vazar luz no Lumen, por um bloco atras.
6. `Exterior_cartao` e so uma foto emissiva: trocar se a camera andar perto da janela.

## No Blender
CAM_REF repete a foto; CAM_POV tem o movimento de 4 s. Colecao LUZ_REBOTE_EEVEE: rebatedores que so o EEVEE precisa; desligar no Cycles.
Mudou a luz ou moveu movel grande: assar de novo a `Sonda_indireta`, com os rebatedores desligados.
Para mudar a dose de sujeira: `scripts/uso.py`, tabela USO; depois `construir.py` (SALA_USO=1) e `assar_texturas.py`.

## Antes de filmar
As fotos dos porta-retratos sao recortes da referencia, em baixa resolucao: trocar por fotos liberadas.
Papel de parede, estofado e os dois quadros foram desenhados para esta sala. Madeira, piso, linho, parede e exterior: Poly Haven, CC0.
