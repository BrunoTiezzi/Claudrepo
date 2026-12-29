# Líquido em close — servir, espuma, bolha, vapor

Café, leite, chá, suco, cerveja caindo num copo, visto de perto. Script: `scripts/liquidos.py`
(`carregar('liquidos')`, que traz também câmera e conferência de render).

## Escolher o caminho

| O shot pede | Caminho |
|---|---|
| Fio caindo, nível subindo, espuma e bolha, copo parado | `liquidos.py`: forma calculada, monta em segundos, roda em qualquer máquina |
| Respingo, onda na parede, líquido balançando, copo que se move, fio virando gota | simulação de verdade: Mantaflow do Blender, ou o `espresso-pour-sim` (só com placa NVIDIA; em Mac, máquina alugada) |
| Gesto e clima, sem precisão | modelo de vídeo, a partir do blocking |

Dizer à pessoa, antes de começar, que o caminho calculado **não é simulação**: não espirra.
No blocking (CLAY e ID), nada disto: fio é um `cilindro` fino e o líquido outro, com contrato de cor.

## Perguntar antes

Medida do copo (boca, fundo, altura, espessura), quantos ml, em quantos segundos, de que altura cai,
foto ou vídeo do líquido de verdade. Espresso: 25 a 35 ml em uns 25 s; jarra de leite: 30 a 60 ml/s.

## Ordem

```python
dentro = [(0, .007), (.014, .0072), (.0205, .024), (.0258, .058), (.0263, .064)]   # raio, altura (m)
torno('XICARA', fora + dentro[::-1], louca)
creme = mat_espuma('CREMA', alvo=(-.004, -.004)); fio = mat_liquido('FIO', (.36, .17, .06))
E = encher('CAFE', dentro, (-.004, -.004, .157), .0023, 3.2, 10, mat=creme, mat_fio=fio)
bolhas('BOLHAS', dentro, E['nivel'], (-.004, -.004), n=80)
vapor('VAPOR', (0, 0, .065), .026)
camera_macro(cam, lambda f: (-.004, -.004, E['nivel'](f)), fstop=11)
preparar_final(64)
```

`E` não sobrevive à chamada seguinte: `encher`, `bolhas` e `camera_macro` vão **na mesma**. Para refazer,
`apagar_liquido('CAFE')` antes; nome repetido é recusado. Duração em `setup_cena(segundos=...)`.

1. **Copo e volume.** `encher` recusa o que transborda, o que cai fora e o bico afogado. Copo em
   pé, origem no centro da base.
2. **Só o fio**, três quadros: a ponta caindo, no meio, o fim. O raio de saída e a vazão mandam: o
   script afina o fio pela velocidade da queda.
3. **Superfície e luz**, em still. Aprovar aqui.
4. **Bolhas, depois vapor.** São os que mais custam render.
5. Quadro final na resolução certa, `antes_do_render`, tempo × quadros, e só então o vídeo.

Still sem animação: `encher(..., inicial_ml=30, ...)` com o frame no meio, e
`bolhas(..., E['nivel'](f), prontas=True)`.

## O que faz parecer de verdade

- **Creme é luz espalhando por dentro**, em 0,4 mm, com um pouco de brilho próprio. Marrom com
  verniz parece tinta.
- **Duas cores**: escura onde o fio cai, clara para fora. Com o copo cheio a mancha encolhe
  (`mancha_m`).
- **Bolha não é bola de gude.** Vista de cima: aro baixo de espuma, tigela molhada mais escura e uma
  película com um brilho pequeno. Tamanhos misturados, juntando na parede, algumas estourando.
- **Espuma com menos de 1 mm é desenho**, não malha (`poros`).
- **O fio nunca é perfeito**: afina, treme pouco embaixo, a vazão varia uns 5 %.
- **Menisco**: o líquido sobe meio milímetro na parede. Sem ele, parece disco encaixado.
- **Vapor**: quase nada dentro do copo, branco logo acima da borda, some em 10 cm. Só aparece com
  fundo escuro e luz de trás. `forca` 0,6 a 1,5; se virar nuvem, é demais.
- **Uso**: risco fino e poeira no copo e na mesa (`realismo.py`).

## Transparente (água, chá, refrigerante)

- `mat_liquido(nome, cor, turvo=0, escurece_m=.03)`: `cor` é o que se vê através de 3 cm. Mais fundo
  fica mais escuro, como na vida real. Fundo claro atrás, ou o copo fica preto.
- O líquido entra 0,1 mm no vidro (`dentro`), para não aparecer um filete de ar entre os dois.
- `max_bounces` e `transmission_bounces` em 16.
- **Vidro preto ou maciço**: quina alisada. `torno` já deixa viva toda virada acima de 32°.
- **Base preta**: copo no mesmo plano da mesa. Subir 0,2 mm.

## Câmera

A cena está em metros, então o **f-stop é o real**. Em cena ampliada 100 vezes, comum em tutorial,
teria de ser dividido por 100. `camera_macro` devolve quantos milímetros ficam em foco: a 25 cm com
50 mm e f/11, 7,3 mm; de perto, 1 mm. Para produto, fechar mais (f/16 a f/22) antes de afastar.
Foco sobe junto com o nível: passar a função, não um ponto. O corte de perto do Blender é 10 cm e
apaga a xícara; o script baixa para 2 mm. Lente abaixo de 24 mm entorta o copo.

## Render

Cycles. 24 a 64 amostras com denoise costumam bastar; conferir se a espuma não ferve entre quadros.
EEVEE serve de prévia: no teste, o fio saiu serrilhado e o copo sem a luz rebatida. Vapor pesa quando
a câmera olha através dele: render separado e somar na montagem também funciona. Volume vindo de
arquivo (sequência VDB) toca no quadro errado se `frame_offset` não for o primeiro quadro menos 1.
Conferir o nome do arquivo em três quadros.

## Limites

Copo tem de ser redondo e ficar parado. O fio não quebra em gotas nem abre ao bater. Vapor não desvia
do fio nem da mão. Se o nível sobe muito rápido (encher em menos de 2 s), a superfície calma denuncia:
simular. A forma foi conferida por conta (volume, queda, foco) e a aparência em stills de café, chá e
leite. Um vídeo inteiro foi renderizado (espresso, 4 s, 1280×720, 16 amostras com denoise): fio, bolhas e
espuma estáveis entre quadros, ~1 min por quadro em 4 núcleos sem placa de vídeo.

A receita da bolha em três peças, da espuma e do vapor veio do estudo de `espresso-pour-sim` (MIT,
github.com/jackspiluttini/espresso-pour-sim), que simula o líquido de verdade na placa de vídeo e
chega muito perto da filmagem. O código aqui é próprio.
