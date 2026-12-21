# Banheiro configurador — treino de three.js

Exercício inspirado no configurador de banheiro "three.js + SDF + WebGPU".
Aqui roda em **WebGL** (abre em qualquer navegador); os azulejos não usam
nenhuma textura: são desenhados por **funções de distância (SDF)** no shader.

Abra `index.html` num servidor local (`python3 -m http.server`) e leia o código
na ordem das seções numeradas.

## Mapa do código

| Seção | O que treina |
|---|---|
| 0. Dados | Configurador como dados: cores, formatos, acabamentos e horas do dia são arrays |
| 1. Renderer | Tone mapping ACES, sombras PCF suaves, `RoomEnvironment` como reflexo barato, lente em mm (`setFocalLength`) |
| 2. Shader | `tileField()` (SDF de 5 padrões), `heightAt()` (bisel), normal por diferenças finitas, filtragem por tamanho de pixel, `onBeforeCompile` |
| 3. Sala | `Shape` com furo para a janela, paredes que fazem sombra dos dois lados |
| 4. Objetos | `LatheGeometry` (banheira, vaso), `InstancedMesh` (folhas), `CanvasTexture` (vidro jateado) |
| 5. Luz | Sol `DirectionalLight` entrando pelo vão, `RectAreaLight` no vidro, interpolação entre horas do dia |
| 6–7. UI e loop | Botões → uniforms, câmera presa dentro do cômodo |

## Lições que apareceram construindo

- **Hash ruim vira desenho.** Um hash que dá valores parecidos para ids vizinhos
  desenha arcos na parede inteira. Teste o hash com ids inteiros consecutivos.
- **Tudo menor que um pixel precisa ser filtrado.** Rejunte de 2,5 mm a 3 m de
  distância ocupa 1/4 de pixel: sem filtro, ele bate com a grade e vira moiré.
  `fwidth()` diz quanto um valor varia dentro do pixel.
- **`fwidth(d)` falha nas quinas da SDF.** Para medir o pixel, use as coordenadas
  do plano (`length(fwidth(uv))`), que são lisas.

## Desafios (do mais fácil ao mais difícil)

1. Adicione uma cor nova e um acabamento "Craquelado" (rugosidade alta + manchas por peça).
2. Crie o padrão **losango** (quadrado girado 45°) em `tileField()`.
3. Faça o **chão** também configurável, com seu próprio painel.
4. Faça a **luz móvel**: uma `PointLight` que segue o mouse sobre as paredes (raycaster).
5. Troque a variação "feito à mão" por ruído de valor 2D em vez de seno.
6. Adicione **SSAO** ou **N8AO** com `EffectComposer` para sombrear os cantos.
7. Porte o shader para **TSL + WebGPURenderer** (`three/webgpu`): a mesma SDF escrita com nós.
