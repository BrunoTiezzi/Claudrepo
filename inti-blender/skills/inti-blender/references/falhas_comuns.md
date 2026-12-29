# Falhas comuns — sintoma, causa, o que fazer

Procurar aqui antes de investigar do zero. Tudo abaixo apareceu de verdade nos testes
da skill (Blender 4.4, 4.5 e 5.3), salvo as linhas marcadas com `*`, que vêm da leitura do
código e ainda não foram vistas acontecendo.

Falhas de reconstrução de câmera têm tabela própria no fim de
`references/reconstrucao.md`.

## PASS_ID e cor

| Sintoma | Causa | O que fazer |
|---|---|---|
| Gate reprova e a pior cor é "quase" um HEX da paleta (`#FFD500` no lugar de `#FFAA00`, `#898989` no lugar de `#404040`) | `object.color` gravada na mão, com o byte direto; o Workbench lê essa cor como linear | Dar a cor só pelo helper (`registrar` / `hex_para_rgba` convertem para linear) |
| Gate reprova com dezenas de cores a ±1 nível do HEX (`#01FF01`, `#00FE00`) espalhadas pelo volume inteiro | Dither ligado | `config_pass_id()` de novo; conferir `render.dither_intensity == 0` |
| Gate reprova com cores misturadas nas bordas dos volumes (~1 % do quadro no Blender 5; um terço ou mais no 4.4) | Anti-aliasing do render ligado | `config_pass_id()`; não mexer em `display.render_aa` depois |
| Gate reprova com mais da metade do quadro fora do contrato | View transform AgX ou Filmic | `conferir_setup()`; voltar para Standard / look None |
| `#FFFFFF` entre as cores estranhas | Objeto sem contrato na cena: `primitive_add` solto, ou objeto que a pessoa criou | Recriar pelo helper, ou registrar com `registrar(obj, categoria)`; se for da pessoa, perguntar antes |
| Cor do MP4 não bate com o HEX (`#02FD03`) | Esperado: H.264 tem perda. ~80 % dos pixels saem exatos; bordas misturam | Não é falha. A prova do contrato é o PNG do gate |
| Hero "ocupa 0 % do quadro" só no último frame | O move tira o hero de quadro no fim | Corrigir o move, ou passar `exigir=[]` se o shot é mesmo sem hero |
| Legenda do prompt cita cor que não aparece no vídeo | Manifesto gerado sem `visiveis=` | `manifesto(shot, cena, visiveis=gate["visiveis"])` |
| Objeto secundário some no CLAY contra a mesa ou o chão | Cinza sobre cinza: só hero e personagem saem mais claros | Se importa no shot, é `hero`; senão, mudar altura ou ângulo da câmera |
| O vídeo da IA acelera e freia, e o prompt pedia velocidade constante | O modelo copia a curva do CLAY | `ritmo_camera(shot, 'constante')` e passes de novo (`do_clay_ao_video.md`) |
| O still ou o vídeo não mostra o que a referência tem de melhor | A câmera do blocking não enxerga aquilo | Conta da parede visível em `references/do_clay_ao_video.md`, antes de gerar |
| Dois renders exatamente iguais depois de uma mudança | A mudança não chegou: outro frame, outra câmera ou outro arquivo de saída | Conferir `scene.camera` e o frame |

## Render e versão do Blender

| Sintoma | Causa | O que fazer |
|---|---|---|
| `Couldn't open libEGL.so.1` ao renderizar em `blender -b` no Linux | Máquina sem bibliotecas de OpenGL; o Workbench precisa de GL mesmo em background | Instalar `libegl1` e o Mesa, ou renderizar na sessão com interface |
| `O render terminou mas ... nao existe` `*` | Diretório de saída sem permissão, ou caminho relativo resolvido em outro lugar | Passar caminho absoluto em `dir_saida` |
| Render do CLAY lento demais em máquina sem placa de vídeo | O Workbench usa todos os núcleos no processador | Um passe por vez; dividir em partes paralelas não acelera |
| Copo de vidro sai preto, como se fosse maciço | Quina alisada pelo sombreamento suave | `torno` de `liquidos.py`, ou marcar a aresta como viva |
| Só a base do copo sai preta | Vidro no mesmo plano da mesa | Subir o copo 0,2 mm |
| Objeto pequeno some quando a câmera chega perto | O corte de perto do Blender é 10 cm | `camera_macro`, ou `clip_start` em 0,002 |
| Desfoque nenhum, ou demais, em objeto pequeno | Cena ampliada: o f-stop deixou de ser o real | Trabalhar em metros; ampliada 100 vezes, dividir o f-stop por 100 |
| Timeout do socket no MCP durante o render `*` | Animação longa numa chamada só | `render_shot_pass` por passe, em chamadas separadas |

## Blocar

| Sintoma | Causa | O que fazer |
|---|---|---|
| `NameError` numa função ou variável que existia na chamada anterior | Cada `execute_code` começa do zero | Começar a chamada com a linha do `carregar.py` (SKILL.md, Fluxo). Não é ordem de colagem |
| `'...' ja existe` | O blocking rodou de novo, ou o nome é da pessoa | Mexer no objeto no lugar; apagar só se foi você que criou e ela não editou |
| `CAM_Sxx ja existe e esta animada` | Mudar posição por fora da animação não teria efeito | Editar os keyframes; lente e sensor podem mudar por `add_camera_shot` |
| Um helper passa a se comportar como outra função | Duas funções com o mesmo nome no namespace compartilhado (a última colada vence) | Não definir funções próprias com nome que a skill usa |
| `Faixa 'prop' esgotada` | Mais objetos com ID do que a faixa comporta | Fundir volumes num só, ou passar secundários para `neutro` (repete sem limite). Sem PASS_ID: `categoria=None` |
| `conferir_setup()` acusa dois objetos com a mesma cor | Copiado com Shift+D: a cor vai junto | `registrar(copia, categoria)` dá outra |
| `HEX ... ja pertence a ...` | `hex_fixo` repetido | Usar o HEX que o objeto tinha no shot anterior, não o de outro |
| `'medido' exige fonte` | `evidencia='medido'` sem `fonte` | Dizer de onde veio a medida; sem fonte, é `estimado` |
| `conferir_setup()` acusa "escala ... dimensão mexida à mão" | Alguém escalou o bloco no viewport | Se foi a pessoa, confirmar a dimensão com ela e recriar pelo helper com os metros novos |

## Cena que já existia

| Sintoma | Causa | O que fazer |
|---|---|---|
| `SEM SNAPSHOT nesta cena` com objetos dentro | A cena é da pessoa e a skill nunca passou por ela | `tirar_snapshot()` antes de mexer; não recriar nada do que está lá |
| Relatório diz `SEM KEYFRAME` | A pessoa moveu algo animado e não gravou | Perguntar: vale para o quadro ou para o move? Gravar antes de mudar de quadro |
| `comparar_snapshot()` lista coisas que você não fez | A pessoa editou entre as sessões | Manter as edições e contar a ela o que foi visto |
| Bloco voltou para o lugar antigo depois de rodar o blocking | Script rodado de novo por cima da edição da pessoa | `restaurar(snapshot, [nomes])` com o snapshot do estado dela |
| Objeto `medido` aparece como "a medida pode não valer mais" | Foi movido ou redimensionado depois de medido | Confirmar com a pessoa; atualizar com `evidencia(obj, ...)` |
| `get_scene_info` mostra objetos numa cena que devia estar vazia `*` | Arquivo errado aberto, ou cena de trabalho anterior | Não limpar: `comparar_snapshot()` e perguntar |

## Cenário realista

| Sintoma | Causa | O que fazer |
|---|---|---|
| Desgaste espalhado no meio da porta, não só na quina | Atributo de quina gravado por vértice, ou chanfro mais largo que 15 mm | `marcar_arestas` atual (grava por canto de face); `largura_max` maior se o chanfro for largo |
| `vestir` não mostra desgaste nem sujeira | `marcar_arestas` não rodou, ou o chanfro está só no modificador | Aplicar o modificador, ou chanfrar 1,5 a 2 mm, e rodar `marcar_arestas` em cada objeto |
| `vestir` pela segunda vez não muda nada | O material já está vestido (trava de propósito) | Partir do material limpo, ou ajustar os nodes com rótulo `realismo` |
| Camadas somem no Unreal ou no glTF | São nodes procedurais | Assar em textura antes de exportar |
| Linha de luz no canto entre paredes | Parede de uma face só | Espessura por fora, passando do canto |

## Cena final, virtual production e animação

| Sintoma | Causa | O que fazer |
|---|---|---|
| `NameError: _nos_todos` ou `TREMOR_DADOS` | Script colado sem a dependência | Usar `carregar(area)`, que traz as dependências |
| Céu ou parede lisa em faixas; imagem sem luz de verdade | A cena ainda está no modo blocking (dither 0, Workbench) | `preparar_final()` |
| Editei a câmera com tremor e o move sumiu | O tremor é assado na `CAM_Sxx` | Editar a `CAM_Sxx_LIMPA` e chamar `tremor` de novo |
| Objeto aparece no Blender e some no Unreal | Face de costas: o Blender mostra os dois lados | `antes_do_render()`; recalcular normais para fora |
| Deslocamento por gravação salta a cada volta | Tremor mais curto que o plano (`correndo` tem 3 s) | Outro tipo, ou menos força |
| `EXR comprimido` ou `nao tem grupos de luz` | Arquivo não veio de `render_grupos()` | `grupos_de_luz()` e depois `render_grupos()` |
| Mistura de luz com muito ruído | O denoise não limpa os grupos | Mais amostras, ou denoise no compositor |
| Variante do USD não muda nada | Cenário posto como subcamada, que vence a variante | `variantes_usd`, que usa referência |
| Cenário de mapa tremido, vértices em degrau | Coordenada de mapa crua, longe da origem | Centro no set (`centro_do_lugar`) |
| Rua ondulada, prédio enterrado | SRTM mede a superfície, com prédio e árvore | `terreno=None`, ou modelo de terreno |
| Contorno esticado como borracha na foto em 3D | Malha ligando frente e fundo | `corte` menor em `malha_de_profundidade` |
| `profundidade_relativa` com erro alto | Pontos quase à mesma distância, ou lidos na borda | 3 ou mais pontos espalhados, no miolo das superfícies |
| Pé travado e joelho estala | Alvo longe demais (`falta_mm` alto) | Baixar o quadril; `mistura` maior |
| `Blender esta com o acesso a internet desligado` na biblioteca | Busca ou download chamados pelo MCP | Rodar no terminal: `python3 biblioteca.py procurar ...` |
| `este Python nao tem certificados` | Python do Mac sem a lista de certificados | Usar o Python de dentro do Blender: `Blender.app/Contents/Resources/<versão>/python/bin` |
| A biblioteca não acha nada | Termo em português, ou o acervo não tem | Inglês e sinônimos; tabela do que tem em `biblioteca.md` |
