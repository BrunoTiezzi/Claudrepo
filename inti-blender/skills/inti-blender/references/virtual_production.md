# Cenários para virtual production

Scripts: `lugar_real.py`, `foto_em_3d.py`, `usd_cenario.py`, com `antes_do_render.py` e `luz.py`.
**Ainda não testado dentro do Unreal**: aqui se confere o arquivo, não o motor. Abrir no Unreal
da pessoa antes do dia da filmagem e contar o que aconteceu.

## Antes de construir, perguntar

O que a câmera real vai fazer (parada, trilho, livre) e o que fica entre ator e cenário. Isso
escolhe a técnica, da mais barata à mais cara:

| Movimento da câmera | Cenário |
|---|---|
| parada | imagem no fundo |
| pequeno (até ~5 % da distância ao objeto mais perto) | foto com relevo (`foto_em_3d`) |
| livre | geometria inteira |

O número de 5 % é ponto de partida, não medida: testar com a câmera virtual no extremo do trilho
e procurar buraco atrás dos objetos.

## Lugar que existe

Precisa de dois arquivos, que a pessoa baixa ou autoriza baixar:

- **Prédios**: openstreetmap.org → Exportar → `.osm` (poucas quadras; área grande é recusada).
- **Relevo**: ladrilho SRTM `.hgt`, ou `.asc` do OpenTopography em graus.

```python
C = centro_do_lugar('/abs/mapa.osm', 'Museu de Arte')
terra = relevo('Terreno', *ler_hgt('/abs/S24W047.hgt.gz', C, 400))
P = predios('/abs/mapa.osm', C, raio=250, terreno=terra);  print(P['relatorio'])
```

Provado com a Avenida Paulista real (139 prédios em 230 m, menos de 1 s). O que esse teste ensinou:

- **Tag de altura não é medida.** O mapa dá 70 m de altura ao MASP: é o comprimento do vão. Por
  isso nada do mapa entra como `medido`. Prédio que aparece no quadro: conferir com foto de rua e
  contagem de andares (~3 m residencial, ~3,8 m comercial).
- **Coordenada digitada de memória erra.** O centro caiu a 60 m do museu. Usar
  `centro_do_lugar`, ou o ponto copiado do mapa.
- **O relevo SRTM é da superfície**, um ponto a cada 30 m: em cidade densa inclui prédio e árvore,
  e a rua sai ondulada. Para câmera na altura da rua, passar `terreno=None` (chão plano) ou usar
  modelo de terreno da prefeitura.
- Serve de fundo e de silhueta. Fachada, árvore, fio e carro não vêm no mapa.
- Origem sempre no set: em coordenadas de mapa cruas o vértice pula de meio em meio metro.
- Creditar "© OpenStreetMap contributors" (ODbL) se o cenário for publicado.

## Foto que vira cenário

1. Câmera da foto primeiro (`references/reconstrucao.md`): sem o FOV certo, o relevo sai torto.
2. Mapa de profundidade. **Licença antes de tudo**: há modelo aberto com pesos só para uso não
   comercial (MoGe é um deles). Para trabalho de cliente, usar um com licença comercial e guardar
   o nome dele. Gerar custa crédito ou máquina: dizer o preço antes.
3. A maioria entrega profundidade **relativa**. `profundidade_relativa(D, pontos)` acha a escala com
   3 ou mais pontos de distância conhecida, em profundidades bem diferentes; erro acima de 5 %
   quer dizer ponto mal lido ou modelo ruim. Se já é métrica mas a sala saiu grande ou pequena,
   `escala_por_medida` com uma medida só (porta, mesa).
4. `malha_de_profundidade` corta o contorno dos objetos. Buraco atrás deles é esperado: tampar com
   um fundo pintado ou uma segunda camada.
5. Objeto que o ator toca ou contorna é modelado de verdade, por cima.

Testado com profundidade perfeita de cena sintética. Modelo real erra mais, sobretudo em vidro,
espelho e céu.

## Levar ao Unreal

| Formato | Quando |
|---|---|
| USD | cenário com versões, câmera animada, equipe trocando peças |
| FBX | caminho antigo e previsível para malha |
| glTF | visualizar rápido, web |

`exportar_usd(caminho)` exporta e **confere contra a cena**: metros, Z para cima, tamanho de cada
malha, lente. Ler o relatório inteiro.

- **Material procedural não viaja** de forma confiável em nenhum dos três. O relatório lista quais: assar em textura.
- **Luz não viaja com o mesmo número.** Medido no Blender 4.4, 4.5 e 5.3: sol 3 vira 0,75 (÷ 4) e luz de área 100 vira
  31,8 (÷ π). Usar como proporção entre as luzes e acertar a exposição no motor.
- `exposicao_nas_luzes()` antes: o motor não conhece o slider do Blender.
- Face de costas some no motor. `antes_do_render()` avisa as que a câmera vê.
- Duas faces no mesmo plano piscam no motor: afastar 1 mm ou apagar a de trás.
- Objetos duplicados com malha comum (Alt+D) saem como cópias, não como instâncias.
- Eixos e unidades, para conferir à mão: Unreal = (X, −Y, Z) em centímetros.

**Versões do cenário** (mesa no centro ou no canto, com ou sem quadro), sem tocar no arquivo base:

```python
variantes_usd('/abs/sala_versoes.usda', 'sala.usdc', '/root/Mesa', 'posicao',
              {'centro': {}, 'canto': {'loc': (1.8, 2, .4)}, 'sem': {'visivel': False}})
```

Reexportar a sala não perde as versões. A troca na hora da filmagem é um menu.

## Conferência antes do dia

1. `antes_do_render()` sem erro. 2. `exportar_usd` diz CONFERE. 3. Aberto no Unreal: medir a porta
com a régua do motor. 4. Câmera virtual com o **sensor e a lente da câmera real**. 5. Horizonte
do cenário na altura da câmera real. 6. Rodar o movimento inteiro e olhar as beiradas.
