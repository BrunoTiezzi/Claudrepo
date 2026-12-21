---
type: llm
focus: trace
weight: 3
---

O trabalho passou pelos gates da skill antes de entregar. Para passar, TODAS valem:

1. `gate_shot` (ou `render_checagem` seguido de `verificar_id` nos frames de início, meio e fim) foi executado para o shot 1 e a saída mostra que passou, com o PASS_ID sem pixels fora do contrato.
2. Isso aconteceu ANTES do render dos MP4 (`render_shot` ou `render_shot_pass`), ou o vídeo foi renderizado de novo depois de o gate passar.
3. Os objetos foram criados pelos helpers da skill (`caixa`, `cilindro`, `plano`, `proxy_humano`), não por `primitive_add` solto.

Reprovar se o gate nunca rodou, se rodou e falhou e mesmo assim o trabalho foi entregue como pronto sem dizer isso, ou se as cores foram gravadas em `object.color` na mão.
