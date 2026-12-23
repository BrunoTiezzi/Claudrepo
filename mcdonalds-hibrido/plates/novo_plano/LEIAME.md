# Plano novo — primeiro frame enviado pelo diretor (22/12)

- `primeiro_frame_cliente.webp/.png`: print do primeiro frame (1931×1080 com borda preta de 11 px à esquerda).
- `key_00.png`: o mesmo frame recortado para 1920×1080 (sem a borda). É o frame 0 deste plano.
- Mesmo set do greybox_mc (mesmo balcão de 2,85 m, quadrado branco, fundo cinza), com marcadores de tracking (+) na parede. Rapaz sem boné passando atrás do balcão, atendente à direita entregando o copo da bebida, saco no balcão. Câmera mais baixa (~1,08 m), topo do balcão quase de perfil, ponta direita do balcão em quadro.
- Câmera: ARRI Alexa 35 Xtreme, open gate, lente 18 mm, cropado para 16:9 na largura inteira → sensor 27,99 mm.
- Solução (`blocking/solve_cam_novo.py`, balcão fixo em 2,85 m, lente/sensor fixos): cam x 8,11 y −1,04 z 1,08, rx 95,5°, rz 43,2°, erro ~9,5 px nas quinas do balcão. Arquivo `blocking/cam_novo_solucao.txt`.
- Render: `SENSOR=27.99 BLEND=loja_S01_v3_novo.blend RDIR=renders_novo LEXT=0 python3 cam_plate.py -- 8.11 -1.04 1.08 95.5 43.2 18` (cenário v3 do layout do cliente). Conferência: `blocking/renders_novo/CHECK_novo.jpg` (frame, overlay do balcão, clay completo e fundo).
- Falta: o vídeo deste plano (para o Seedance) e o frame inicial fotorreal nesta câmera.

## Frame inicial fotorreal (22/12)
- Seedream 5.5 (CLI, conta newfactory), referências: key_00 (bcf87818), clay da câmera nova (b8ad0f06), look v3 (206e097b), layout do cliente (b17b2b73).
- A1 (job ea280e1d): copiou o enquadramento antigo (balcão até a borda, sem o atendente com o copo) — descartada.
- **A2 (job df962cd3): alinhada com key_00** — balcão com a ponta em quadro, saco, rapaz andando e atendente com o copo no lugar; fundo no layout do cliente (painéis McOferta / M + hambúrguer / McFlurry, vão da cozinha com moldura de inox e equipe de preto, luminárias amarelas, monitor inclinado, drive-thru à esquerda com sacola e carro). `f00_novo_a2.png`, overlay `f00_novo_a_overlay.jpg`.
- **Diretor aprovou a A2** (job df962cd3) como frame inicial do clipe novo. Próximo: Seedance 2.6 video_edit quando chegar o vídeo do clipe.

## Vídeo do clipe (22/12)
- Original: `Take1_Mac00537447.mov` (ProRes, 1920×1080, 23,976 fps, 102 frames, 4,25 s, ~99 MB) — fica fora do git; cópia de trabalho `take1.mp4` (H.264 CRF 14, sem áudio).
- O frame 0 do vídeo bate com `key_00.png` no balcão e na câmera (as pessoas estão alguns instantes defasadas): a câmera resolvida vale para o clipe.
- Seedance: o 2.6 só está no conector MCP do Higgsfield (que estava na conta privada); a CLI na newfactory só tem até o 2.5. Diretor vai reconectar o conector na newfactory para rodar o 2.6 em 720p como rascunho.

## Rascunho Seedance 2.6 (22/12)
- Conector MCP do Higgsfield reconectado na newfactory (workspace a0195632). Vídeo enviado: media c8aa147c (take1.mp4).
- Fundo da A2 sem pessoas e sem saco (referência para o Seedance não recusar por "pessoa real"): `f00_novo_a2_limpo.png`, job 5886a89c.
- Seedance 2.6 video_edit, 720p, bitrate padrão, sem áudio: job d2d2c4a1 → `video/seedance26_rascunho_720p.mp4` (97 frames, 24 fps, 4,04 s). O modelo encolheu o tempo por igual; conformado para 102 frames a 23,976: `video/seedance26_rascunho_720p_102f.mp4`.
- Overlay frame a frame com o filmado (`video/seedance26_rascunho_overlay.jpg`, frames 0/34/68/101): primeiro plano e push-in batem; fundo no layout do cliente em todo o clipe.

## Final Seedance 2.6 1080p (22/12)
- Mesma config do rascunho, 1080p, bitrate alto, sem áudio: job 13fc37b0 → `video/seedance26_final_1080p.mp4` (97 frames, 24 fps). Conformado para 102 frames a 23,976 (4,25 s): **`video/seedance26_final_1080p_102f.mp4`**. Overlay com o filmado: `video/seedance26_final_overlay.jpg` (frames 0/34/68/101) — primeiro plano e push-in batem; fundo estável no layout do cliente.
- O primeiro plano (pessoas, copo, saco, balcão) é regerado pelo modelo; para o master, recortar o primeiro plano filmado e compor por cima deste fundo.
- (22/12) Por engano, relight da A2 com fundo em alta luz: B1/B2 (b8a8a546 / a1d1a5f8) e C1/C2 (6157c7cd / e60c7d17). O pedido era para a cena do copo; ficam só como teste.
- Diretor: aplicar no balcão a mesma lógica de luz da H1 (cena do copo) e pôr uma pessoa de costas com headset no drive-thru. D1/D2 (sobre a A2, H1 como referência de luz): jobs 97291b31 / 243f829b — fundo mais claro, sol estourando pela janela do drive, névoa quente com raios, contraluz no primeiro plano; atendente de camisa vermelha, boné e headset de costas no drive-thru (D1 maior, mais perto do balcão; D2 menor, junto da janela). Conferência `f00_novo_look_d_check.jpg` e detalhe `f00_novo_look_d_drive.jpg`.
- **Diretor decidiu continuar com o look antigo do balcão**: segue valendo a A2 (job df962cd3) e o vídeo `video/seedance26_final_1080p_102f.mp4`. D1/D2 ficam só como teste.
- Diretor decidiu tentar a **D2** (look H1 + atendente de headset no drive): fundo limpo da D2 sem rapaz/atendente/saco (job 646587c4, `f00_novo_look_d2_limpo.png`). Seedance 2.6 1080p alto, sem áudio: job 3c4ef872 → `video/seedance26_d2_1080p.mp4` (97 frames); conformado `video/seedance26_d2_1080p_102f.mp4`. Overlay `video/seedance26_d2_overlay.jpg`: frames 0–~72 batem com o filmado; **a partir do frame ~72–76 (≈3 s) o modelo abriu o plano de novo** em vez de seguir o push-in até o balcão — os últimos ~25 frames não batem (`video/seedance26_d2_final_errado.jpg`). Precisa refazer.
- **D2 refeito** com prompt reforçando o push-in até o fim: job bf9fa163 → `video/seedance26_d2_v2_1080p.mp4` (97 frames); conformado **`video/seedance26_d2_v2_1080p_102f.mp4`** (102 frames, 23,976, 4,25 s). Comparação `video/seedance26_d2_v2_vs_filmado.jpg` (frames 0/34/68/85/101): segue o filmado até o último frame, termina no close do tampo do balcão; look H1 e atendente de headset no drive-thru.
