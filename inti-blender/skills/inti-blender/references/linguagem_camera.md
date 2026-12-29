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

Em full frame, **dividir** por 1,45 antes de classificar: 50 mm em full frame vê o que 35 mm vê em
Super 35.

## Distância ao hero (`distancia_hero_m`) × lente = enquadramento

A dupla distância+lente define o shot size. Conta exata, 16:9 em Super 35:
**altura que cabe no quadro = 14 × distância ÷ lente** (em full frame, 20,25 no lugar de 14; em outro
formato, largura do sensor ÷ proporção do quadro).

| Plano | Cabe no quadro | 24 mm | 35 mm | 50 mm | 85 mm |
|---|---|---|---|---|---|
| close-up (rosto e ombro) | 0,45 m | 0,8 m | 1,1 m | 1,6 m | 2,7 m |
| medium (cintura para cima) | 0,95 m | 1,6 m | 2,4 m | 3,4 m | 5,8 m |
| full (corpo inteiro, 1,75 m com folga) | 1,9 m | 3,3 m | 4,8 m | 6,8 m | 11,5 m |
| wide (corpo e ambiente) | 3 m ou mais | 5,1 m | 7,5 m | 10,7 m | 18 m |

Sentado, o corpo inteiro tem ~1,35 m: usar a conta. Se o CLAY cortar cabeça ou pé, vale o CLAY: o
plano no prompt é o que a câmera mostra.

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
especificação do move — o texto só nomeia a intenção; a curva vem do vídeo. O `ritmo`
do manifesto em inglês: "constante" = constant speed; "arranca e para suave" = eases in and out.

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
