# Animação e personagem

Scripts: `mocap.py`, `camera_viva.py`, `antes_do_render.py`.

## Antes de animar

- Escala aplicada, pés no chão, personagem em metros. Rig em cima de malha com escala solta dá
  peso automático errado.
- Cotovelo e joelho com leve dobra na pose de descanso: sem ela o IK não sabe para que lado dobrar.
- Peça rígida (porta, roda, robô) vai presa ao osso como filho. Nada de pele deformável.
- Humanoide: Rigify, que vem com o Blender. Prender a malha ao rig **gerado**, não ao de montagem.
- Peso automático falhou: juntar vértices duplicados e tirar faces internas, tentar de novo; depois
  tentar uma cópia em voxel e transferir os pesos.
- Prova do rig: dobrar cotovelo, ombro, joelho e quadril ao extremo e olhar a `folha_vistas`.

## Fazer o movimento parecer pesado

| Princípio | Valor de partida em 24 fps |
|---|---|
| Antecipação: recua antes de ir | 4 a 8 quadros |
| Passa do ponto e assenta | 3 a 6 quadros, 5 a 15 % do movimento |
| Parte solta chega depois (cabelo, roupa, alça) | 2 a 4 quadros de atraso |
| Peso: pesado demora a sair e demora a parar | saída e chegada mais longas, meio rápido |
| Mão e pé andam em arco | nunca em linha reta entre duas chaves |
| Parado não é congelado | respiração e troca de apoio, de 1 a 2 cm |

- Curva linear só para máquina de velocidade constante. Objeto que cai: acelera, bate, assenta.
- Nada começa junto. Quadril puxa, depois tronco, depois braço, depois mão.
- Primeiro as poses principais em degrau (`CONSTANT`), aprovadas; depois as passagens.
- Conferir em tira de quadros e no vídeo em velocidade real. Um screenshot não mostra movimento.

## Mocap

Ordem que funciona: cópia da ação → suavizar → travar pé → acertar à mão o que sobrou.

```python
print(medir_patinacao(rig, 'foot.L')['mm_por_quadro'])
suavizar_giros(rig, corte=6)
print(travar_pes(rig, ['foot.L', 'foot.R']))      # antes, depois, falta_mm
```

- `corte`: 6 Hz para corpo andando; 10 a 12 para luta e dança; 3 a 4 para câmera ou tronco lento.
  Baixo demais amolece o golpe: comparar o quadro do impacto antes e depois.
- Conferir o **fps da gravação** contra o da cena. Errado, tudo fica errado junto.
- `falta_mm` alto: o ponto travado está longe demais para a perna. Baixar o quadril ou soltar o
  apoio, não esticar o osso.
- O osso passado é o do **pé**; a perna são os dois acima dele. `destravar_pes(rig)` tira tudo.
- Nuvem de pontos sem rig (câmeras, MediaPipe): `passa_baixa` e depois `ossos_rigidos`, para o
  braço não mudar de tamanho.
- Assar (Bake Action, visual keying) antes de exportar: constraint não viaja.

Medido em dado sintético: tremor de 12 mm cai um terço, osso para de variar, deslize do pé apoiado
vai de 25 para menos de 1 mm por quadro. **Mocap real ainda não foi testado.** Pulo, corrida com
os dois pés no ar e escada pedem olhar cada apoio que ele marcou.

Captura por vídeo é registro de uma pessoa: ter autorização de quem foi filmado.

## Ritmo e som

- Corte no movimento, não no fim dele. Um plano que já contou o que tinha a contar acaba.
- Durações iguais em sequência ficam com cara de slide: variar, e guardar o plano mais longo para
  o que importa.
- O som amarra o que a imagem não prova: contato (passo, copo, porta) no quadro exato, com o
  material certo, e o ruído do ambiente contínuo por cima dos cortes.
- Olhar o corte uma vez sem som e ouvir uma vez sem imagem. Cada um acusa um defeito diferente.
