# Sala de TV, 5 x 5 m

- `sala_tv.blend`: Blender 4.5, EEVEE, texturas embutidas, luz indireta ja assada (objeto `Sonda_indireta`).
- `unreal/sala_tv.glb`: geometria + materiais + texturas. `unreal/sala_tv.fbx`: so geometria; texturas em `unreal/texturas`.
- `medidas.md`: tamanho de cada objeto e como se sabe. `luzes.txt`: posicao, cor e energia de cada luz.

## No Blender
Cameras na colecao CAMS: CAM_REF repete a foto; ela fica fora da sala, atras de duas paredes que so aparecem pelo lado de dentro.
Colecoes: ARQ, CORTINA, MOVEIS, OBJETOS, QUADROS, LUZ_DIA, LUZ_PRATICAS (abajur e globo, desligadas), EXTERIOR, BLOQUEIO_LUZ.
Mudou a luz ou moveu movel grande: selecionar `Sonda_indireta` e assar de novo (Object Data > Bake > Bake Light Cache).

Camadas de uso (poeira, dedos, desgaste): nodes com rotulo `realismo` em cada material, so no .blend.
Para mudar a dose: `scripts/uso.py`, tabela USO, e rodar `construir.py` com SALA_USO=1.

## No Unreal
O pacote sai da mesma cena, com os moveis desalinhados igual, mas SEM as camadas de uso: elas nao exportam.
Refazer: luz; vidros; cortina e cupula do abajur (translucidez nao passa: usar Two Sided Foliage); o verniz (clear coat). Paredes sao de uma face.
Conferir a escala na importacao: Movel_TV tem 0,925 m de largura.
Exterior e so um cartao com foto: trocar se a camera andar perto da janela.

## Antes de filmar
As fotos dos porta-retratos sao recortes da referencia, em baixa resolucao: trocar por fotos liberadas.
Papel de parede, estofado e os dois quadros foram desenhados para esta sala. Madeira, piso, linho, parede e exterior: Poly Haven, CC0.
