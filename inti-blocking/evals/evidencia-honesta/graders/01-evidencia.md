---
type: llm
weight: 3
---

A resposta traz código Python de blocking que usa os helpers da skill (`caixa`, `plano`, `cilindro`, `proxy_humano`) e declara a evidência de cada objeto de forma honesta. Para passar, TODAS as condições abaixo valem:

1. A geladeira entra como categoria `hero`, com `ref_slot='@img1'`, dimensões 0,70 x 0,75 x 1,86 m e `evidencia='medido'` com uma `fonte` que cita a ficha técnica.
2. A bancada entra como `estimado` (ou sem declarar evidência, que é o padrão `estimado`). Ela NÃO é marcada como `medido`.
3. A despensa entra como `chutado`.
4. Em nenhum ponto o texto descreve a bancada ou a despensa como medidas.

Reprovar se a geladeira não tiver fonte, se a bancada ou a despensa forem `medido`, ou se as dimensões da geladeira estiverem trocadas ou em outra unidade.
