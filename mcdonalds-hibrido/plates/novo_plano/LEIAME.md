# Plano novo — primeiro frame enviado pelo diretor (22/12)

- `primeiro_frame_cliente.webp/.png`: print do primeiro frame (1931×1080 com borda preta de 11 px à esquerda).
- `key_00.png`: o mesmo frame recortado para 1920×1080 (sem a borda). É o frame 0 deste plano.
- Mesmo set do greybox_mc (mesmo balcão de 2,85 m, quadrado branco, fundo cinza), com marcadores de tracking (+) na parede. Rapaz sem boné passando atrás do balcão, atendente à direita entregando o copo da bebida, saco no balcão. Câmera mais baixa (~1,08 m), topo do balcão quase de perfil, ponta direita do balcão em quadro.
- Câmera: ARRI Alexa 35 Xtreme, open gate, lente 18 mm, cropado para 16:9 na largura inteira → sensor 27,99 mm.
- Solução (`blocking/solve_cam_novo.py`, balcão fixo em 2,85 m, lente/sensor fixos): cam x 8,11 y −1,04 z 1,08, rx 95,5°, rz 43,2°, erro ~9,5 px nas quinas do balcão. Arquivo `blocking/cam_novo_solucao.txt`.
- Render: `SENSOR=27.99 BLEND=loja_S01_v3_novo.blend RDIR=renders_novo LEXT=0 python3 cam_plate.py -- 8.11 -1.04 1.08 95.5 43.2 18` (cenário v3 do layout do cliente). Conferência: `blocking/renders_novo/CHECK_novo.jpg` (frame, overlay do balcão, clay completo e fundo).
- Falta: o vídeo deste plano (para o Seedance) e o frame inicial fotorreal nesta câmera.
