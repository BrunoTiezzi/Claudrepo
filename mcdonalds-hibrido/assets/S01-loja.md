# S01 — Loja (placa de locação, sem gente)

**Estado:** aprovado (master wide 13b + câmera do desenho)
**Motor:** Higgsfield · Nano Banana Pro (`nano_banana_pro`) — composição por várias referências
**Formato:** 16:9, 2K

## Leitura das referências

- **Luz** — high-key de dia. Key difusa vinda dos vidros (janela fosca e fachada), sem sol
  direto; fill quente dos downlights embutidos (~3000 K); fita de LED sob o tampo dos balcões.
- **Lente** — esférica (bokeh circular na ref 3), grande-angular nas refs 1 e 2, foco profundo,
  câmera nivelada à altura do olho.
- **Cor** — três famílias: carvalho claro/caramelo, preto-carvão fosco, amarelo da marca como
  acento. Branco dos tampos como neutro.
- **Textura** — digital limpo, de fotografia de arquitetura. A ref 3 é material de set ainda
  sem grade. **Sem grão queimado na placa**: grão e halation entram na pós, junto com o filmado.

## Slots (ordem de upload = número da imagem)

| # | Arquivo | Função |
|---|---|---|
| 1 | `blocking/renders/SHOT_S02_CLAY_f0001.png` | geometria e câmera — o layout a manter |
| 2 | `blocking/renders/SHOT_S02_ID_f0001.png` | mapa de cores do mesmo quadro, só para separar os volumes |
| 3 | `refs/ref2-parede-preta-pdv.webp` | materiais: tijolo preto, janela fosca, porta, balcões de computador, telas de menu, piso |
| 4 | `refs/ref1-loja-janelao-M.webp` | materiais: fachada de vidro com os arcos amarelos, teto escuro com downlights |
| 5 | `refs/ref3-balcao-estudio.png` | material do balcão de retirada (madeira + tampo branco) |

Para o ângulo da câmera do desenho, trocar as imagens 1 e 2 por `SHOT_S01_*` e a linha de
composição por `35mm, camera 1.22 m high`. O resto do prompt fica idêntico.

## Prompt (EN) — master wide, CAM_S02

```json
{
  "task": "Turn the grey 3D blocking render in image 1 into a photographed fast-food restaurant interior. Keep the camera position, lens, perspective and the place, size and proportion of every volume exactly as in image 1. Do not add, remove or move any wall, counter, door or window.",
  "reference_use": {
    "image 1": "geometry and camera, the layout to keep",
    "image 2": "colour map of the same view, used only to tell the volumes apart. None of its flat colours appear in the result",
    "image 3": "materials for the black tile walls, the frosted window, the exit door, the order counters, the menu screens and the floor. Ignore its layout",
    "image 4": "materials for the glass frontage with the two yellow arches and for the dark ceiling with recessed downlights. Ignore its furniture and its layout",
    "image 5": "material of the pickup counter only: light oak veneer front and white top. Ignore the person, the paper bag and the grey studio background"
  },
  "volumes": {
    "#FFAA00 walls": "matte black rectangular ceramic tile in a stacked bond, thin grout lines",
    "#FFD966 window": "frosted glass window in a slim dark frame with a deep reveal, glowing with soft daylight, a small potted peace lily on the sill",
    "#FF6600 door": "aluminium-framed glass exit door",
    "#CC8800 and #FFFF00 frontage": "floor-to-ceiling glass with slim white mullions and a soft overexposed street outside. Two tall yellow arches are a flat, slightly translucent vinyl decal applied on the glass, with no thickness and no base on the floor",
    "#0000CC seating": "a row of four small two-seat tables near the glass: square light wood top on a slim black central leg, chairs with light wood seat and back on thin black metal legs, all empty",
    "#0066FF order counters": "four light oak pedestals with rounded corners on black plinths under one continuous white solid-surface top, black point-of-sale monitors and card terminals",
    "#00FF00 pickup counter": "light oak veneer front, white top with a thin overhang, and a lower white ledge on the customer side. Its top is empty",
    "#00FFFF menu screens": "three portrait digital menu screens on the black tile wall, soft-focus food pictures on white, no readable text. The wall under them is bare tile down to the floor",
    "grey": "floor in light oak herringbone planks. Ceiling in dark charcoal acoustic tiles with warm recessed downlights. White plaster soffit above the menu wall"
  },
  "composition": "wide interior, 18mm spherical lens on Super 35, camera 1.5 m high, level, deep focus, straight verticals",
  "lighting": "late morning. Soft diffuse daylight from the frosted window and the glass frontage is the key. Warm recessed downlights fill. No LED strips under the counter tops. No direct sun patches",
  "color": "light oak, matte charcoal black, one yellow accent. White counter tops stay neutral",
  "texture": "photographed on a digital cinema camera, clean ungraded plate, natural material texture, slight wear on floor and counter edges, no film grain",
  "mood": "open, calm",
  "negative_prompt": "people, staff, customers, cups, paper bags, food or trays on the counters, LED strip glow under counters, cabinets or sink on the menu wall, three-dimensional arches, booths, sofas, kiosks, readable text, watermark, flat colour patches from the colour map, warped geometry, fisheye, HDR, oversaturated colour, CGI render look, plastic surfaces"
}
```

## Decisões de material (trocar se o diretor quiser outra coisa)

- Piso em espinha de peixe de carvalho claro (ref 2), não o granilite da ref 1.
- Teto escuro com downlights (ref 1) e sanca branca só sobre a parede de menu (ref 2).
- A marca não é nomeada no prompt: os arcos amarelos vêm da imagem 4.

## Pedidos do diretor já aplicados

- Balcão hero **sem fita de LED**. Para os dois ângulos baterem, tirei também a dos balcões
  de computador (a ref 2 não tem). Volta se o diretor quiser.
- **Sem armários nem pia** na parede de menu: tijolo preto até o chão, só com as telas.
- O **M é adesivo** aplicado no vidro, não objeto 3D.
- **Booths junto ao janelão do M**, como em `refs/ref6-booths-janela.png`: mureta de madeira
  ao longo do vidro e booths caramelo perpendiculares a ele, cada mesa entre dois bancos de
  encosto alto. O M continua visível no vidro por cima dos encostos.

O prompt acima já descreve esse estado final, para uma geração do zero. Os takes abaixo
chegaram nele por edição sucessiva do take 1.

## Referência de fotografia refinada — Seedream 5.5

Graybox com o balcão hero alongado + loja aprovada (materiais) + referência de fotografia do
diretor (`refs/ref7-fotografia-mesa.webp`, `refs/ref8-fotografia-close.webp`).

**Leitura da referência de fotografia:** luz de dia quente e suave entrando pelas janelas,
contraste baixo com sombras levantadas, ar limpo (o diretor achou a névoa excessiva), halation nas áreas claras.
Lente esférica com pouca profundidade de campo e bokeh redondo. Paleta âmbar e mel na pele e
na madeira, verde-azulado nas sombras e no figurino, acentos de vermelho. Grão fino de 35 mm e
filtro de difusão leve: comercial europeu contemporâneo, não catálogo.

| Arquivo | Ângulo | Job | Estado |
|---|---|---|---|
| `assets/S01/ref-fotografia/S01_seedream_master-wide_v2.png` | CAM_S02, 18 mm | `368253ece53f` | em revisão — névoa reduzida |
| `assets/S01/ref-fotografia/S01_seedream_camera-desenho_v3.png` | CAM_S01, 35 mm | `d56aa5e2aad4` | em revisão — balcão sai de quadro, névoa reduzida |

## Aprovados

| Arquivo | Ângulo | Job | Conteúdo |
|---|---|---|---|
| `assets/S01/S01_master-wide_take10b.png` | CAM_S02, 18 mm | `508c62d25fca` | **aprovado**: M adesivado, booths perpendiculares ao vidro, sem LED, sem armários |
| `assets/S01/S01_camera-desenho_take3.png` | CAM_S01, 35 mm | `d502e69abb06` | **aprovado**: câmera do desenho, ao longo dos balcões (o M e os booths ficam fora do quadro) |

Os arquivos dos takes intermediários foram apagados da pasta; continuam na conta Higgsfield
pelo job listado no log.

## Log de takes

Todos em Nano Banana Pro, 16:9, 2K (2752×1536), 1 variação, 2 créditos cada (Seedream 5.5: 1,5) — 37,5 no total.
Conta Higgsfield confirmada pelo diretor como a da newfactory.

| # | Ângulo | Job | Entrada | O que pede | Estado | Justificativa |
|---|---|---|---|---|---|---|
| 1 | master wide | `8ca8585a149c` | clay + ID S02, refs 2, 1, 3 | prompt JSON completo (versão com bancada de fundo, LED e arcos 3D) | recusado | diretor pediu sem LED no hero e sem armários/pia |
| 2 | câmera do desenho | `9fc61c7e46ed` | clay + ID S01, take 1, ref 3 | mesmo prompt, materiais puxados do take 1 | recusado | mesmos pedidos |
| 3 | master wide | `49cb77a37db9` | take 1 | edição: tirar armários, bancada inox, pia; tirar LED do hero | superado | M ainda era objeto 3D |
| 4 | câmera do desenho | `b8d8c8eb7ed5` | take 2 | edição: tirar armário à direita; hero sem LED | superado | LED ainda nos balcões de computador |
| 5 | master wide | `94cedc02fe2b` | take 3, ref 1 | edição: arcos viram adesivo plano no vidro | em revisão | `S01_master-wide_take3.png` |
| 6 | câmera do desenho | `d502e69abb06` | take 4 | edição: tirar LED dos balcões de computador | em revisão | `S01_camera-desenho_take3.png` |
| 7 | master wide | `bfe00c1d6ad3` | take 5, ref 1 | edição: fileira de 4 mesas de 2 lugares junto ao vidro do M | em revisão | `S01_master-wide_take4.png` |

| 8 | master wide | `638070af1143` | take 5, clay S02 com sofá, ref 5 | edição: sofá corrido encostado no vidro, mesas na frente, cadeira do lado do salão | em revisão | mobiliário certo, mas o sofá saiu perpendicular ao vidro — `S01_master-wide_take5.png` |
| 9 | master wide | `12e251ffd925` | take 5, ref 5 | mesma edição, orientação descrita pelo quadro (da esquerda para a direita, logo abaixo do M) | em revisão | saiu perpendicular de novo — `S01_master-wide_take6.png` |

| 10 | master wide | `4ad2d0a9e2b9` | clay S02 com sofá corrido, take 5, ref 5 | geração do zero a partir do clay: sofá de costas para o vidro | recusado | o diretor esclareceu que queria booths como na ref 6, não sofá corrido |
| 11 | master wide | `2394e7de164d` | clay S02 com booths, take 5, ref 6 | geração do zero a partir do clay com booths | recusado | o modelo trocou a loja inteira (outra sala, texto legível no menu, sem os balcões) |
| 12 | master wide | `dcc5f09c2a02` | take 5, ref 6 | edição: mureta no vidro + 2 booths perpendiculares ao vidro, costas com costas | recusado | os bancos saíram paralelos ao vidro; o diretor quer perpendiculares, como no blocking |

| 14 | master wide | `518cb1d14f50` | graybox S02 + loja aprovada | primeira leitura de fotografia (Nano Banana Pro, Vision3 250D) | superado | feito antes de alongar o balcão |
| 15 | câmera do desenho | `c57a95b176bf` | graybox S01 + takes aprovados | idem | superado | idem |
| 16 | master wide | `ae6b94f6976d` | graybox S02 com balcão longo, take 13b, refs 7 e 8 | Seedream 5.5 com a fotografia do diretor | superado | névoa demais, segundo o diretor |
| 17 | câmera do desenho | `91ab113ea7d6` | graybox S01 com balcão longo, take 6, refs 7 e 8 | idem | recusado | copiou o enquadramento do take antigo e mostrou o início do balcão |
| 18 | câmera do desenho | `c3411d6961b6` | graybox S01 com balcão longo, take 16, refs 7 e 8 | idem, sem o take antigo como referência | superado | balcão certo, mas névoa demais |

| 19 | master wide | `368253ece53f` | take 16 | Seedream 5.5, edição: tirar quase toda a névoa, sem fachos de luz no ar | **em revisão** | `S01_seedream_master-wide_v2.png` |
| 20 | câmera do desenho | `d56aa5e2aad4` | take 18 | idem | **em revisão** | `S01_seedream_camera-desenho_v3.png` |

Observação: gerar do zero a partir do clay troca a loja; editar o take aprovado preserva tudo.
| 13a | master wide | `dcf766f61aad` | take 5, clay S02 com booths perpendiculares, ref 6 | edição: booths perpendiculares ao vidro, orientação descrita pelo que a câmera vê (painel lateral, mesa de perfil) | recusado | booths grandes demais, tampavam a parte de baixo do M |
| 13b | master wide | `508c62d25fca` | idem (segunda variação) | idem | **aprovado** | escolhido pelo diretor: booths junto ao vidro, M inteiro visível — `S01_master-wide_take10b.png` |

Para os próximos ajustes deste asset, editar o take 5 (`94cedc02fe2b`), a última base aprovada
sem mobiliário, com o clay de booths como guia de posição.

Observações do take 7: a fileira de mesas saiu **perpendicular** ao vidro, avançando para o
salão, e não paralela a ele como está no blocking; e o enquadramento fechou um pouco em
relação ao take 5. Decidir com o diretor qual disposição vale antes de travar.
