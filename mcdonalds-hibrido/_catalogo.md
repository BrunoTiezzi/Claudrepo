# Catálogo de assets — filme híbrido McDonald's

String de look: **pendente** (sai do `_mood.md`, etapa 3).

## Cenários (S)
| ID | Descrição | Blocking | Prompt EN | URL | Estado |
|---|---|---|---|---|---|
| S01 | Loja. Parede oeste: janela fosca, porta de saída, janelão com M adesivado e booths caramelo junto ao vidro. Linha de balcões: computador (pedido) + hero do estúdio (retirada), sem LED. Parede norte: só as telas de menu | `blocking/loja_S01.blend` · `CAM_S01` câmera do desenho · `CAM_S02` master wide · `CAM_S03` ângulo do frame de estúdio | `assets/S01-loja.md` | `assets/S01/ref-fotografia/` · jobs Higgsfield `368253ece53f` (master wide) e `d56aa5e2aad4` (câmera do desenho) | **aprovado com a fotografia do diretor** |
| S01 v2 | Loja, planta v2 do diretor (`refs/ref19-planta-v2.jpg`): drive-thru na janela grande da parede oeste de trás (atendente de headset de costas), 3 caixas, parede solta com 3 LEDs iguais, cozinha aberta atrás e à direita, sem sanca, bancada lisa | `blocking/loja_S01_v2.blend` · câmera do plano filmado via `cam_plate.py` (`BLEND=loja_S01_v2.blend RDIR=renders_v2`) | `plates/greybox_mc/LEIAME.md` | frame inicial `plates/greybox_mc/fundo/f00_v2_f2.png` · job Higgsfield `a7aa8c6c` (D2 sem a bancada do drive, com sacola e carro no drive) | **escolhido pelo diretor, para o cliente** |
| S01 v3 | Loja no layout do cliente (`refs/ref22-layout-cliente.webp`): parede contínua de azulejo preto com 3 painéis (McOferta, M + hambúrguer, McFlurry), vão da cozinha com moldura de inox e equipe de preto, luminárias amarelas, monitor inclinado, teto de madeira, drive-thru à esquerda | `blocking/loja_S01_v3.blend` · câmera do clipe novo: Alexa 35 Xtreme open gate, 18 mm, sensor 27,99 mm (`blocking/cam_novo_solucao.txt`) | `plates/novo_plano/LEIAME.md` | frame inicial `plates/novo_plano/f00_novo_a2.png` · job Higgsfield `df962cd3` | **aprovado pelo diretor** |
| S01 salão | Plano do copo no salão da loja (`refs/ref23-loja-salao-M.webp`): booths caramelo, totens, M adesivado no vidro da entrada, 5 figurantes desfocados (`refs/ref24-figurantes.webp`), bokeh forte, fotografia do projeto | frame filmado `plates/copo/frame_copo.png` | `plates/copo/LEIAME.md` | `plates/copo/copo_loja_d2.png` · job Higgsfield `760c5120` | **escolhido pelo diretor** |
| S01 salão 2 | Cena do cara bebendo no salão 2 (`refs/ref26-loja-salao-janelas-rua.webp`): janelões para a avenida sem logo, OSB e nogueira, banco amarelo, bancada alta, luminárias de papel, figurantes sentados; look em alta luz com névoa e contraluz | frame filmado `plates/copo/frame_copo.png` (take cropado) | `plates/copo/LEIAME.md` | `plates/copo/copo_loja2_look_h1.png` · job Higgsfield `f437342d` | **look escolhido pelo diretor** |

## Referências recebidas
| Arquivo | O que é |
|---|---|
| `refs/ref1-loja-janelao-M.webp` | loja ampla, janelão, M amarelo na porta, sofás, totens |
| `refs/ref2-parede-preta-pdv.webp` | parede de tijolo preto, janela fosca, balcões de computador, telas de menu, arco amarelo |
| `refs/ref3-balcao-estudio.png` | frame do estúdio cinza: balcão hero que será filmado |
| `refs/ref4-planta-desenhada.jpg` | planta desenhada à mão pelo diretor |
| `refs/ref5-sofas-booth.webp` | desenho dos sofás caramelo, mesas e cadeiras |
| `refs/ref6-booths-janela.png` | disposição dos booths junto ao vidro, com a mureta de madeira |
