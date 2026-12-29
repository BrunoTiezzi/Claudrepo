# Do CLAY ao vídeo — still, prompt e conferência

O CLAY diz **onde** as coisas estão e **como a câmera anda**. Não diz o que elas são: sem
referência, o modelo inventa o pote, a mesa e o lugar. Este é o caminho que foi provado de ponta
a ponta num shot (pote de vidro numa cozinha, Seedream 5.5 e Seedance 2.6, dez/2026). É uma prova
só, sem gente em cena: tratar os números como partida, não como garantia.

## Ordem

1. **Pedir as referências antes de blocar.** Produto em foto limpa (`@img1`) e lugar/luz (`@img2`).
   Elas mudam o blocking: proporção do produto, o que há no fundo, onde ficam os móveis.
2. **A câmera enxerga a referência?** Conferir antes de gastar crédito. Uma câmera a 1,20 m com
   tilt de −18° mostrava só porta de armário; o azulejo que justificava a referência ficava acima
   do quadro. Conta rápida, câmera nivelada ou não: a parede visível vai de
   `altura + dist × tan(tilt − meia_fov)` a `altura + dist × tan(tilt + meia_fov)`, com
   `meia_fov = atan(altura_do_sensor / 2 / lente)` (Super 35 em 16:9: 7,0 mm).
3. **Contraste do hero.** Ver que cor da referência cai **atrás** dele. Tampa cobre contra madeira
   some; contra azulejo verde, lê. Resolver na altura da câmera, não no prompt.
4. **Duração que o modelo aceita.** Seedance 2.6: 4 a 30 s, em segundos inteiros. Blocar já com ela
   (4 s = 96 frames a 24 fps: `setup_cena(segundos=4)`). Limite muda: conferir no catálogo do modelo.
5. **Gate, passes, manifesto.** O fluxo normal da área 1.
6. **Still primeiro.** CLAY do frame 1 + referências viram foto. É barato, fecha o look no
   enquadramento certo e é onde se corrige material. Aprovar antes do vídeo.
7. **Vídeo de prova na resolução menor**, com todos os anexos. A final é uma geração nova, não um
   aumento da prova: detalhes podem mudar. Dizer isso.
8. **Preço antes de cada geração**, cotado com os anexos, e um sim da pessoa.

## Anexos

| Still | Vídeo |
|---|---|
| `@img1` produto | `@img1` produto |
| `@img2` lugar e luz | `@img2` lugar e luz |
| `@img3` CLAY do frame 1 (PNG) | `@img3` still aprovado |
| | `@vid1` CLAY, `@vid2` ID |

Cada anexo tem **um trabalho**, escrito no prompt: o que tirar dele e o que não tirar. Usar no
texto o nome que a plataforma usa (`image 1`, `video 1`), na ordem em que foram anexados.

## Prompt do still (inglês, JSON)

- `shot`: "Turn the grey 3D layout in image 3 into a real photograph. Keep the exact camera,
  framing, proportions and object positions of image 3. The light grey [object] is the product in
  image 1. The room is the [place] in image 2".
- `product`: forma, material, o que **não** tem (rótulo, conteúdo).
- `set`: o que cada volume do CLAY é, da frente para o fundo, com a posição no quadro. Faixa ou
  volume sem explicação vira invenção.
- `composition`: os números do manifesto. `lighting`: uma fonte, a mesma da referência.
- `negative_prompt`: "grey clay look, changed camera angle, moved objects, second [product]".

## Prompt do vídeo (inglês, texto)

Uma tomada, uma ação. Blocos, nesta ordem:

1. **References.** "Video 1 is the camera move and the exact position and size of every object.
   Follow it frame by frame. Take nothing of its grey look." / "Video 2 is only a map of what each
   shape is. Its flat colours never appear in the image:" + a legenda do manifesto. / "Image 3 is
   the finished look of the first frame."
2. **Camera.** Tipo, distância, início e fim, e o **ritmo do manifesto**.
3. **Action.** O que fica parado e o que muda por causa da câmera (reflexo, fundo visto pelo vidro).
4. **Light.** "the same from first to last frame".
5. **Last frame.** Onde o hero está, inteiro no quadro.

## O ritmo é do Blender

O prompt pediu velocidade constante e o vídeo saiu com o arranque e a parada suaves do blocking:
**quando os dois discordam, o CLAY ganhou.** Então o ritmo se decide na cena:
`ritmo_camera(shot, 'suave')` ou `ritmo_camera(shot, 'constante')`, e o manifesto escreve o que
está lá. Copiar essa palavra para o prompt.

## Conferir o que voltou

Contorno do blocking por cima do resultado, em vez de olhar um e depois o outro:

```python
contorno_na_foto('/abs/still.png', '/abs/SHOT_S01_ID_f0001.png', '/abs/conferir.png')   # carregar('referencia')
```

No vídeo, tirar início, dois do meio e fim com o ffmpeg e comparar cada um com o PNG do ID do
mesmo frame. Olhar: posição, crescimento do hero, borda da mesa e da bancada, cor do ID vazando,
objeto que surge ou some, luz que muda. No teste: hero 1 % da largura fora do centro e um pouco
maior que o bloco; resto sobre as linhas.

## O que o modelo faz mal

- **Vidro**: bonito, mas quase não entorta o fundo. Se a refração é o plano, renderizar no Blender.
- **Contagem de objeto secundário**: dois vasos viraram um. Dizer o número no `set`.
- **Proxy fino** (torneira, haste) desliza alguns centímetros. Se importa, blocar com a forma real.
