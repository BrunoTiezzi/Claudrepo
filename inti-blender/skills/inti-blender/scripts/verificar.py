# inti-blender / verificar.py
# Os gates. Nada aqui e opiniao: cada funcao devolve numero e PASSOU/FALHOU.
#
#   conferir_setup()   -> a cena esta metrica, honesta e sem escala a olho?
#   verificar_id(png)  -> o PASS_ID tem SO as cores do contrato, byte a byte?
#   gate_shot(shot)    -> inicio, meio e fim do move: ID exato + hero em quadro
#   autoteste()        -> o verificador reprova um ID estragado? (rodar 1x)
#
# Depende de: paleta.py, passes.py e setup_cena.py. numpy vem com o Blender.

import bpy
import numpy as np

FUNDO = "#000000"


def _pixels_png(caminho):
    """PNG -> array uint8 (N, 3), sem conversao de espaco de cor."""
    img = bpy.data.images.load(caminho, check_existing=False)
    try:
        img.colorspace_settings.name = "Non-Color"
        w, h = img.size
        if w == 0 or h == 0:
            raise RuntimeError(f"Nao consegui ler {caminho}.")
        buf = np.empty(w * h * img.channels, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = buf.reshape(-1, img.channels)[:, :3]
        return np.rint(arr * 255.0).astype(np.uint8)
    finally:
        bpy.data.images.remove(img)


def _contrato():
    """{(r,g,b): (hex, nome, categoria, ref_slot)} da cena, mais o fundo."""
    cores = {hex_para_bytes(FUNDO): (FUNDO, "(fundo)", "fundo", "")}  # noqa: F821
    for hx, nome, cat, slot in legenda():  # noqa: F821
        cores[hex_para_bytes(hx)] = (hx, nome, cat, slot)  # noqa: F821
    return cores


def analisar_id(arr, cores, tol=0):
    """Conta os pixels de `arr` (N,3 uint8) por cor do contrato.

    tol=0: so vale o byte exato (PNG). tol>0: vale a cor do contrato mais
    proxima, se nenhum canal diferir mais que `tol` (frame tirado de MP4).
    Devolve (por_cor {rgb: fracao}, fracao_estranha, [(rgb, fracao)] top 6).
    """
    total = len(arr)
    cod = (arr[:, 0].astype(np.int64) << 16) | (arr[:, 1].astype(np.int64) << 8) | arr[:, 2]
    unicos, cont = np.unique(cod, return_counts=True)
    chaves = list(cores)
    pal = np.array(chaves, dtype=np.int64)
    por_cor = {k: 0 for k in chaves}
    estranhas = []
    for c, n in zip(unicos.tolist(), cont.tolist()):
        rgb = ((c >> 16) & 255, (c >> 8) & 255, c & 255)
        if rgb in por_cor:
            por_cor[rgb] += n
            continue
        if tol > 0:
            dif = np.abs(pal - np.array(rgb)).max(axis=1)
            i = int(dif.argmin())
            if dif[i] <= tol:
                por_cor[chaves[i]] += n
                continue
        estranhas.append((rgb, n))
    estranhas.sort(key=lambda t: -t[1])
    fr_estranha = sum(n for _, n in estranhas) / total
    return (
        {k: v / total for k, v in por_cor.items()},
        fr_estranha,
        [(rgb, n / total) for rgb, n in estranhas[:6]],
    )


ARREDONDA = 1e-5        # fracao do quadro: ~20 pixels em 1080p


def verificar_id(caminho_png, tol=0, min_frac=0.002):
    """Confere um PNG do PASS_ID contra o contrato da cena.

    PASSA so se nao houver NENHUM pixel fora do contrato (com tol=0), fora o
    arredondamento de 1 nivel do proprio Workbench (ver ARREDONDA).
    min_frac: fracao minima do quadro para um ID contar como visivel
    (0.002 = 0,2 % = ~4 mil pixels em 1080p).
    """
    cores = _contrato()
    px = _pixels_png(caminho_png)
    por_cor, fr_estranha, top = analisar_id(px, cores, tol)
    # O Workbench arredonda 2-3 pixels de borda em 1 nivel (visto: 00AACC ->
    # 01AACC em 3 de 2 milhoes). So isso passa: 1 nivel E ate ARREDONDA do
    # quadro. Dither mexe em muitos pixels, AA mexe em muitos niveis: reprovam.
    if tol == 0 and 0 < fr_estranha <= ARREDONDA:
        pc1, fr1, top1 = analisar_id(px, cores, 1)
        if fr1 == 0.0:
            por_cor, fr_estranha, top = pc1, fr1, top1
    visiveis, ausentes, por_hex = [], [], {}
    for rgb, (hx, nome, cat, _slot) in cores.items():
        por_hex[hx] = por_cor[rgb]
        if cat in ("fundo", "neutro"):
            continue
        (visiveis if por_cor[rgb] >= min_frac else ausentes).append(hx)
    return {
        "ok": fr_estranha == 0.0,
        "arquivo": caminho_png,
        "estranhos_pct": round(fr_estranha * 100, 4),
        "cores_estranhas": [
            ("#%02X%02X%02X" % rgb, round(f * 100, 3)) for rgb, f in top
        ],
        "por_hex_pct": {hx: round(f * 100, 3) for hx, f in por_hex.items()},
        "visiveis": visiveis,
        "ausentes": ausentes,
    }


def autoteste():
    """Um check so vale se consegue falhar. Tres imagens sinteticas: a limpa
    tem de passar; a com borda misturada (AA ligado) e a com cor remapeada
    (Filmic/linear errado) tem de ser reprovadas."""
    cores = {(0, 0, 0): 0, (0, 255, 0): 1, (255, 170, 0): 2}
    limpa = np.zeros((1000, 3), np.uint8)
    limpa[300:600] = (0, 255, 0)
    limpa[600:] = (255, 170, 0)
    borda = limpa.copy()
    borda[299] = (0, 128, 0)
    remap = limpa.copy()
    remap[600:] = (255, 213, 0)
    r = {
        "limpa": analisar_id(limpa, cores)[1],
        "borda_misturada": analisar_id(borda, cores)[1],
        "cor_remapeada": analisar_id(remap, cores)[1],
    }
    if r["limpa"] != 0.0:
        raise RuntimeError("autoteste: a imagem limpa foi reprovada.")
    if r["borda_misturada"] == 0.0 or r["cor_remapeada"] == 0.0:
        raise RuntimeError("autoteste: o verificador deixou passar um ID estragado.")
    return "autoteste OK: limpa passa, borda misturada e cor remapeada reprovam"


def _hex_repetido():
    """{hex: [nomes]} de cores do contrato usadas por mais de um objeto."""
    d = {}
    for hx, nome, cat, _slot in legenda():  # noqa: F821
        if cat != "neutro":
            d.setdefault(hx, []).append(nome)
    return {hx: n for hx, n in d.items() if len(n) > 1}


def conferir_setup():
    """Gate da cena. Devolve a lista de problemas (vazia = passou)."""
    scn = bpy.context.scene
    p = []
    us = scn.unit_settings
    if us.system != "METRIC" or abs(us.scale_length - 1.0) > 1e-6:
        p.append("cena nao esta metrica 1u = 1m (rodar setup_cena)")
    vs = scn.view_settings
    if vs.view_transform != "Standard" or vs.look != "None":
        p.append(f"view transform '{vs.view_transform}' / look '{vs.look}': tem de ser Standard / None")
    if abs(vs.exposure) > 1e-6 or abs(vs.gamma - 1.0) > 1e-6:
        p.append("exposure/gamma fora de 0 / 1")
    if scn.render.dither_intensity != 0.0:
        p.append("dither ligado (corrompe o HEX): render.dither_intensity = 0")
    col = bpy.data.collections.get("PROXIES")
    if not col or not any(abs(o.get("altura", 0) - 1.75) < 0.01 for o in col.objects):
        p.append("falta o proxy humano de referencia de 1,75 m em PROXIES")
    for o in bpy.data.objects:
        if "hex" in o.keys() and max(abs(s - 1.0) for s in o.scale) > 1e-4:
            p.append(
                f"'{o.name}' tem escala {tuple(round(s, 3) for s in o.scale)}: "
                "dimensao mexida a mao. Refazer pelo helper com metros digitados"
            )
    for hx, nomes in _hex_repetido().items():
        p.append(f"{' e '.join(repr(n) for n in sorted(nomes))} com a mesma cor {hx} (copia com Shift+D "
                 "leva a cor junto): registrar(obj, categoria) na copia")
    for o in bpy.data.objects:
        if o.type == "CAMERA" and o.name.startswith("CAM_S"):
            d = o.data
            if d.sensor_fit != "HORIZONTAL":
                p.append(f"{o.name}: sensor_fit tem de ser HORIZONTAL")
            if min(abs(d.sensor_width - 24.89), abs(d.sensor_width - 36.0)) > 0.02:
                p.append(f"{o.name}: sensor {d.sensor_width:.2f} mm nao e Super 35 (24,89) nem full frame (36)")
    return p


def gate_shot(shot, dir_saida, frame_ini=None, frame_fim=None,
              exigir=None, min_frac=0.002):
    """Gate do shot: renderiza inicio, meio e fim nos dois passes e confere.

    PASSA quando, nos TRES frames:
      - o PASS_ID nao tem nenhum pixel fora do contrato;
      - todo objeto exigido ocupa pelo menos `min_frac` do quadro.
    exigir: nomes de objetos que tem de estar em quadro o move inteiro.
    Padrao: todos os de categoria 'hero'; sem hero na cena, as personagens.
    Personagem que sai de quadro num shot com hero vira AVISO. Passar [] para
    um shot em que ninguem precisa ficar.

    Devolve {'ok', 'frames', 'visiveis' (HEX vistos em algum frame, para a
    legenda do manifesto), 'relatorio' (texto)}. Abrir os tres CLAY antes de
    declarar o shot pronto: numero nao julga composicao.
    """
    contrato = {v[0]: v for v in _contrato().values()}
    elenco = [v[1] for v in contrato.values() if v[2] == "personagem"]
    if exigir is None:
        exigir = [v[1] for v in contrato.values() if v[2] == "hero"] or elenco
    hex_de = {v[1]: v[0] for v in contrato.values()}
    faltam = [n for n in exigir if n not in hex_de]
    if faltam:
        raise ValueError(f"exigir: sem contrato na cena: {faltam}")

    arquivos = render_checagem(shot, dir_saida, frame_ini, frame_fim)  # noqa: F821
    ok = True
    vistos = set()
    scn = bpy.context.scene
    n = max(arquivos) - min(arquivos) + 1
    linhas = [f"GATE — SHOT {shot}, frames {sorted(arquivos)}: {n} quadros = {n / scn.render.fps * scn.render.fps_base:.1f} s"]
    cam = bpy.data.objects.get(f"CAM_S{shot:02d}_LIMPA") or bpy.data.objects[f"CAM_S{shot:02d}"]
    teclas = [k.co[0] for alvo in (cam, cam.data) for fc in _curvas_da_camera(alvo) for k in fc.keyframe_points]  # noqa: F821
    if teclas and abs(max(teclas) - max(arquivos)) > 1:
        linhas.append(f"  AVISO: o move acaba no f{max(teclas):.0f} e o shot no f{max(arquivos)}: a duracao esta certa?")
    for hx, nomes in _hex_repetido().items():
        ok = False
        linhas.append(f"  {hx} em {sorted(nomes)} — FALHOU (uma cor, um objeto)")
    frames = {}
    for f, arq in sorted(arquivos.items()):
        r = verificar_id(arq["ID"], 0, min_frac)
        frames[f] = r
        vistos.update(r["visiveis"])
        if r["ok"]:
            linhas.append(f"  f{f}: ID exato — PASSOU")
        else:
            ok = False
            linhas.append(
                f"  f{f}: ID com {r['estranhos_pct']} % de pixels fora do "
                f"contrato — FALHOU. Piores: {r['cores_estranhas'][:3]}"
            )
        for nome in exigir:
            pct = r["por_hex_pct"][hex_de[nome]]
            if pct < min_frac * 100:
                ok = False
                linhas.append(f"  f{f}: '{nome}' ocupa {pct} % do quadro — FALHOU (minimo {min_frac * 100} %)")
            else:
                linhas.append(f"  f{f}: '{nome}' ocupa {pct} % do quadro")
        for nome in elenco:
            if nome not in exigir and r["por_hex_pct"][hex_de[nome]] < min_frac * 100:
                linhas.append(f"  f{f}: AVISO: personagem '{nome}' fora de quadro")
        linhas.append(f"  f{f}: abrir {arq['CLAY']}")
    fora = {hx: max(r["por_hex_pct"].get(hx, 0) for r in frames.values()) for hx, v in contrato.items()
            if v[2] not in ("fundo", "neutro") and hx not in vistos}
    miudos = [f"{contrato[hx][1]} ({hx}, {p} %)" for hx, p in fora.items() if p > 0]
    nunca = [f"{contrato[hx][1]} ({hx})" for hx, p in fora.items() if p == 0]
    if miudos:
        linhas.append(f"  Pequeno demais, sai da legenda (menos de {min_frac * 100} %; min_frac muda): " + ", ".join(miudos))
    if nunca:
        linhas.append("  Fora deste shot (saem da legenda): " + ", ".join(nunca))
    if not vistos:
        ok = False
        linhas.append("  Nenhum ID em quadro — FALHOU")
    linhas.append("RESULTADO: " + ("PASSOU" if ok else "FALHOU"))
    return {"ok": ok, "frames": frames, "visiveis": sorted(vistos),
            "relatorio": "\n".join(linhas)}
