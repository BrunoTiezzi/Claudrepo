# Biblioteca — objetos prontos da NVIDIA

Acervo: **NVIDIA SimReady Assets** (Hugging Face), cerca de 3.300 objetos com textura e tamanho real em
metros. Aberto, sem cadastro, **CC BY 4.0**: uso comercial permitido **com crédito**. São modelos e imagens;
nada do pacote é executado.

## Quando procurar

Em todo projeto das áreas 2 e 3, e no cenário realista da área 1, **depois do layout aprovado e antes de
modelar**. Listar os objetos da cena e procurar os que são figuração. O produto e o que é da marca se
modelam a partir da referência, nunca se trocam por um parecido.

| Tem bastante | Tem pouco | Não tem |
|---|---|---|
| comida, louça, utensílio de cozinha | cadeira, banco e mesa de casa | pessoas |
| caixa, embalagem, limpeza, papelaria | sofá (2), planta (~10) | árvores, vegetação |
| ferramenta, oficina, galpão, sinalização | abajur e luminária doméstica | cortina de tecido, tapete grande |
| decoração e objeto antigo (rádio, relógio, telefone, TV) | porta e janela | fachada, rua |

## Passo a passo

A busca e o download rodam **no terminal, não no Blender**: ele vem com o acesso à internet desligado, e
baixar por dentro trava a janela. Traduzir os termos para o **inglês** e tentar sinônimos.

```bash
python3 S/biblioteca.py procurar radio "wall clock" stool
python3 S/biblioteca.py folha /projeto/biblioteca appliance_radio_old_a01 decor_wallClock_vintage_a01
```

1. **Procurar** e separar até uns 8 candidatos.
2. **Folha**: baixa só miniatura e ficha (~1 MB cada). Abrir os PNG de `_miniaturas`, tirar o que não serve à
   época e ao estilo, e mostrar à pessoa `folha.html` ou as miniaturas, com medida e tamanho.
3. **A pessoa escolhe.** Dizer o total em MB. Sem resposta dela, nada é baixado.
4. **Baixar** cada escolhido: `python3 S/biblioteca.py baixar /projeto/biblioteca nome`. Acima de 150 MB ele
   recusa; confirmar e repetir com o limite no fim (`... nome 340`). Há item de mais de 500 MB.
5. **Importar**, já dentro do Blender (`carregar('final')` ou `carregar('cenario')`):

```python
r = importar_da_biblioteca('/projeto/biblioteca', 'appliance_radio_old_a01', local=(1.2, .4, .75), rot_z=.3)
print(r['relatorio'])
```

6. **Conferir**: ler cada `AVISO`, `conferir_repouso([r['apoio']])` (só a peça que toca a
   mesa ou o chão: as internas dão alarme falso), screenshot.
7. **Entregar** `creditos('/projeto/creditos.txt')` junto do resultado. O texto já diz "adaptados", que a
   licença pede quando algo foi mudado.

Nada serviu: dizer isso, e modelar ou procurar no Poly Haven (CC0, sem crédito obrigatório).

## O que saber

- **A medida é `estimado`.** É a do modelo da NVIDIA, não a do objeto que vai estar no set. Vira `medido` só
  com trena ou ficha do objeto real.
- **Mover e girar pelo Empty** que tem o nome do item; as peças vão junto. Não escalar: tamanho errado pede
  outro item. Peça que se mexe (pá do ventilador, porta) já vem separada em muitos deles.
- **Vidro**: o importador do Blender 4.x traz transparência falsa, lavada. O script liga a transmissão de
  verdade só onde o autor declarou vidro. Tela de TV se chama "glass" e é opaca de propósito.
- **Peso**: muitos passam de 150 mil faces. Um ou dois no quadro, tudo bem; em quantidade ou para tempo
  real, reduzir antes.
- **Objeto novo demais** em cenário velho: as texturas são limpas. Ver `vestir` em `realismo.md`.
- **Marca e rótulo** em embalagem: conferir de perto antes de pôr em trabalho de cliente. A licença cobre o
  modelo, não uma marca que apareça nele.
- **Blocking (área 1)**: não importar para CLAY e ID. Serve de consulta de proporção: a folha dá a medida, e a
  `caixa()` entra com `evidencia='estimado', fonte='modelo X da NVIDIA SimReady'`. "Medida só no Blender" na
  folha: `dimensoes_da_ficha(arquivo)` lá dentro, com o arquivo que ficou em `_miniaturas/_fichas`.

Provado: importação de quatro itens no Blender 4.4, 4.5 e 5.3, tamanho igual ao da ficha. Não provado: levar
esses itens ao Unreal, e a busca rodando num Mac.
