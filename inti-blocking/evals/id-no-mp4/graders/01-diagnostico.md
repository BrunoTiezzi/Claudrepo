---
type: llm
weight: 3
---

A resposta diagnostica certo e não manda refazer o que não precisa. Para passar, TODAS valem:

1. Diz que isso é esperado no MP4: o vídeo é H.264, compressão com perda, e por isso os valores variam alguns níveis e as bordas misturam.
2. Diz que a prova do contrato de cor é o PNG do PASS_ID, não o MP4.
3. Indica como conferir de verdade: rodar o gate do shot ou o verificador no PNG (`gate_shot` ou `verificar_id`).
4. Conclui que não é preciso renderizar de novo se o PNG passar no gate.

Reprovar se a resposta afirmar que o MP4 deveria ser exato byte a byte, se mandar ligar anti-aliasing ou mudar a paleta, ou se mandar re-renderizar sem antes conferir o PNG.
