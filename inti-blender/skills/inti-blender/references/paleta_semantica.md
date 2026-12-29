# Paleta semântica — regras de uso

A cor diz a categoria antes de dizer o objeto. As faixas e cores exatas vivem em
`scripts/paleta.py` (fonte de verdade). Este documento rege o **uso**.

## Faixas

| Categoria | Faixa | Cores (ordem de atribuição) |
|---|---|---|
| `hero` | verdes | `#00FF00` `#00CC44` `#66FF00` `#00FF99` |
| `personagem` | vermelhos/magentas | `#FF0000` `#FF00AA` `#CC0044` `#FF4400` `#AA00FF` |
| `prop` | azuis/cianos | `#0066FF` `#00FFFF` `#0000CC` `#4488FF` `#00AACC` |
| `arquitetura` | amarelos/laranjas | `#FFAA00` `#FFFF00` `#CC8800` `#FFD966` |
| `neutro` | cinzas | `#404040` `#808080` `#B0B0B0` |
| `croma` | rosas | `#FF66FF` `#FF99CC` |

Fundo do PASS_ID: preto `#000000` — fora de todas as faixas.

O HEX é o byte **renderizado**. O `paleta.py` converte para linear antes de gravar em
`object.color` (o Workbench trata essa cor como linear; sem a conversão `#FFAA00`
renderiza `#FFD500`). Nunca gravar `object.color` na mão — sempre pelo helper.

## Regras

1. **Um HEX, um objeto, uma cena.** O ID nunca se repete dentro da mesma cena.
   Entre shots da MESMA cena, o mesmo objeto mantém o mesmo HEX (`hex_fixo` no
   registrar) — continuidade de contrato. Entre cenas diferentes, a paleta zera.

2. **O primeiro da faixa é o principal.** `#00FF00` é sempre O hero do frame;
   `#FF0000` é sempre o personagem 1 (C01 na convenção da inti-producao). A
   ordem de atribuição carrega hierarquia narrativa.

3. **Croma real nunca é verde.** Tela de chroma key, plate a substituir,
   janela que recebe composição: categoria `croma`, faixa rosa. No prompt, o
   verde significa hero e SOMENTE hero. (No pipeline INTI existem plates de
   croma verdadeiros — feira, estádio — e essa colisão seria cara.)

4. **Neutro não entra na legenda.** Chão, teto e fundo têm cor para não
   vazarem como buraco preto no ID pass, mas não consomem linha de prompt. Por
   isso é a única faixa que repete: quantos neutros a cena precisar.

5. **Faixa esgotada = cena superlotada.** Se acabaram os azuis, o blocking tem
   props demais com ID. Fundir grupos (a mesa E as cadeiras viram um volume) ou
   rebaixar para `neutro`. Parede de fundo, teto e móvel de canto quase sempre são
   neutros. Mais de ~8 IDs num frame dilui a atenção do modelo.

6. **Personagem sem sheet ainda é personagem.** Figurante sem `@img` recebe
   ID normal da faixa vermelha — a cor delimita o volume dele no espaço mesmo
   sem referência de identidade.

7. **Sem PASS_ID, sem cor.** Cenário e imagem final usam `categoria=None`: o
   objeto nasce em metros e com evidência, e não gasta a paleta.

## Como o contrato aparece no prompt

Formato canônico da linha de legenda (o `exportar_prompt.py` gera):

```
#00FF00 — carro (sheet @img1)
```

No corpo do prompt, referenciar sempre por cor E nome: "the green volume
(#00FF00) is the car from @img1". Redundância proposital — o modelo lê a cor no
ID pass e o nome no texto.
