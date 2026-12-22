# Plano do copo — copo na loja (22/12)

- Frame filmado: `frame_copo.webp/.png` (1920×1080, estúdio cinza, mão com o copo da bebida, braço de camisa vermelha).
- Referências: loja/salão `refs/ref23-loja-salao-M.webp` (booths, M no vidro, totens), figurantes `refs/ref24-figurantes.webp` (5 pessoas), fotografia do projeto `refs/ref14-fotografia-loja-caixa.webp` + look da A2 (df962cd3). Uploads newfactory: frame 71494160, salão cf63c19e, figurantes 2241d640, ref14 3da9ca75.
- A1/A2 (Seedream 5.5, 5 refs): jobs 44a3c030 / 67b49fc5. A1 com o copo quase no lugar (≈3–5% menor); A2 reenquadrou (descartada). Fundo pouco desfocado.
- B1/B2 (frame + A1 como fundo): jobs 9315cae6 / d04965d9 — iguais à A1.
- **C1/C2 (B1 com bokeh mais forte)**: jobs e9d1b5db / 2ba37ab0 — fundo bem desfocado com bokeh dos spots e janelas, figurantes como silhuetas suaves (sentados no booth, andando, no totem), M no vidro, luz quente de fim de tarde. Overlay `copo_loja_c_overlay.jpg`.
- Diretor: o M tem que ser adesivo no vidro; na C1 ele cobria uma figurante (`refs/ref25-copo-M-sobre-figurante.png`).
- D1/D2 (sobre a C1): jobs 3c003932 / 760c5120 — M como adesivo amarelo chapado no vidro da entrada, figurantes (moça de verde) passando na frente dele; resto igual à C1. Conferência: `copo_loja_d_check.jpg` (C1 × D1 × D2 recortados + D1 inteira).
- **Diretor escolheu a D2** (`copo_loja_d2.png`, job 760c5120) como frame do plano do copo na loja. Próximo: Seedance quando chegar o vídeo deste plano.

## Vídeo do copo (22/12) — câmera presa no copo
- Original: `bebendo_leve00667658.mov` (ProRes 1920×1080, 23,976 fps, 109 frames, 4,55 s) fora do git; cópia de trabalho `copo_take.mp4`. Rig preso no copo: o copo fica fixo no quadro e o mundo gira/inclina atrás (o quadro branco do estúdio gira).
- Rascunho Seedance 2.6 video_edit 720p (newfactory, media be2d56f5, referência D2 760c5120): job 0d7fc34e → `video/copo_seedance26_rascunho_720p.mp4` (105 frames, 24 fps, 4,38 s); conformado para 109 frames a 23,976: `video/copo_seedance26_rascunho_720p_109f.mp4`. Comparação com o filmado (frames 0/27/54/81/108): `video/copo_rascunho_vs_filmado.jpg`. Primeiro plano igual ao filmado; o salão gira junto com o giro do estúdio; bokeh presente, mas os figurantes ainda legíveis.
- **Final 1080p (salão 1, bokeh mais forte)**: job e3edd5b0 → `video/copo_seedance26_final_1080p.mp4` (105 frames); conformado `video/copo_seedance26_final_1080p_109f.mp4` (109 frames, 23,976). Comparação `video/copo_final_vs_filmado.jpg`.

## Versão com o salão 2 (`refs/ref26-loja-salao-janelas-rua.webp`, upload 88bb6091)
- E1/E2 (sobre a D2): jobs 889df536 / 505eb10b — janelões para a avenida, OSB, divisória de ripas, banco amarelo, bancada alta, luminárias de papel, M adesivado no vidro. Figurantes ainda soltos.
- Diretor: manter os figurantes, alguns sentados juntos comendo e um andando ao fundo. F1/F2 (sobre a E1 + `ref24`): jobs c167d455 / d0948ee7. **F1**: quatro sentados juntos comendo no banco amarelo à esquerda, um andando ao fundo. F2: dois grupos à mesa + um andando, figurantes mais nítidos. `copo_loja2_f_sheet.jpg`.
- Diretor: sem o M no vidro, pessoas sentadas nas mesas, fundo mais desfocado (`refs/ref27-copo-sem-M-no-vidro.png`). G1/G2 (sobre a F1): jobs b396151a / 5d21106f — vidro só com a avenida; G1: três no banco amarelo + um na bancada alta; **G2: três no banco amarelo + dois na bancada alta (os cinco sentados)**; bokeh um pouco mais forte. `copo_loja2_g_check.jpg` (F1 × G1 × G2 + overlay da G1 com o filmado).
- **Diretor escolheu a G1** (job b396151a). Vídeo Seedance 2.6 1080p, bitrate alto, sem áudio, referência G1: job 013a2103 → `video/copo_salao2_g1_1080p.mp4` (105 frames, 24 fps); conformado `video/copo_salao2_g1_1080p_109f.mp4` (109 frames, 23,976, 4,55 s). Comparação `video/copo_salao2_vs_filmado.jpg`: primeiro plano igual ao filmado, salão 2 gira com o rig, vidro sem logo, três comendo no banco amarelo e um na bancada alta; bokeh presente, figurantes ainda reconhecíveis.
- Diretor: refazer o look da cena do cara bebendo (salão 2, G1) — fundo em alta luz e mais volume entre personagem e fundo. H1/H2 (sobre a G1): jobs f437342d / c338d874 — janelões estourados de sol quente, raios de luz e névoa luminosa no salão, fundo mais claro e menos contrastado, contraluz recortando copo, mão e manga. Conferência `copo_loja2_look_check.jpg` (G1 × H1 × H2 + overlay H1 com o filmado).
- Observação: o upload de 22/12 18h38 era o mesmo Take1 do balcão (md5 igual), não o take correto do copo; segue faltando o take sem crop do copo.
- **Diretor escolheu a H1** (`copo_loja2_look_h1.png`, job f437342d) como look da cena do cara bebendo. Próximo: vídeo 1080p com a H1 quando chegar o take sem crop do copo.
