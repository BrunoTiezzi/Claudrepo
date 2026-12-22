# Plate greybox_mc — balcão filmado no estúdio

- Arquivo: `greybox_mc.mp4` (enviado pelo diretor), 1920×1080, 24 fps, 84 frames, 3,5 s, H.264 + áudio AAC.
- Plano contínuo, sem corte. Câmera baixa, à altura do balcão, avança ao longo dele e desliza para a direita.
- Ação: saco com o M sobre o balcão, funcionário de costas atrás dele. Uma mão tira o saco (0,3–1,2 s),
  a mão do funcionário põe um copo de bebida laranja no balcão (1,0–2,0 s), a mão do cliente
  pega o copo e leva em direção à câmera (2,5–3,5 s).
- Fundo a substituir: parede cinza-azulada do estúdio e o quadrado branco (fonte de luz).
- Fica: balcão real (madeira + tampo branco), saco, funcionário, mãos, copo.
- Frames-chave para o teste de fundo: `key_01.png` (frame 0, wide) e `key_02.png` (frame 60, close do copo).

## Conflito com o blocking

O balcão real tem cerca de 2 m e a ponta dele aparece nos primeiros frames. O balcão hero do blocking
foi alongado para 4 m a pedido do diretor. Neste plano vale o balcão filmado; o fundo não pode
prolongá-lo.

## Fundo novo — frames de teste (Seedream 5.5)

Arquivos em `fundo/`. Créditos: 1,5 por imagem.

| Arquivo | Job | Base | O que pede | Estado |
|---|---|---|---|---|
| `f38_fundo_a.png` | `47f3fdd95324` | frame 38 + loja aprovada + refs 7 e 8 | fundo da loja + fotografia | recusado |
| `f38_fundo_b.png` | `142a2a3f2e15` | idem | idem | **aprovado** pelo diretor (referência de look) |
| `f00_fundo_a.png` / `_b` | `2e576f26f799` / `d19257cc2803` | frame 0 + f38 B | mesmo fundo no primeiro frame | recusados: enquadramento mais fechado e braço inventado |
| `f00_fundo_c.png` / `_d` | `f81435c35fae` / `cfb5a02b24d1` | frame 0 + f38 B | enquadramento exato, sem braço | superados: ponta do balcão aparecia |
| `f00_balcao_e.png` / `_f` | `eeb9f3e849fb` / `090403d528df` | f00 C | balcão prolongado para fora de quadro à direita | superados: faltavam as telas |
| `f00_menu_g.png` / `_h` | `f4a096912aef` / `3197b81f7e6e` | f00 E + master wide aprovado | + três telas de menu acesas | superados pela nova planta |
| `f00_figuracao_i.png` / `_j` | `80ba60de6e1c` / `b135b00fce3c` | f00 G + master wide + ref 7 | parede da janela mais longe, porta à vista, figurantes | **I escolhida pelo diretor** (o saco e o funcionário saíram um pouco do lugar do plate) |
| `f00_figuracao_k.png` / `_l` | `90f33ca57711` / `9e64b9a3bf4f` | f00 G + f00 J | mesmo fundo, primeiro plano travado | não escolhidos |
| `f00_atendente_m.png` / `_n` | `67fb21fd1560` / `21e8de1acb0b` | f00 I + ref 9 (uniforme) | tirar um cliente, pôr atendente uniformizado nos computadores | recusados: atendente ficou do lado do cliente |
| `f00_atendente_o.png` / `_p` | `b2a894c115ac` / `e9cb93988fe4` | f00 M + ref 9 | atendente atrás dos computadores, de frente para a cliente | P aprovada pelo diretor, mas **não bate** com o frame 0 filmado (vem da I) |
| `f38_planta_nova_c.png` / `_d` | `ee3d4c26d0be` / `f4a5d3d36761` | f38 B + f00 P | frame do copo com a planta nova e a figuração da P | descartados pelo diretor (não usar frame do meio, para não impor perspectiva) |
| `f00_alinhado_q.png` / `_r` | `2af9f0c29fdc` / `e5cd5f231bba` | f00 K + f00 P + ref 9 | fundo e figuração da P sobre o enquadramento exato do frame 0 | **em revisão** — alinhados com o frame 0 filmado |

## Vídeo — teste Kling 3.0 Omni Edit

- `video/kling_teste_fundo.mp4` — job `8b3f67bda767`, 6 créditos. Fonte: o plate + a P como referência.
- Resultado: fundo trocado o plano inteiro, a loja se mantém coerente com o movimento, a ação
  (saco, mãos, copo) preservada.
- Problemas: a ponta do balcão continua aparecendo no início (o Kling não prolongou o balcão);
  saiu com 81 frames (3,375 s), 3 a menos que o plate; usou a P, que não está alinhada.

## SwitchX

Entradas em `switchx/` — ver `switchx/LEIAME.md`.

O balcão filmado termina dentro do quadro no início do plano. A extensão pintada nos frames
precisa se manter em todos os frames do vídeo enquanto essa ponta estiver em quadro.

## Vídeo inteiro — orçamento (Higgsfield, 3,5 s)

- Kling 3.0 Omni Edit (`kling_video_edit`, pro): 6 créditos.
- Seedance 2.5 video edit (1080p, bitrate alto, sem áudio): 80 créditos.

## Vídeo — teste Seedance 2.6 (video edit)

- `video/seedance26_teste_fundo.mp4` — job `c8c2a5218bbc`, 64 créditos. Fonte: o plate + Q + locação sem primeiro plano Q.
- Resultado: fundo estável durante o movimento, ação preservada e o balcão prolongado até sair de
  quadro à direita (a ponta não aparece).
- Problemas: saiu com 97 frames (4,04 s), meio segundo a mais que o plate; e herda a geografia
  errada dos frames Q/R (balcão de pedido solto atrás, fora da linha do balcão hero).

## Câmera do plano filmado casada no blocking (`blocking/solve_cam.py`, `cam_plate.py`)

Resolvida a partir de quatro pontos do balcão real no frame 0: câmera a ~1,2 m do chão, do lado do
cliente, olhando a 45° para a linha do balcão; balcão real com ~2,85 m. A lente não fica definida
só pelo frame (18 a 35 mm dão erro de 10 a 16 px); usada 24 mm. Sobreposição em
`blocking/renders/VALID_PLATE_f0_sobreposto.png`.

O que essa câmera vê com a planta do diretor (`blocking/renders/PLATE_f0_fundo_CLAY.png` / `_ID`):
atrás do balcão, no lugar do quadrado branco, fica a parede de menu com as três telas; os balcões
de computador, lado a lado com o hero, só entram na borda esquerda; a parede da janela e da porta
fica fora de quadro, à esquerda.

## Blocking do frame inicial (Blender, câmera casada) — fiel à realidade

O diretor escolheu ser fiel à geografia real: o fundo deste plano segue o que a câmera filmada vê
na planta dele. `blocking/cam_plate.py` (câmera de `solve_cam.py`, 24 mm, 1,23 m, yaw 45°) gera:

- `blocking/renders/PLATE_f0_completo_CLAY.png` / `_ID.png` — o quadro inteiro: balcão real de 2,85 m
  (`#66FF00`), saco (`#4488FF`) e funcionário (`#990033`) projetados nas posições do frame 0, parede de
  menu com as telas (`#00FFFF`) atrás, balcões de computador (`#0066FF`) entrando pela esquerda, sanca
  e teto, janela (`#FFD966`) na borda esquerda.
- `blocking/renders/PLATE_f0_completo_sobreposto.png` — o clay sobre o frame 0 filmado.
- `blocking/renders/PLATE_f0_fundo_CLAY.png` / `_ID.png` — só o fundo (sem balcão, saco e funcionário).

Os balcões de computador agora ficam lado a lado com o hero (vão de 0,85 m), como no desenho; com a
parede oeste afastada, sobra uma passagem de 2,6 m entre eles e a parede.

## Profundidade: cozinha atrás do balcão (blocking)

Pedido do diretor: dar profundidade ao plano. A parede de menu ganhou um vão de 5,4 m (x 3,6 a 9,0,
até 2,4 m de altura) para uma cozinha de 3,7 m de fundo. Dentro (`cozinha`, `#4488FF`): passa-prato
inox no vão com prateleira aquecida, ilha de montagem no meio, linha quente com coifa no fundo,
dois funcionários (`fig_cozinha_1`, `fig_cozinha_2`). As telas continuam na parede, à esquerda do vão.

No frame 0 (`PLATE_f0_completo_*`), a cozinha entra à direita, atrás do funcionário, com o fundo a
~6 m dele; as telas seguem no centro. Os funcionários da cozinha ficam escondidos pelo passa-prato
e pela ilha neste ângulo.

Ajuste pela ref 10 (`refs/ref10-cozinha-vao.webp`): o vão virou uma abertura emoldurada de 4 m (x 3,6 a 7,6),
com peitoril a 1,0 m e topo a 2,3 m, bancada de apoio do lado da equipe e prateleira aquecida no vão.

## Frame inicial fotográfico com a cozinha (Seedream 5.5, a partir do blocking casado)

| Arquivo | Job | Base | O que pede | Estado |
|---|---|---|---|---|
| `fundo/f00_cozinha_a.png` | `9c84b62a7a81` | frame 0 + clay/ID casados + Q + master wide + ref 9 | fundo pela geografia real, cozinha atrás | recusado: apagou o funcionário |
| `fundo/f00_cozinha_b.png` | `c659e684313a` | idem | idem | alinhado; ponta do balcão ainda aparece |
| `fundo/f00_cozinha_c.png` / `_d` | `122a4360871b` / `f1dd32ac81fa` | cozinha B | balcão prolongado até sair de quadro | **em revisão** — alinhados com o frame 0 |

## Frame inicial — cozinha aberta + balcão contínuo + tela M / luminárias (20/12)
- Blocking: cozinha aberta até o chão, sem bancada inox; balcão hero estendido (LEXT 2.5) — `blocking/renders/PLATE_f0_completo_CLAY/ID.png` (Higgsfield ff91dbb2 / 90e22a78).
- Refs novas do diretor: `refs/ref12-tela-M.png` (b6e56278), `refs/ref13-luminaria-telas.png` (411a35c6).
- E1/E2 (Seedream 5.5, base c659e684): cozinha aberta + pendentes amarelos + tela inclinada + tela M — jobs 413f257b / 139a123c. Balcão ainda terminava em quadro.
- F1/F2 (Seedream 5.5, sobre E1/E2): balcão hero sai de quadro à direita — jobs f292bdd4 / 4617ee24. Overlay com frame 0 alinhado (`f00_cozinha_f_overlay.jpg`).
- Atenção vídeo: no plate o balcão real termina em quadro; o video_edit precisa pintar a continuação por cima da quina real.
- G1/G2 (sobre F1/F2): sem luminárias amarelas, telas de sanduíche viram o LED azul com o M (ref12), luz/cor pela `refs/ref14-fotografia-loja-caixa.webp` (ca5ff11e) — jobs 2a7a2d6c / 6e41a75f. O sol da janela ficou fraco.
- H1/H2 (sobre G1/G2): sol quente da janela de volta + saturação/cores da ref14 — jobs 3d7b01db / 8ff8080e. Overlay alinhado (`fundo/f00_cozinha_h_overlay.jpg`).

## Vídeo — Seedance 2.6 video_edit com H1 (20/12)
- 1ª tentativa (job d31e82a0) com H1 como referência: recusada pela moderação ("pode conter pessoa real", o homem do frame).
- Plate limpo sem o homem e o saco: `fundo/f00_cozinha_h1_limpo.png` (job 43f0cf98) — usado como referência.
- 2ª tentativa (job 08ec3c96, 1080p, bitrate alto, sem áudio): `video/seedance26_H1_fundo.mp4`, 97 frames / 4,04 s.
- O modelo esticou o tempo de forma uniforme (≈1,155×). Conformado para 84 frames / 3,5 s: `video/seedance26_H1_fundo_84f.mp4`. Overlay frame a frame com o plate bate (mão, copo, balcão) nos frames 28, 56 e 83.
- Problemas: a quina final do balcão hero ainda aparece nos primeiros ~20 frames (antes da câmera entrar); no frame 0 o saco está ~15 px à esquerda do filmado. O primeiro plano (mão, copo, homem) é regerado pelo modelo, não são os pixels do plate.
- SwitchX atualizado para H1: `switchx/primeiro_frame_H1.png` + `switchx/locacao_sem_primeiro_plano_H1.png`; Q/R antigos em `switchx/_antigo_Q_R/`.
- v2 (job 08ec3c96 → refeito como 26c0d45e, mesma config, prompt com prioridade para a quina): `video/seedance26_H1_fundo_v2.mp4` (97 frames) e conformado `video/seedance26_H1_fundo_v2_84f.mp4` (84 frames / 3,5 s). O balcão hero sai de quadro à direita desde o frame 0 — quina resolvida. Overlay com o plate (`video/seedance26_H1_fundo_v2_overlay.jpg`): frames 28–83 batem; nos primeiros ~18 frames o homem e o saco ficam até ~15–20 px fora da posição filmada (primeiro plano regerado pelo modelo).

## Feedback do cliente (21/12) — drive-thru, sem sanca, cozinha menor, bancada lisa
- Anotação do cliente: `refs/ref15-feedback-cliente.webp`; drive-thru por dentro: `refs/ref16-janela-drive.png` (recorte) e `refs/ref17-drive-thru-completo.webp` (fe69d426).
- Blocking (`blocking/loja_S01.py`): sanca removida; abertura do drive-thru na parede norte à esquerda das telas (x 0,3–1,8, z 0,95–2,25) com salinha rasa atrás (bancada de inox, janela para a rua, telinhas, monitor pendurado, figurante); telas 0,8 m para a direita; vão da cozinha de x 3,6 para 4,6; parede oeste da cozinha de x 1,0 para 2,0. Paleta ampliada (prop, arquitetura, personagem); saco filmado passa a #66CCFF.
- Renders novos: `blocking/renders/PLATE_f0_completo_CLAY/ID.png` (ca27ba79 / a6e682b7).
- I1/I2 (Seedream 5.5 sobre H1, mesma fotografia, bancada lisa): jobs af3b59b5 / 6dbb07ae. Overlay alinhado (`fundo/f00_drive_i_overlay.jpg`). O vão da cozinha ficou mais estreito do que no blocking (vira quase uma porta).
- Ajuste do diretor: drive-thru mais à esquerda (abertura x −1,6 a −0,1, perto do canto) e vão da cozinha sem fim à direita (KX1 = XE, sai de quadro). Clay novo: 47cdb0b3.
- J1/J2 (Seedream 5.5 sobre I1): jobs 3b04e3ee / 4dbeb11e. Overlay `fundo/f00_drive_j_overlay.jpg`: **J2 alinhada** com o frame 0; J1 deslocou o saco ~60 px para a direita (descartada para o vídeo).
- K1/K2 (Seedream 5.5 sobre J2): atendente de costas com headset no drive-thru — jobs 94bb81a8 / 57ba8058. Alinhadas com o frame 0 (`fundo/f00_drive_k_overlay.jpg`, detalhe em `fundo/f00_drive_k_detalhe.jpg`). K1: camisa vermelha lisa; K2: M amarelo nas costas.
- Diretor: atendente do drive ficou falso (descartado, proxy `fig_drive` removido); abertura do drive vai do canto (junta com a janela oeste, que agora vai até o canto: JY1 = YN) até o chão, ligada aos caixas. Clay: dd4ede37.
- L1/L2 (sobre J2): jobs ba09770d / f6607485 — o modelo abriu um vão novo até o chão, mas manteve a janelinha do drive separada (não atende).
- M1/M2 (sobre L2, pedido de vão único): jobs 9aabc0ed / 66ab6991. Um vão largo da janela da esquerda até as telas, até o chão, com a área do drive (inox, janelas para a rua, telinhas) ao fundo; alinhadas com o frame 0 (`fundo/f00_drive_m_overlay.jpg`). M1 tem um pilarzinho no meio do vão; M2 é o vão mais limpo.
- Diretor: o vão ficou com o drive duplicado; "não edita, refaz no Blender", copiando a lógica de `refs/ref18-drive-logica.webp` (0389386f). Blocking: janela única do drive na parede oeste da salinha (fachada) com um par de telinhas e bancada de inox; dois monitores pendurados na verga em frente ao vão; mesa de inox avançando para o fundo. Clay/ID: e293f15f / caf17d28. (Edições sobre a M2 — jobs 8dd624c5 / b8d71d38 — descartadas.)
- N1/N2 (Seedream 5.5, geometria pelo clay, look da J2): jobs df4e72ea / a20a45a7. N1 sumiu com o saco e duplicou o drive (descartada). N2: drive com uma janela só; fica uma faixa de parede entre a janela da esquerda e o vão; saco ~25 px à direita do filmado (`fundo/f00_drive_n_overlay.jpg`).
- Cliente/diretor (entendimento final): não existe salinha nem cozinha extra. A janela que sempre existiu sai da parede oeste e vai para a parede norte, à direita dos caixas, um pouco maior (x −0,9 a 1,5, z 0,9–2,5), e vira a estação do drive-thru: vidro de correr, bancada de inox por dentro, telinha em cima, atendente de costas com headset (proxy `fig_drive`). Parede oeste agora fechada da porta até o canto; parede norte volta a ser inteira fora a janela do drive. Blocking renderizado (`blocking/renders/PLATE_f0_*`); frame ainda não gerado.
- Atenção: o conector do Higgsfield passou a apontar para outra conta (workspace privado, plano Ultra, 3006 créditos), não a da newfactory usada até aqui. Nada foi gerado nela.
- Correção do diretor: a janela **continua na parede oeste**, só anda para a direita (rumo ao canto norte) e fica um pouco maior (y 1,4–3,5, z 0,9–2,5). É ela a estação do drive-thru: vidro de correr, bancada de inox por dentro, telinha em cima, atendente de costas com headset. Parede norte de novo inteira. `blocking/renders/CHECK_drive_estacao.jpg`.
- O1/O2 (Seedream 5.5 sobre J2 + clay da janela oeste movida, na conta Higgsfield conectada agora — workspace privado Ultra): jobs a78e93b4 / e5d202bd. Parede do fundo lisa de novo; janela da parede oeste mais perto do canto, maior, como janela do drive com telinha e atendente de costas com headset. Alinhadas com o frame 0 (`fundo/f00_drive_o_overlay.jpg`).

## Versão 2 da planta (21/12) — `refs/ref19-planta-v2.jpg`
- Cena nova `blocking/loja_S01_v2.py` → `loja_S01_v2.blend`, renders em `blocking/renders_v2/` (a v1 segue em `loja_S01.py`). `cam_plate.py` agora aceita `BLEND=` e `RDIR=`: `BLEND=loja_S01_v2.blend RDIR=renders_v2 LEXT=2.5 python3 cam_plate.py -- 8.66 -1.76 1.23 92.0 45.3 24`.
- Planta: área de trás mais larga a oeste (parede em x −1,1) com a janela grande do drive-thru (y 0,8–3,6) + bancada, telinha e atendente de costas com headset; degrau da parede na linha dos caixas; salão com porta e janelão com M na parede em x −0,2; 3 caixas; parede solta dos LEDs (x 0,55–4,3, y 2,45–2,75) com 3 telas; cozinha aberta atrás (fundo em y 4,6) e à direita; parede leste fora de quadro.
- Diretor: os 3 LEDs têm que ser **iguais** (mesmo tamanho, mesmo conteúdo, todos acesos) — `refs/ref20-leds-diferentes-erro.webp` mostra o erro (tela da esquerda apagada).
- Geração v2 disparada na conta Higgsfield conectada agora (workspace privado Ultra), antes do diretor pedir para esperar a troca de conta: jobs d9991ff7 / 909a6a2f (Seedream 5.5, ~3 créditos). Próximas gerações só na conta que o diretor indicar.
- Higgsfield via CLI (`higgsfield`, conta newfactory, workspace a0195632). Uploads: O2 d05a5677, clay v2 0312a4f9, ref18 851cb06c.
- V2-A/V2-B (Seedream 5.5, 2k): jobs 1ae7433b / f7dba03e. Alinhadas com o frame 0 (`fundo/f00_v2_overlay.jpg`). **V2-B tem os 3 LEDs iguais**; V2-A repetiu a tela da esquerda apagada. Nas duas o modelo manteve a moldura de inox no vão da cozinha (a ponta solta da parede dos LEDs não ficou legível).
- Diretor confirmou o blocking v2 (`blocking/renders_v2/CHECK_v2.jpg`) como correto.
- V2-C1/C2 (edição da V2-B pedindo cozinha aberta): jobs 4d89b767 (+ par). C1 abriu a cozinha do chão ao teto com a ponta da parede de azulejo; C2 manteve a moldura. Alinhadas (`fundo/f00_v2_c_overlay.jpg`).
- V2-D1/D2 (gerado a partir do clay v2 como geometria, V2-B só como fotografia): jobs a2bff27e / 1fec45f3. Seguem a planta: parede solta dos LEDs com a ponta aparente, 3 LEDs iguais, cozinha atrás com coifa e linha quente, drive-thru à esquerda. **D2 é a mais fiel à planta.** Saco menor e homem ~15 px deslocados em relação ao filmado (`fundo/f00_v2_d_overlay.jpg`).
- **Diretor escolheu a V2-D2** (`fundo/f00_v2_d2.png`, job 1fec45f3) e enviou ao cliente. Aguardando o retorno do cliente antes do Seedance.
- Diretor: tirar a bancada de inox na frente do atendente do drive (`refs/ref21-d2-tirar-inox-drive.png`). Removida do blocking v2 (`drive_estacao` sem a bancada) e da D2: V2-E1/E2, jobs 54377847 / e3ae2c7e. O resto do quadro ficou igual à D2 (diferença média 0,9/255 fora do drive). Conferência: `fundo/f00_v2_e_check.jpg`.
- **Diretor escolheu a V2-E1** (`fundo/f00_v2_e1.png`, job 54377847) — D2 sem a bancada de inox no drive. É o frame que vai para o cliente e a referência para o Seedance.
- Diretor: sacola igual à do balcão na janelinha do drive. V2-F1/F2 sobre a E1, jobs 2a857630 / a7aa8c6c; resto do quadro igual à E1 (0,9/255). F1: sacola no peitoril; F2: sacola no peitoril e um carro aparecendo lá fora. Detalhe: `fundo/f00_v2_f_check.jpg`.
- **Diretor escolheu a V2-F2** (`fundo/f00_v2_f2.png`, job a7aa8c6c) — E1 + sacola no peitoril do drive + carro lá fora. É o frame para o cliente e a referência para o Seedance.

## Layout do cliente (22/12) — versão 3
- `refs/ref22-layout-cliente.webp`. Diretor: segue o cliente em tudo — 3 painéis retrato diferentes (McOferta, M + hambúrguer, McFlurry), luminárias amarelas de volta (2 pequenas sobre os caixas, 2 grandes sobre o balcão hero), cozinha com equipe de preto e boné (atendente do drive de vermelho), parede de fundo contínua de azulejo preto com o vão da cozinha com moldura de inox. Teto de madeira.
- Cena `blocking/loja_S01_v3.py` → `loja_S01_v3.blend`, renders em `blocking/renders_v3/`. Paleta de props ampliada.
- Frame v3 no enquadramento antigo (key_01): job 994c5850 (`fundo/f00_v3_a2.png`); job d7f0a4ec ficou na fila. Serve só de referência de look: o plano mudou (ver `plates/novo_plano/`).
