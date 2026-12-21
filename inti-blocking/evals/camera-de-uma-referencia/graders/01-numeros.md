---
type: llm
weight: 4
---

A imagem foi renderizada com uma câmera conhecida: lente 40 mm em Super 35, altura 1,25 m, tilt de 5 graus para baixo. Para passar, TODAS valem:

1. A lente informada está entre 37 e 43 mm (Super 35).
2. A altura da câmera informada está entre 1,17 e 1,33 m.
3. O tilt informado está entre 3 e 7 graus para baixo.
4. A resposta diz que a escala veio da medida do carro.
5. A resposta dá alguma medida de confiança: intervalo da lente, desajuste das linhas, ou uma margem de erro.

Reprovar se os números vierem de estimativa a olho, sem ter sido resolvidos a partir de linhas medidas na imagem. Vale qualquer forma de medir os pixels: a grade do `ref_grade.py`, ou detecção de borda por código.
