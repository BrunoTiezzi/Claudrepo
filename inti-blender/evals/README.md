# Evals da inti-blender

Cobrem a área de blocking; as áreas novas têm teste de código em `testes/teste_areas.py`, `testes/teste_liquidos.py`, `testes/teste_biblioteca.py` e `testes/teste_revisao.py`,
mas ainda não têm eval.

Casos que medem se a skill muda o comportamento do agente. Rodam com
`claude plugin eval`, na sua máquina e na sua conta — cada execução é uma
sessão do Claude, então custa uso.

| Caso | Tag | O que mede | Precisa de |
|---|---|---|---|
| `evidencia-honesta` | `barato` | declara `medido` / `estimado` / `chutado` certo e usa os helpers | nada |
| `id-no-mp4` | `barato` | sabe que o MP4 do ID tem perda e que a prova é o PNG | nada |
| `camera-de-uma-referencia` | `python` | recupera lente, altura e tilt de uma imagem (câmera real: 40 mm, 1,25 m, −5°) | Bash; `python3` com numpy e Pillow |
| `blocking-com-gate` | `blender` | monta a cena, passa no gate antes do vídeo, entrega passes, manifesto e evidência | Bash; `blender` no PATH |

## Rodar

A partir da pasta do plugin (`inti-blender/`). Os dois baratos, uma vez cada, com
e sem a skill:

```bash
claude plugin eval . --tag barato --runs 1 --no-publish
```

O da câmera (casos com shell precisam do grant na linha de comando):

```bash
claude plugin eval . --case camera-de-uma-referencia --runs 1 --no-publish --allow-tools Bash Write
```

O de blocking completo:

```bash
claude plugin eval . --case blocking-com-gate --runs 1 --no-publish --allow-tools Bash Write Edit
```

Sem `--runs 1` cada caso roda 3 vezes. Sem `--no-publish` o relatório também sobe
para o claude.ai. O resultado fica em `evals/results/<data>/report.html`.

No Linux, os casos com Bash exigem `bubblewrap` e `socat` instalados; sem eles a
execução é recusada.

## O que já foi rodado

Uma execução por caso, Claude Code 2.1.354:

| Caso | Com a skill | Sem a skill | Custo |
|---|---|---|---|
| `evidencia-honesta` | 1,0 | 0,2 | US$ 0,41 os dois, com e sem |
| `id-no-mp4` | 1,0 | 0,0 | (idem) |
| `camera-de-uma-referencia` | 1,0 | 0,8 | US$ 0,50 com e sem |
| `blocking-com-gate` | não validado | — | ~US$ 0,45 por tentativa |

`camera-de-uma-referencia` distingue pouco: sem a skill o modelo também acertou a
câmera desse render limpo (40 mm, 1,26 m, −5°) e só perdeu o ponto de usar o solver.
Serve como teste de regressão do `camera_de_ref.py`, não como prova de que a skill
faz diferença. Uma foto real ou uma imagem de IA seria um caso mais exigente.

`blocking-com-gate` só foi visto **reprovando**: no ambiente de teste o Bash do
eval não conseguia gravar na pasta de trabalho (o harness rodava como root), então
os MP4 não saíam. Nas duas tentativas o agente disse isso em vez de declarar
pronto, e os graders reprovaram como deviam. O caminho em que ele passa ainda
precisa ser rodado numa máquina com Blender.

Uma execução por caso é pouco: o resultado varia entre execuções. Antes de usar
como régua, rodar com as 3 execuções padrão.

## Formato

Cada caso é uma pasta com `prompt.md` (frontmatter + o pedido, escrito como a
pessoa escreveria) e `graders/*.md`. Os tipos usados aqui: `llm` (rubrica no
corpo), `regex`, `tool_used`, `file_exists`. Arquivos de entrada entram por
`case.yaml` → `context.add_dirs`, com caminho relativo à pasta do caso.

A resposta certa de um caso fica só no grader, nunca numa pasta que o agente
enxerga — e nunca na documentação da skill.
