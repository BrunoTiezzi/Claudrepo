# Linguagem de câmera — dos números ao prompt

O manifesto entrega números. A tiezzi-sauce escreve fotografia. Esta é a ponte:
como cada número vira vocabulário, para que a tradução seja consistente entre
shots e entre projetos.

## Altura da câmera (`altura_m`)

| Faixa | Vocabulário |
|---|---|
| < 0.6 m | low angle / ground level, worm's eye se < 0.3 |
| 0.6–1.2 m | waist level, hip level |
| 1.2–1.7 m | eye level (o padrão humano; 1.4–1.6 é o olho sentado/em pé) |
| 1.7–2.5 m | slightly elevated, over-the-crowd |
| > 2.5 m | high angle; crane/aerial conforme sobe |

Sempre relativo ao sujeito: câmera a 1.4 m sobre personagem em pé (olho a
~1.62 m) já é levemente low angle. O tilt confirma a intenção.

## Tilt (`tilt_graus`)

| Valor | Vocabulário |
|---|---|
| −2° a +2° | level camera (não mencionar tilt) |
| −3° a −10° | slight downward tilt |
| < −10° | high angle looking down |
| +3° a +10° | slight upward tilt |
| > +10° | low angle looking up |

## Lente (`lente_mm`, Super 35)

| mm | Vocabulário |
|---|---|
| 12–18 | ultra wide, distorção assumida |
| 20–28 | wide, espaço presente na composição |
| 32–40 | normal (o 35 do documentário, o 40 do retrato ambientado) |
| 50–65 | tight normal / short tele, compressão começando |
| 75–135 | telephoto, compressão de planos, fundo colado no sujeito |

Em full frame, somar ~1.5x ao número antes de classificar.

## Distância ao hero (`distancia_hero_m`) × lente = enquadramento

A dupla distância+lente define o shot size. Regra rápida (sujeito humano,
Super 35):

- close-up ≈ altura do rosto preenche o quadro: 85mm a ~1.2 m, 35mm a ~0.5 m
- medium shot (cintura pra cima): 35mm a ~1.5 m, 50mm a ~2.2 m
- full shot (corpo inteiro): 35mm a ~3 m
- wide (corpo + ambiente): 24–35mm a 4 m+

O manifesto dá os dois números; classificar o shot size no prompt e MANTER os
números como especificação ("medium shot, 35mm, camera 3.2m from subject") —
o modelo respeita mais quando texto e geometria dizem a mesma coisa.

## Move (`deslocamento_m`, `frames`, `fps`)

O manifesto decompõe o move: `frente` (+ avança = dolly-in, − recua = dolly-out),
`lado` (+ direita = truck right), `vertical` (+ sobe = crane/pedestal up), `pan`
(+ gira à direita), `tilt` (+ sobe) e `zoom` (lente inicial → final). Um componente
só = nomear por ele; dois ou mais = nomear o dominante e citar o outro
("dolly-in with slight pan right").

Descrever sempre: tipo + amplitude + duração. "slow dolly-in, 0.8m over 4
seconds". Velocidade = deslocamento/duração; abaixo de 0.3 m/s chamar de slow,
acima de 1.5 m/s de fast. O PASS_CLAY e o PASS_ID animados JÁ SÃO a
especificação do move — o texto só nomeia a intenção; a curva vem do vídeo. Repetir
no prompt o `ritmo` que o manifesto dá: "constante" = constant speed; "arranca e para
suave" = eases in and out; se o prompt disser outra coisa, o modelo segue o CLAY.

## Ordem canônica no prompt

1. Shot size + lente + sensor
2. Altura e tilt (se saírem do neutro)
3. Distância ao hero
4. Move (tipo, amplitude, duração)
5. Legenda de cores (do manifesto, sem editar)
6. Anexos: clay + ID como @vid, sheets como @img

A fotografia (luz, textura, filme, cor) entra DEPOIS disso, pela tiezzi-sauce.
Blocking especifica espaço; fotografia especifica luz. Não misturar as camadas
na mesma frase.
