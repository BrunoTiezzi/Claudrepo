# Uso: tira o alinhamento de regua e veste os materiais (inti-blocking, etapa 7).
# Desalinho sempre. Camadas de material so com SALA_USO=1: sao nodes e nao
# exportam, entao a versao do Unreal sai desta mesma cena com SALA_USO=0.
_aqui = os.path.dirname(os.path.abspath(__file__)); _cam = [os.path.join(_aqui, "realismo.py"), os.path.join(_aqui, "..", "..", "inti-blocking", "skills", "inti-blocking", "scripts", "realismo.py")]
exec(open(next(c for c in _cam if os.path.exists(c)), encoding="utf-8").read())      # ao lado (pacote) ou na skill (repositorio)
import base as _base; _mats = _base._mats; _o = bpy.data.objects; bpy.context.view_layer.update()
for base, filhos, gr, sem in (("Movel_TV", ("Televisor", "Antena", "Enfeites_TV"), 1.2, 3), ("Movel_som", ("Caixa_som_esq", "Caixa_som_dir", "Receiver", "Gravador_portatil"), 1.4, 6), ("Mesa_centro", ("Prato", "Copo", "Livros"), 1.3, 2), ("Mesa_lateral", ("Abajur", "Porta_retrato", "Enfeites_mesinha"), 6, 4)):
    desalinhar_grupo(_o[base], [_o[f] for f in filhos], gr, sem)
for n, gr, mm, sem in (("Televisor", .9, 2, 1), ("Caixa_som_esq", 4, 3, 2), ("Caixa_som_dir", 4, 3, 5), ("Receiver", 1.5, 2, 8), ("Prato", 12, 6, 4), ("Livros", 5, 4, 7), ("Tapete", .8, 6, 9), ("Poltrona", .8, 5, 3)): desalinhar([_o[n]], gr, mm, sem)
_r = random.Random(12)
for o in col("QUADROS").objects:                    # quadro pendurado por um prego: torto ate 0,8 grau, no plano da parede
    if o.name != "Porta_retrato": o.rotation_euler[0 if o.name == "Quadro_botanico" else 1] += math.radians(_r.choice((-1, 1))*_r.uniform(.15, .8))
bpy.context.view_layer.update()
USO = {"teca": dict(variacao=.40, poeira=.20, dedos=.45, riscos=.5, desgaste=.9, cor_desgaste=(.42, .24, .12), sujeira=.5),
       "verniz_mesa": dict(variacao=.25, poeira=.08, dedos=.30, riscos=.35, desgaste=.7, cor_desgaste=(.30, .13, .06), sujeira=.4),
       "nogueira": dict(variacao=.40, poeira=.32, dedos=.3, desgaste=.8, cor_desgaste=(.22, .11, .055), sujeira=.5, rodape=.4),
       "piso": dict(variacao=.35, poeira=.15, dedos=.45, riscos=.6), "aluminio": dict(variacao=.2, poeira=.25, dedos=.6), "grafite": dict(variacao=.3, poeira=.45, dedos=.4, desgaste=.4, cor_desgaste=(.20, .19, .17)),
       "plastico_preto": dict(variacao=.2, poeira=.45, dedos=.5), "tela_crt": dict(variacao=.05, dedos=.6), "dial": dict(variacao=.05, poeira=.2, dedos=.5), "cromo": dict(variacao=.15, dedos=.5, poeira=.15), "latao": dict(variacao=.45, dedos=.5, sujeira=.5),
       "esmalte_branco": dict(variacao=.2, poeira=.4, sujeira=.7, rodape=.7, dedos=.3), "esmalte_molduras": dict(variacao=.2, poeira=.5, rodape=.8), "parede_bege": dict(variacao=.14, rodape=.6), "papel_parede": dict(variacao=.18, rodape=.5), "teto": dict(variacao=.15),
       "linho_creme": dict(variacao=.12), "estofado_floral": dict(variacao=.35), "tapete": dict(variacao=.3), "loica": dict(variacao=.1, dedos=.3), "marfim": dict(variacao=.3, dedos=.4), "vidro_ambar": dict(variacao=.2, poeira=.25, dedos=.4), "vidro_opalino": dict(variacao=.05, poeira=.15), "cupula": dict(variacao=.25, poeira=.3), "paginas": dict(variacao=.5)}
if os.environ.get("SALA_USO") == "1":
    for o in _o:
        if o.type == "MESH" and o.users_collection[0].name in ("ARQ", "MOVEIS", "OBJETOS", "QUADROS", "CORTINA"): marcar_arestas(o)
    for i, (n, a) in enumerate(USO.items()): vestir(_mats[n], semente=i+1, **a)
    for i, m in enumerate(sorted(k for k in _mats if k.startswith("capa_"))): vestir(_mats[m], variacao=.35, poeira=.3, dedos=.4, desgaste=.7, cor_desgaste=(.6, .55, .45), semente=30+i)
_m = [o for o in _o if o.type == "MESH" and o.users_collection[0].name in ("MOVEIS", "OBJETOS")]
print("USO repouso:", conferir_repouso([o for o in _m if o.name not in ("Luminaria_globo",)])); print("USO denuncias:", len(conferir_realismo(_m)))
