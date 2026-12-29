# Reconstruir de uma referência — câmera e layout medidos

Para quando existe uma imagem aprovada (o wide) e o blocking tem de concordar com ela.
A câmera sai da própria imagem; nenhum número é acertado no olho.

Scripts: `ref_grade.py` (ler pixels) e `camera_de_ref.py` (a matemática). Os dois rodam **dentro do
Blender**, sem instalar nada: `carregar('referencia')`.

## O que dá para medir de uma imagem só

| | Sai de | Precisa de |
|---|---|---|
| Lente, tilt, pan, roll | linhas de fuga | duas famílias de linhas, duas ou mais em cada |
| Altura da câmera (a escala) | uma régua | uma altura em pé no chão **ou** um comprimento deitado nele |
| Posição de um objeto | o pixel onde ele toca o chão | a escala |
| Altura de um objeto | pixel do pé e pixel do topo | a escala |

Sem régua não há escala: as proporções saem certas e os metros não. Dizer isso.

## Passo a passo

**1. Grade.** Coordenadas sempre em pixels da imagem original, `u` para a direita, `v`
para baixo.

```python
grade('/abs/wide.png', '/abs/wide_grade.jpg')
zoom('/abs/wide.png', '/abs/canto.jpg', 1180, 470, 240, 135)
```

Abrir a imagem gerada para ler. Num Python que tenha numpy e Pillow, também por terminal:
`python3 ref_grade.py grade wide.png wide_grade.jpg`.

`grade` para achar a região, `zoom` (x, y, largura, altura do recorte) para ler o pixel.
Ler toda ponta de linha num zoom — a olho na imagem inteira o erro passa de 10 px.

**2. Marcar linhas.** Cada uma é `(u1, v1, u2, v2)`, dois pixels na mesma aresta reta.

- `verticais` — quina de parede, batente, lateral de móvel. Longas; uma bem à esquerda
  e outra bem à direita.
- `ao_longo` — linhas no nível do chão (ou paralelas a ele) que se **afastam** da
  câmera e são paralelas entre si no mundo: rodapé lateral, junta de piso, meio-fio.
- `atraves` — linhas de nível em ângulo reto com as `ao_longo`: rodapé do fundo, frente
  de bancada.

O mundo fica: `+Y` na direção das `ao_longo`, `Z` para cima, chão em `z = 0`, origem no
chão embaixo da câmera.

**3. Resolver e ler o relatório.**

```python
sol = resolver(1920, 1080, verticais=V, ao_longo=A, atraves=X)
print(resumo(sol))
```

- **Desajuste por linha** abaixo de ~1 px é bom. Uma linha muito acima das outras não é
  o que você pensa (uma "vertical" inclinada, uma aresta que não é paralela às outras):
  tirar e resolver de novo.
- **Todas desajustam** e nenhuma combinação fecha: a imagem não tem uma câmera única.
  Acontece em imagem gerada por IA. Usar a melhor aproximação, marcar tudo como
  `estimado` e avisar.
- **LENTE FROUXA**: as linhas cabem em várias lentes. Câmera quase nivelada não dá lente
  só com verticais; somar `ao_longo` ou `atraves`, mais longas e mais afastadas. Não
  seguir com lente frouxa.
- A lente sai para Super 35. Passar `sensor=36.0` se o projeto for full frame.

**4. Dar a escala.**

```python
altura_camera(sol,
    de_pe=[(u_pe, v_pe, u_topo, v_topo, 2.10)],    # porta, pessoa, pé-direito
    no_chao=[(u1, v1, u2, v2, 4.60)])              # carro, vaga, piso
```

Altura em pé vai em `de_pe`; comprimento deitado vai em `no_chao`. Trocar os dois dá
uma câmera várias vezes mais alta ou mais baixa. Com duas réguas ou mais, a mediana
vence e o script avisa se elas discordam em mais de 10 %.

Réguas úteis: pessoa 1,60–1,80; porta 2,00–2,10; bancada 0,90; pé-direito 2,60–2,80;
carro 4,3–4,9 de comprimento; piso 0,60. Régua de tamanho típico dá escala `estimada`;
régua de ficha técnica ou planta dá `medida`.

**5. Câmera e blocos.**

```python
criar_camera_ref(1, sol, "/caminho/wide.png")     # CAM_S01 + imagem de fundo
x, y = ponto_no_chao(sol, u_pe, v_pe)             # onde o objeto toca o chão
h, desvio = altura_de(sol, (u_pe, v_pe), (u_topo, v_topo))
caixa('bancada', 'prop', (2.4, 0.7, h), (x, y, 0),
      evidencia='medido', fonte='ref: régua porta 2,10', tol_m=0.08)
```

`ponto_no_chao` só vale para pixel que está **no chão** — o pé do objeto, não o meio.
`altura_de` devolve também o `desvio`: quanto o topo passa longe da vertical do pé. Se
for grande, os dois pixels não são a mesma vertical.

`criar_camera_ref` muda a altura da resolução de render para a proporção da referência.

**6. Conferir.**

```python
r = conferir_ref(1, [
    ("pé da bancada", canto('bancada', -1, -1, -1), (412, 760)),
    ("topo da porta", canto('porta', -1, 0, 1), (844, 177)),
])
print(r["relatorio"])
```

`canto(nome, sx, sy, sz)`: cada `s` é −1, 0 ou +1 no eixo local do objeto (padrão:
centro da base). Marcar pontos que **não** foram usados para posicionar o bloco — um
ponto usado para posicionar sempre confere. Passa com todo erro ≤ 1 % da largura.
Depois o screenshot pela câmera, que já sai sobreposto à imagem.

## Foto frontal (uma fuga só)

Sala vista de frente, parede do fundo paralela à imagem. As linhas `atraves` não fogem e a lente
sai frouxa. O que ainda dá para tirar, na conta:

1. **Horizonte e ponto de fuga**: cruzamento das quinas laterais do teto e das juntas do piso. Os
   dois pares têm de cair no mesmo lugar; se não, a foto foi cortada ou entortada.
2. **Tudo em alturas de câmera.** Num plano à mesma distância, 1 altura de câmera = pixels do
   horizonte até o chão. Largura e pé-direito da parede do fundo saem como proporção, sem régua.
3. **Escala** por uma medida do corpo humano, que varia pouco: assento a 0,43–0,45 m, bancada a
   0,90. Placa de piso e luminária "padrão" enganam: na sala testada, cada uma dava uma escala
   diferente. Conferir uma régua contra a outra e dizer qual foi usada. É `estimado`.
4. **Lente e profundidade** pelo mesmo objeto em duas direções: o sofá do fundo dá o comprimento; o
   sofá lateral, igual, dá quantos pixels esse comprimento ocupa indo para o fundo.
5. **Provar com caixas, antes de detalhar.** Paredes, teto, móveis em caixas pela câmera calculada,
   e o contorno por cima da foto (`contorno_na_foto`). Leva um minuto. No teste, a sala encaixou na
   primeira; os móveis saíram até 16 cm fora e só apareceram ali. Corrigir e repetir.

A câmera costuma ficar **fora** da sala. Fechar o cubo e esconder a parede da frente só da câmera:
`parede.visible_camera = False`; ela continua na luz e no reflexo do Cycles. Render na proporção da
foto: em 16:9 a mesma câmera vê além das paredes laterais.

## Quanto confiar

Teste feito: cena de Blender com câmera conhecida (28 mm, 1,55 m, tilt −7°), pixels
lidos na grade com erro de 1 a 4 px.

| | Recuperado | Real |
|---|---|---|
| Lente | 28,6 mm | 28 |
| Tilt | −6,5° | −7° |
| Altura da câmera | 1,51 m | 1,55 |
| Pé-direito | 3,07 m | 3,00 |
| Posição no chão a 5 m | erro de ~0,1 m | |
| Posição no chão a 13 m | erro de ~0,5 m | |

Ou seja: perto de 2–3 % em lente e alturas, e a posição piora com a distância (o chão
visto de raspão estica qualquer erro de pixel). Assinar `tol_m` de acordo: 5–10 cm para
o que está perto, 4 % da distância para o que está longe.

**Em imagem de fora do Blender:** testado numa imagem, uma sala com cara de IA. As linhas
fecharam em 39 mm. Na primeira passada, 8 de 20 pontos caíram a até 1 % da largura; depois
de refinar a câmera por mínimos quadrados nos pontos medidos e corrigir os blocos pelo
resíduo, 19 de 20. Esse refino foi feito à parte, não está em `camera_de_ref.py`.

**Não testado:** fotografia com distorção de lente forte e imagem recortada. Num crop o centro óptico não é o centro da imagem e a lente sai errada.

## Quando não fecha

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| Uma linha desajusta dezenas de px | não é vertical / não é paralela às outras | tirar a linha |
| LENTE FROUXA | câmera nivelada só com verticais, ou linhas curtas e juntas | somar outra família; linhas longas e afastadas |
| Réguas discordam | altura dada em `no_chao`, ou o pixel do pé não está no chão | conferir cada régua |
| Câmera absurdamente alta ou baixa | régua na família errada | `de_pe` para altura, `no_chao` para comprimento |
| `ponto_no_chao` dá erro de horizonte | o pixel está acima do horizonte | marcar o pé, não o corpo |
| `conferir_ref` falha só nos pontos altos | a altura do bloco foi estimada | medir com `altura_de` |
| Tudo confere, mas o render não bate com a imagem | resolução de render com outra proporção | rodar `criar_camera_ref` de novo |

O método (pontos de fuga de direções ortogonais, régua em pé × régua deitada, conferir
por reprojeção) segue as ferramentas de matchmove do projeto Cinematic City e a
disciplina de evidência do blender-anything, ambos MIT; o código aqui foi reescrito
para uma imagem só.
