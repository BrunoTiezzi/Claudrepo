# Cena final no Blender

Para quando a imagem ou o vídeo sai do próprio Blender, sem passar por modelo de vídeo.
Scripts: `camera_viva.py`, `antes_do_render.py`, `luz.py` e `realismo.py`. Tudo junto:
`carregar('final')`.

## Ordem

1. **Medida e câmera** pelo fluxo de blocking. Errar escala aqui custa a cena toda. Se não vai haver
   PASS_ID, criar com `categoria=None`.
   **Depois, `preparar_final(amostras)`**: liga o Cycles, o AgX, o denoise e o dither, que o setup do
   blocking deixa desligados.
2. **Folha de vistas** de cada grupo novo: `folha_vistas(objs, '/abs/folha.png')`. Quatro
   ângulos numa imagem mostram objeto flutuando, torto ou atravessando outro. Leva segundos.
3. **Luz, depois material, depois uso** (`references/realismo.md`).
4. **Teste curto**: um quadro na resolução final e o tempo dele. Dizer à pessoa
   `tempo × quadros` antes de começar um vídeo.
5. **`print(relatorio_render(antes_do_render()))`**: nenhum `erro`; cada `aviso` olhado.
6. Render em **PNG ou EXR numerado**, nunca direto em MP4: se parar no quadro 180, retoma do 180.
7. `conferir_render(arquivo)` no primeiro, no meio e no último. Abrir os três.

## Render: valores de partida (Cycles)

| Uso | Amostras | Ruído | Denoise |
|---|---|---|---|
| Teste de luz | 32 a 64 | 0,1 | sim |
| Still de entrega | 1000 a 2000 | 0,01 | sim, ou limpar no grading |
| Vídeo | 256 a 512 | 0,02 | sim, conferindo se textura fina não ferve entre quadros |

View transform: AgX para foto; Standard só para ID e gráfico. O look se fecha no Resolve, então
entregar EXR quando houver grading.

## Câmera

`enquadrar(cam, objs, direcao, margem)` é conta exata: a câmera para no ponto mais perto em que
tudo cabe com a margem. A direção vai **do alvo para a câmera**. Não escolhe composição:
centraliza. Depois dela, mexer em `cam.data.shift_x/y` ou mirar fora do centro.

`tremor(shot, tipo, forca)` usa gravações de câmera real. Escala do deslocamento, medida em 1920
de largura, 35 mm Super 35:

| Tipo | Desvio médio (px) | Máximo (px) | Duração (s) | Cabe em |
|---|---|---|---|---|
| `sutil` | 4 | 9 | 15 | tripé frouxo, quase não se nota |
| `casamento` | 13 | 26 | 7 | operador experiente |
| `mao_parada` | 23 | 48 | 18 | close, observação |
| `nave` | 36 | 78 | 5 | vibração de máquina |
| `andando` | 40 | 76 | 5 | POV, acompanhar alguém |
| `janela_carro` | 58 | 135 | 7 | dentro de veículo |
| `correndo` | 94 | 204 | 3 | fuga; ciclo curto, repete visível após 3 s |
| `investigacao` | 139 | 270 | 6 | câmera nervosa, procura |
| `bicicleta` | 275 | 679 | 17 | terreno ruim; quase sempre pede `forca=.3` |

- Em lente longa o mesmo giro vira mais pixels, como na vida real. `compensar_lente=True` iguala.
- Dois shots seguidos com o mesmo tipo: mudar `inicio` (segundos) para não tremerem iguais.
- Editar o move na `CAM_Sxx_LIMPA` e chamar `tremor` de novo; `tirar_tremor(shot)` desfaz.
- Para conditioning de vídeo IA, o tremor entra no CLAY e no ID e o modelo o copia. Só usar se o
  shot é mesmo na mão. O manifesto descreve o move limpo e cita o tremor em linha própria.

## Trocar a luz depois do render

No Cycles cada luz pode sair separada, e a soma delas é a imagem:

```python
grupos_de_luz({'Sol': ['Sol', 'Reforco']})      # o que nao for citado vira um grupo por luz
arq = render_grupos('/abs/shot01_f0001.exr')
misturar(arq, {'Sol': .2, 'Abajur': (2, 1.5, 1), 'Mundo': .1}, '/abs/noite.png')
```

Um render vira versão dia, fim de tarde e noite. Vale para **intensidade e cor**. Mudar posição,
tamanho ou o que a luz atravessa pede render novo. Os grupos saem com o ruído do render (o denoise
só limpa a imagem final): medido, a diferença para um render novo cai de 6 % com 24 amostras para
1,2 % com 384. Subir um grupo muito acima de 1 sobe o ruído dele junto.

`exposicao_nas_luzes()` passa o slider de exposição para a potência das luzes. Fazer antes de
exportar ou de entregar EXR linear, que não levam o slider. Ler a lista do que ficou de fora.

## Material: o que mais erra

- Cor base entre 0,02 e 0,9. Preto 0 e branco 1 não existem em objeto e matam o reflexo.
- Metal: `Metallic` 0 ou 1, nunca no meio. O que varia é a rugosidade.
- Mapa de rugosidade, metal e normal em **Non-Color**. Só a cor é sRGB.
- Escala da textura em metros: repetições = tamanho da superfície ÷ tamanho real da textura.
- Achar o node pelo `type`, não pelo nome: o nome muda com o idioma da interface.

## Recriar uma foto com forma e textura precisas

"Madeira escura, vinil amarelo" dá uma sala parecida. Para dar **aquela** sala, medir e descrever:

- **Forma em números**: módulos, vãos, raio de canto, onde há vivo e costura, que peça passa na
  frente de qual. Largura irregular se lista uma a uma (painéis: 28,5 / 13 / 31 cm...), porque é a
  irregularidade que o olho reconhece.
- **Material em cinco itens**: cor, desenho (direção e escala do veio), relevo, brilho (como o
  reflexo se deforma) e uso (onde gastou). Faltou um, sai plástico.
- **Cor da foto não é cor base.** O pixel já vem com luz e grading. Serve de alvo para o render
  pronto; como `Base Color`, a luz conta duas vezes. Amostrar claro, meio e sombra.
- **Fechar a forma antes do material.** Volumes com o contorno sobre a foto, formas finais, depois
  um close de cada material ao lado do mesmo recorte da foto, e só então a luz.
- **O que não entra**: dizer. Tomada, rodapé, grade de ar e porta aparecem sozinhos.
- Foto pequena já perdeu o detalhe fino: o material se faz pelo que ele é, não pelo pixel.

Medir: `references/reconstrucao.md`. Comparar depois: `comparar_foto.py`.

## O que decide se dá para ficar no Blender

| Fica no Blender | Ainda compensa ir para o modelo de vídeo |
|---|---|
| produto, objeto rígido, embalagem | rosto em close, pele, cabelo |
| interior, arquitetura, cenário | gente atuando e falando |
| move de câmera exato, texto e marca legíveis | multidão, animal |
| várias versões da mesma cena | respingo e tecido complexos com prazo curto (servir num copo: `references/liquidos.md`) |

Dizer isto à pessoa no começo, não depois do render.

## Limites

Grupos de luz: só Cycles. `misturar` lê apenas EXR sem compressão gravado por `render_grupos`.
`antes_do_render` não simula material que escolhe imagem por node, nem mede ruído ou gosto.
