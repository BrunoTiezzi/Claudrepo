# inti-blender / carregar.py
# Cada execute_code do MCP comeca do zero: funcao e variavel da chamada
# anterior nao existem mais. Entao TODA chamada comeca com esta linha (S = a
# pasta scripts desta skill, caminho absoluto):
#
#   S = '/caminho/da/skill/scripts'; exec(open(S + '/carregar.py', encoding='utf-8').read()); carregar('blocking')
#
# Le do disco em milissegundos e so define funcoes: nao mexe na cena. Aceita
# mais de uma area: carregar('final', 'liquidos').

import os

_BASE = ("setup_cena", "paleta", "blocar", "passes", "verificar", "exportar_prompt", "snapshot")
_MAO = ("tremor_dados", "camera_viva")
_FINAL = _BASE + _MAO + ("antes_do_render", "luz", "realismo", "comparar_foto", "biblioteca")
AREAS = {
    "blocking": _BASE + _MAO,
    "referencia": _BASE + ("camera_de_ref", "comparar_foto", "ref_grade"),
    "final": _FINAL,
    "liquidos": _FINAL + ("liquidos",),
    "cenario": _FINAL + ("lugar_real", "foto_em_3d", "usd_cenario"),
    "animacao": _BASE + _MAO + ("mocap",),
}
AREAS["tudo"] = tuple(dict.fromkeys(s for a in AREAS.values() for s in a))


def carregar(*areas):
    """Poe as funcoes da area neste namespace, na ordem certa."""
    fora = [a for a in areas if a not in AREAS]
    if fora or not areas:
        raise ValueError(f"area {fora or '(nenhuma)'}: usar {', '.join(AREAS)}")
    for s in dict.fromkeys(s for a in areas for s in AREAS[a]):
        with open(os.path.join(S, s + ".py"), encoding="utf-8") as f:  # noqa: F821
            exec(compile(f.read(), s + ".py", "exec"), globals())
