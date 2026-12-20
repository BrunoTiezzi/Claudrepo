# S01 — Loja (placa de locação, sem gente)

**Estado:** pendente — aguardando login no Higgsfield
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
    "#CC8800 and #FFFF00 frontage": "floor-to-ceiling glass with slim white mullions, a soft overexposed street outside, and two tall glossy yellow arches standing against the glass",
    "#0066FF order counters": "four light oak pedestals with rounded corners on black plinths under one continuous white solid-surface top, black point-of-sale monitors and card terminals",
    "#00FF00 pickup counter": "light oak veneer front, white top with a thin overhang, and a lower white ledge on the customer side. Its top is empty",
    "#00FFFF menu screens": "three portrait digital menu screens, soft-focus food pictures on white, no readable text",
    "#0000CC back counter": "white and stainless steel back counter along the menu wall",
    "grey": "floor in light oak herringbone planks. Ceiling in dark charcoal acoustic tiles with warm recessed downlights. White plaster soffit above the menu wall"
  },
  "composition": "wide interior, 18mm spherical lens on Super 35, camera 1.5 m high, level, deep focus, straight verticals",
  "lighting": "late morning. Soft diffuse daylight from the frosted window and the glass frontage is the key. Warm recessed downlights fill. A thin warm LED strip glows under the counter tops. No direct sun patches",
  "color": "light oak, matte charcoal black, one yellow accent. White counter tops stay neutral",
  "texture": "photographed on a digital cinema camera, clean ungraded plate, natural material texture, slight wear on floor and counter edges, no film grain",
  "mood": "open, calm",
  "negative_prompt": "people, staff, customers, cups, paper bags, food or trays on the counters, booths, sofas, kiosks, extra furniture, readable text, watermark, flat colour patches from the colour map, warped geometry, fisheye, HDR, oversaturated colour, CGI render look, plastic surfaces"
}
```

## Decisões de material (trocar se o diretor quiser outra coisa)

- Piso em espinha de peixe de carvalho claro (ref 2), não o granilite da ref 1.
- Teto escuro com downlights (ref 1) e sanca branca só sobre a parede de menu (ref 2).
- A marca não é nomeada no prompt: os arcos amarelos vêm da imagem 4.

## Log de takes
| # | Prompt | Modelo | Parâmetros | Custo | Resultado | Estado | Justificativa |
|---|---|---|---|---|---|---|---|
