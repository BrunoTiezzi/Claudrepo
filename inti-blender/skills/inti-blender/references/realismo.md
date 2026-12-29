# Cenário realista — a camada de uso

Etapa opcional, para quando a cena vai ser vista como imagem ou cenário (prévia de
virtual production, still, base para vídeo). Para CLAY e ID **não usar**: ali detalhe é
ruído. Script: `scripts/realismo.py`.

## O alvo

Não "realista", que não dá para reprovar. O alvo é **um lugar comum, usado, visto por uma
pessoa**: não é catálogo de arquitetura nem jogo. Para cada objeto, uma pergunta: *o que uma
foto disto mostraria de verdade?* E então comparar com uma foto real.

## Ordem

1. Medidas e câmera primeiro (etapas 1 a 3 da skill). O esforço vai para o que a câmera vê de
   perto, por muito tempo e em foco.
2. Bloco completo com tudo no lugar.
3. **Luz antes dos materiais.** Material se julga sob a luz final.
4. Peças grandes, depois pequenas, depois a camada de uso. Uso é trabalho próprio, não sobra.
5. Rodadas de conferência (abaixo). No mínimo três.

## Pano que cai e pano que estica

O que denuncia é o ritmo, não a falta de dobra.

- **Cortina:** nunca uma onda de passo constante. Cada dobra tem largura própria (variação de
  3 a 5 vezes entre a mais estreita e a mais larga); estreita é rasa, larga é funda; o ritmo muda
  na descida, então dobras se juntam e se abrem. No varão, franzido miúdo que some em 20 cm.
- **Voil contra a luz:** onde o pano fica de lado para a janela, a luz atravessa mais fio e ele
  escurece e esquenta. É isso que desenha a dobra. Pôr como cor por vértice, `exp(-k·(1/cos − 1))`,
  com k maior no azul.
- **Estofado:** divisão de almofada é sulco estreito (~15 mm), com repuxo de 3 a 4 mm perto dele e
  onda larga de 3 mm no resto. A malha precisa de um ponto a cada 4 mm no sulco, senão ele vira
  uma faixa mole.
- Conferir se o pano não fura varão, peitoril e móvel.

## Modelagem

| Regra | Valor de partida |
|---|---|
| Nenhuma aresta viva | raio de 1,5 a 2 mm em móvel e guarnição |
| Nada é perfeitamente reto | moldura longa ondula ~0,35 mm; vidro abaula ~0,7 mm |
| Peça repetida é outra peça | tábua, livro, cerca: comprimento, tom e giro próprios |
| Peso se vê | almofada cede, costura repuxa, pilha inclina, cabo encosta no chão |
| Tapete tem fio | tufos a cada ~3,6 mm, ~9 mm de altura, mais baixos no caminho |
| Detalhe segue a distância | textura 4K até 1 m da câmera, 2K no geral, 1K longe |

## As camadas

O erro comum é jogar "sujeira" por cima de tudo. Cada camada tem lugar e efeito próprios:

| Camada | Onde | O que muda | O que não muda |
|---|---|---|---|
| `variacao` | tudo | cor em manchas (±12 % largas, ±5 % médias) e rugosidade | — |
| `poeira` | faces para cima; pesa no ângulo rasante | clareia, tira brilho | faces verticais |
| `dedos` | onde a mão alcança | só a rugosidade | a cor |
| `riscos` | só no reflexo | relevo de 0,2 mm | a cor |
| `desgaste` | quina convexa | verniz some, base aparece | o meio da face |
| `sujeira`, `rodape` | canto côncavo; os 50 cm de baixo | escurece | as quinas |
| `abrigo` | onde nada esfrega: vão, embaixo, atrás (`abrigo_m` = alcance, 12 cm) | escurece e tira brilho | o que a mão e o pano alcançam |

```python
for o in moveis: marcar_arestas(o)          # antes de vestir: desgaste e sujeira leem isto
vestir(mat_teca, variacao=.4, poeira=.2, dedos=.45, riscos=.5,
       desgaste=.9, cor_desgaste=(.42, .24, .12), sujeira=.5)
desalinhar_grupo(rack, [tv, antena], graus=1.5)
```

Dosagem: poeira .25 = limpo na semana passada, .6 = topo de estante; dedos .3 = mesa,
.8 = controle remoto; tela apagada: dedos .7, poeira 0. Na dúvida, menos: a camada deve ser
notada quando some, não quando aparece. `cor_desgaste` e `cor_poeira` são lineares.

Vestir é por material: dois móveis com o mesmo material recebem as mesmas camadas. Use
`semente` diferente em cada material.

Mais três regras de superfície:
- **Branco não é branco:** parede ~(.73, .715, .668), guarnição ~(.775, .76, .70), lineares.
- **Fio menor que o pixel não se desenha.** `trama_na_distancia(mat, fio, pixel_em_metros(cam, d))`
  com `d` = a menor distância em que a peça aparece. Trama forte vista de longe serrilha, faz
  desenho ondulado e pisca com a câmera andando; tecido de verdade a 3 m é quase liso.
- **Veludo, pelúcia e tapete alto** são escuros de frente e claros na borda, e guardam a marca
  da mão: `pelo(mat)`. Linho, algodão e lã lisa não: não usar.
- **Textura não se repete à vista:** a mesma imagem duas vezes, em escala e giro
  diferentes, misturada por ruído.
- **Superfície conta história:** piso gasto no caminho e desbotado onde bate sol; tecido liso
  onde se encosta.

## Luz

- Só fontes que existem. Sol com tamanho real (0,53°), morno e não laranja; de dia, lâmpada
  apagada.
- Proporção de partida: exterior ao sol 6 a 8 pontos acima de uma sala com duas janelas. O
  fundo da sala cai no escuro de verdade.
- Parede de uma face só vaza luz no canto: dar espessura por fora e passar do canto.
- Esfera cinza 18 % e cartão branco na cena para julgar exposição.

## Conferência

Medir primeiro. Se houver foto da mesma cena e câmera resolvida (`conferir_ref` aprovado), medir
contra ela, com `scripts/comparar_foto.py`:

```python
R = comparar_foto('/abs/foto.png', '/abs/render.png', {'encosto': (1360, 850, 1540, 955), 'cortina': (1235, 220, 1375, 560)}, '/abs/lado_a_lado.png')
print(tabela(R))
```

Para cada região sai o contraste do render em relação à foto, do detalhe fino ao grosso, e a
diferença de cor. Lê-se assim: sobra no fino = trama forte demais; falta no grosso = dobra ou
mancha fraca. Três cuidados: **abrir a folha** e ver se cada par mostra a mesma superfície, sem
contorno nem sombra dura (o número de uma região errada não vale nada); renderizar no tamanho da
foto; não perseguir zero, porque foto comprimida tem ruído e luz diferentes. O número diz onde
mexer; quem aprova é o olho.

Depois, os testes da própria cena:

```python
print(conferir_repouso(moveis + objetos))      # flutuando ou afundado > 1,5 mm
print(conferir_realismo(moveis + objetos))     # aresta viva, cor chapada, alinhado demais
```

Depois olhar. Em cada rodada, na cena montada e pela câmera real, pôr o render ao lado de uma
**foto real** e escrever **as três coisas que mais denunciam CG**; corrigir só essas. Dizer
também o que já funciona, para não estragar. Nota de 1 a 10: 10 = juraria que é foto; 7 = um
olhar atento ainda vê CG.

Denunciantes, na ordem de busca: limpo demais, uniforme demais, instância repetida, aresta
perfeita, brilho de plástico, cor única, textura na escala errada, falta de sombra de contato,
verde saturado, tudo igualmente nítido.

`conferir_realismo` não precisa zerar: vidro e lâmpada têm cor única mesmo. Resolver o que a
câmera vê.

## Limites

- **Não mistura com o contrato.** As camadas não tocam em `object.color`, então o PASS_ID
  continua exato (há teste). Mas `desalinhar` move objeto: rodar antes do gate, nunca em peça
  `medido` sem avisar.
- **Unreal e glTF:** as camadas são nodes e não exportam. Têm de ser assadas em textura (cor,
  rugosidade, normal; UV única por objeto). Já foi feito num projeto, com GLB válido, mas o
  roteiro ainda não está na skill e o resultado não foi aberto no Unreal. `pelo` depende do ângulo
  de visão e não assa: no Unreal, usar o modelo Cloth.
- **Faces no mesmo plano** piscam no Unreal e saem pretas no Cycles: caixas que se cruzam precisam
  de pelo menos 0,1 mm de degrau.
- **Planta** ganha pouco com camada; precisa de geometria.

O método (camadas separadas por física, crítico com foto ao lado, contrato de medidas) vem do
estudo do `backyard-pov`, de RezAIT00/agent-demos, repositório sem licença: aqui há ideias e
valores, o código é próprio. Medir contra a foto por oitava, apagar o fio na distância, o pelo e o
saldo de sujeira vêm do estudo do `mapsynth`, de xirtus (MPL 2.0), também só como ideia.
