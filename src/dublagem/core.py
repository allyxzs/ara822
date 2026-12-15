"""Núcleo do ARA 822 Dublagem.

Roteiro de dublagem a partir de SRT (original + tradução pareados),
métrica de sincronia labial (caracteres por segundo da fala traduzida
contra a janela original), sugestão de enxugamento, folha de takes por
personagem/ator e exportação SRT/CSV de estúdio. Determinístico, offline.
"""
import csv
import io
import re
from dataclasses import dataclass, field

# Faixas de sincronia: razão entre caracteres (sem espaços) da tradução e
# do original. Acima de 1,15 a fala não cabe na boca; abaixo de 0,75 sobra
# boca mexendo sem som. CPS confortável de dublagem: até ~20.
RAZAO_MAX = 1.15
RAZAO_MIN = 0.75
CPS_MAX = 20.0

# Muletas e rodeios que o enxugamento corta primeiro (pt-BR de estúdio).
MULETAS = ["tipo assim", "sabe como é", "né", "tipo", "assim", "sabe",
           "então", "bem", "aí", "olha só", "veja bem"]
TROCAS = [
    ("a gente precisa", "precisamos"), ("a gente vai", "vamos"),
    ("a gente", "nós"), ("para poder", "para"), ("por causa de", "por"),
    ("no momento em que", "quando"), ("de uma vez por todas", "de vez"),
    ("muito obrigado", "obrigado"), ("muito obrigada", "obrigada"),
    ("com certeza", "certo"), ("eu acho que", "acho que"),
]


class ErroDublagem(Exception):
    pass


@dataclass
class Legenda:
    indice: int
    inicio: float  # segundos
    fim: float
    texto: str

    @property
    def duracao(self):
        return round(self.fim - self.inicio, 3)


@dataclass
class Fala:
    indice: int
    personagem: str
    inicio: float
    fim: float
    original: str
    traducao: str

    @property
    def duracao(self):
        return round(self.fim - self.inicio, 3)


def _parse_tempo(s):
    m = re.fullmatch(r"(\d+):(\d{2}):(\d{2})[,.](\d{3})", s.strip())
    if not m:
        raise ErroDublagem(f"timecode inválido: {s!r} (esperado HH:MM:SS,mmm)")
    h, mi, seg, ms = (int(x) for x in m.groups())
    return h * 3600 + mi * 60 + seg + ms / 1000


def formatar_tempo(segundos):
    ms = int(round(segundos * 1000))
    h, ms = divmod(ms, 3600000)
    mi, ms = divmod(ms, 60000)
    seg, ms = divmod(ms, 1000)
    return f"{h:02d}:{mi:02d}:{seg:02d},{ms:03d}"


def formatar_tc_curto(segundos):
    mi = int(segundos // 60)
    seg = segundos - mi * 60
    return f"{mi:02d}:{seg:05.2f}".replace(".", ",")


def parse_srt(texto):
    """Lê um SRT e devolve [Legenda]. Aceita BOM e linhas em branco extras."""
    texto = texto.lstrip("\ufeff").replace("\r\n", "\n").strip()
    if not texto:
        raise ErroDublagem("SRT vazio")
    legendas = []
    for bloco in re.split(r"\n\s*\n", texto):
        linhas = [l for l in bloco.split("\n") if l.strip()]
        if not linhas:
            continue
        if linhas[0].strip().isdigit():
            indice = int(linhas[0].strip())
            linhas = linhas[1:]
        else:
            indice = len(legendas) + 1
        if not linhas or "-->" not in linhas[0]:
            raise ErroDublagem(f"bloco {indice}: falta a linha de timecode com '-->'")
        ini, fim = linhas[0].split("-->", 1)
        inicio, fim_s = _parse_tempo(ini), _parse_tempo(fim)
        if fim_s <= inicio:
            raise ErroDublagem(f"bloco {indice}: fim ({fim.strip()}) não é depois do início")
        corpo = " ".join(l.strip() for l in linhas[1:]).strip()
        if not corpo:
            raise ErroDublagem(f"bloco {indice}: legenda sem texto")
        legendas.append(Legenda(indice, inicio, fim_s, corpo))
    if not legendas:
        raise ErroDublagem("nenhuma legenda encontrada no SRT")
    return legendas


def separar_personagem(texto):
    """'MARINA: fala' -> ('Marina', 'fala'); sem prefixo -> ('—', texto)."""
    m = re.match(r"^([A-ZÀ-Ú][A-ZÀ-Ú0-9 .'-]{1,30}):\s*(.+)$", texto)
    if m:
        return m.group(1).strip().title(), m.group(2).strip()
    return "—", texto.strip()


def parear(original, traducao):
    """Pareia legendas por ordem; o personagem vem do original."""
    if len(original) != len(traducao):
        raise ErroDublagem(
            f"original tem {len(original)} falas e a tradução {len(traducao)} — "
            "os SRTs precisam ter o mesmo número de blocos")
    falas = []
    for o, t in zip(original, traducao):
        personagem, texto_o = separar_personagem(o.texto)
        _, texto_t = separar_personagem(t.texto)
        falas.append(Fala(o.indice, personagem, o.inicio, o.fim, texto_o, texto_t))
    return falas


def caracteres(texto):
    """Caracteres que a boca precisa articular (sem espaços)."""
    return len(re.sub(r"\s+", "", texto))


def enxugar(texto, alvo):
    """Sugere versão mais curta: corta muletas, troca rodeios, apara.

    Devolve (sugestão, coube_no_alvo). Nunca inventa palavras novas.
    """
    sugestao = texto.strip()
    for de, para in TROCAS:
        sugestao = re.sub(rf"\b{re.escape(de)}\b", para, sugestao, flags=re.I)
    if caracteres(sugestao) > alvo:
        for muleta in MULETAS:
            if caracteres(sugestao) <= alvo:
                break
            sugestao = re.sub(rf"(?i)(^|[\s,]){re.escape(muleta)}(?=[\s,.!?]|$)",
                              r"\1", sugestao)
            sugestao = re.sub(r"\s+", " ", sugestao).replace(" ,", ",").strip(" ,")
    if caracteres(sugestao) > alvo:
        for extra in ["agora mesmo", "inteira", "inteiro", "mesmo", "muito", "só"]:
            if caracteres(sugestao) <= alvo:
                break
            sugestao = re.sub(rf"(?i)\b{re.escape(extra)}\b", "", sugestao)
            sugestao = re.sub(r"\s+", " ", sugestao).strip()
    sugestao = re.sub(r"\s+([,.!?])", r"\1", sugestao)
    sugestao = re.sub(r",([.!?])", r"\1", sugestao).strip(" ,")
    if sugestao and texto[:1].isupper():
        sugestao = sugestao[:1].upper() + sugestao[1:]
    return sugestao, caracteres(sugestao) <= alvo


def analisar_fala(fala):
    chars_o = caracteres(fala.original)
    chars_t = caracteres(fala.traducao)
    dur = fala.duracao
    cps_o = chars_o / dur if dur else 0
    cps_t = chars_t / dur if dur else 0
    razao = chars_t / chars_o if chars_o else 0
    if razao > RAZAO_MAX or cps_t > CPS_MAX:
        status = "longa"
    elif razao < RAZAO_MIN:
        status = "curta"
    else:
        status = "ok"
    alvo = int(chars_o * 1.05)
    sugestao, coube = (None, None)
    if status == "longa":
        sugestao, coube = enxugar(fala.traducao, alvo)
    return {
        "indice": fala.indice, "personagem": fala.personagem,
        "inicio": fala.inicio, "fim": fala.fim, "duracao": dur,
        "timecode": f"{formatar_tc_curto(fala.inicio)} → {formatar_tc_curto(fala.fim)}",
        "original": fala.original, "traducao": fala.traducao,
        "charsOriginal": chars_o, "charsTraducao": chars_t,
        "cpsOriginal": round(cps_o, 1), "cpsTraducao": round(cps_t, 1),
        "razao": round(razao, 2), "status": status,
        "sugestao": sugestao, "sugestaoCabe": coube,
        "excessoChars": max(0, chars_t - alvo) if status == "longa" else 0,
        "sugestaoExcesso": max(0, caracteres(sugestao) - alvo) if sugestao else 0,
    }


def analisar(falas):
    analises = [analisar_fala(f) for f in falas]
    contagem = {"ok": 0, "longa": 0, "curta": 0}
    for a in analises:
        contagem[a["status"]] += 1
    total = len(analises)
    return {
        "falas": analises,
        "resumo": {
            "falas": total,
            "personagens": sorted({a["personagem"] for a in analises}),
            "ok": contagem["ok"], "longas": contagem["longa"],
            "curtas": contagem["curta"],
            "aproveitamento": round(100 * contagem["ok"] / total) if total else 0,
            "duracaoTotalSeg": round(sum(a["duracao"] for a in analises), 1),
            "cpsMedioTraducao": round(
                sum(a["cpsTraducao"] for a in analises) / total, 1) if total else 0,
        },
    }


def folha_de_takes(falas, elenco=None):
    """Agrupa por personagem: falas, alertas, takes estimados e tempo.

    Takes estimados = 1 por fala + 1 retake por fala com alerta.
    Tempo de estúdio = 2 min de preparação por personagem + 45 s por take.
    """
    elenco = elenco or {}
    analises = [analisar_fala(f) for f in falas]
    por_personagem = {}
    for a in analises:
        g = por_personagem.setdefault(a["personagem"], {
            "personagem": a["personagem"],
            "ator": elenco.get(a["personagem"], "a escalar"),
            "falas": 0, "alertas": 0, "duracaoSeg": 0.0, "indices": []})
        g["falas"] += 1
        g["alertas"] += 1 if a["status"] != "ok" else 0
        g["duracaoSeg"] = round(g["duracaoSeg"] + a["duracao"], 1)
        g["indices"].append(a["indice"])
    folhas = []
    for g in por_personagem.values():
        g["takesEstimados"] = g["falas"] + g["alertas"]
        g["tempoEstudioMin"] = round(2 + g["takesEstimados"] * 0.75, 1)
        folhas.append(g)
    folhas.sort(key=lambda g: (-g["falas"], g["personagem"]))
    return {
        "personagens": folhas,
        "totalTakes": sum(g["takesEstimados"] for g in folhas),
        "tempoEstudioTotalMin": round(sum(g["tempoEstudioMin"] for g in folhas), 1),
    }


def exportar_srt(falas, usar_sugestoes=True):
    """SRT da tradução (com as sugestões de enxugamento aplicadas)."""
    blocos = []
    for f in falas:
        a = analisar_fala(f)
        texto = a["sugestao"] if (usar_sugestoes and a["sugestao"]) else f.traducao
        blocos.append(f"{f.indice}\n{formatar_tempo(f.inicio)} --> "
                      f"{formatar_tempo(f.fim)}\n{f.personagem.upper()}: {texto}")
    return "\n\n".join(blocos) + "\n"


def exportar_csv(falas, elenco=None):
    """CSV de estúdio: uma linha por fala, pronto para a planilha da sessão."""
    elenco = elenco or {}
    saida = io.StringIO()
    w = csv.writer(saida, lineterminator="\n")
    w.writerow(["indice", "personagem", "ator", "inicio", "fim", "duracao_s",
                "original", "traducao", "cps_traducao", "razao", "status", "sugestao"])
    for f in falas:
        a = analisar_fala(f)
        w.writerow([a["indice"], a["personagem"],
                    elenco.get(a["personagem"], "a escalar"),
                    formatar_tempo(a["inicio"]), formatar_tempo(a["fim"]),
                    f"{a['duracao']:.1f}", a["original"], a["traducao"],
                    f"{a['cpsTraducao']:.1f}", f"{a['razao']:.2f}", a["status"],
                    a["sugestao"] or ""])
    return saida.getvalue()


# ---------- demo determinística ----------

SRT_ORIGINAL_DEMO = """1
00:00:02,000 --> 00:00:05,000
MARINA: You promised you would wait for the bell.

2
00:00:06,000 --> 00:00:08,500
BARQUEIRO: The river waits for no one, girl.

3
00:00:09,500 --> 00:00:13,500
MARINA: Then take me to the other side right now, please.

4
00:00:14,500 --> 00:00:16,500
BARQUEIRO: Ticket first.

5
00:00:17,500 --> 00:00:21,000
TOMÁS: Marina! Wait! I brought your father's letter!

6
00:00:22,000 --> 00:00:25,500
MARINA: Turn back. Please, turn the ferry back.

7
00:00:26,500 --> 00:00:30,000
BARQUEIRO: The current decides now, not me.

8
00:00:31,000 --> 00:00:35,000
TOMÁS: I ran all the way from the station to catch you!

9
00:00:36,000 --> 00:00:38,000
MARINA: You came.

10
00:00:39,000 --> 00:00:43,000
BARQUEIRO: Hold on tight, both of you. The water is rising.
"""

SRT_TRADUCAO_DEMO = """1
00:00:02,000 --> 00:00:05,000
MARINA: Você prometeu que esperava o sino tocar.

2
00:00:06,000 --> 00:00:08,500
BARQUEIRO: O rio não espera ninguém, menina.

3
00:00:09,500 --> 00:00:13,500
MARINA: Então, tipo assim, a gente precisa atravessar para o outro lado agora mesmo, sabe?

4
00:00:14,500 --> 00:00:16,500
BARQUEIRO: Bilhete.

5
00:00:17,500 --> 00:00:21,000
TOMÁS: Marina! Espera! Eu trouxe a carta do teu pai!

6
00:00:22,000 --> 00:00:25,500
MARINA: Volta. Por favor, volta a balsa.

7
00:00:26,500 --> 00:00:30,000
BARQUEIRO: Quem decide agora é a correnteza.

8
00:00:31,000 --> 00:00:35,000
TOMÁS: Eu vim correndo da estação inteira só para te alcançar a tempo!

9
00:00:36,000 --> 00:00:38,000
MARINA: Você veio.

10
00:00:39,000 --> 00:00:43,000
BARQUEIRO: Segurem firme, vocês dois. A água está subindo.
"""

ELENCO_DEMO = {"Marina": "Lia Prado", "Barqueiro": "Rui Tavares", "Tomás": "Caio Menezes"}


def falas_demo():
    return parear(parse_srt(SRT_ORIGINAL_DEMO), parse_srt(SRT_TRADUCAO_DEMO))


def demo():
    falas = falas_demo()
    resultado = analisar(falas)
    resultado["titulo"] = "A Última Balsa — sessão de dublagem (demo)"
    resultado["elenco"] = ELENCO_DEMO
    resultado["takes"] = folha_de_takes(falas, ELENCO_DEMO)
    return resultado


def relatorio_demo():
    d = demo()
    r = d["resumo"]
    linhas = [
        "ARA 822 · Dublagem — demo \"A Última Balsa\"",
        f"{r['falas']} falas · {len(r['personagens'])} personagens · "
        f"{r['ok']} ok · {r['longas']} longa(s) · {r['curtas']} curta(s) · "
        f"aproveitamento {r['aproveitamento']}%",
        "",
        "Sincronia por fala (cps = caracteres/s da tradução na janela original):",
    ]
    for a in d["falas"]:
        marca = {"ok": "ok   ", "longa": "LONGA", "curta": "CURTA"}[a["status"]]
        cps = f"{a['cpsTraducao']:.1f}".replace(".", ",")
        razao = f"{a['razao']:.2f}".replace(".", ",")
        linhas.append(
            f"  #{a['indice']:<2} {a['timecode']}  {a['personagem']:<9} "
            f"{cps:>5} cps  razão {razao}  {marca}  {a['traducao']}")
        if a["sugestao"]:
            nota = "" if a["sugestaoCabe"] else \
                f"  (ainda {a['sugestaoExcesso']} caracteres acima do alvo — cortar mais)"
            linhas.append(f"      enxugamento sugerido: {a['sugestao']}{nota}")
    linhas += ["", "Folha de takes por personagem:"]
    for g in d["takes"]["personagens"]:
        linhas.append(
            f"  {g['personagem']:<9} voz de {g['ator']:<13} {g['falas']} falas · "
            f"{g['alertas']} alerta(s) · {g['takesEstimados']} takes · "
            f"{str(g['tempoEstudioMin']).replace('.', ',')} min de estúdio")
    linhas += [
        f"Total: {d['takes']['totalTakes']} takes · "
        f"{str(d['takes']['tempoEstudioTotalMin']).replace('.', ',')} min de estúdio",
        "",
        "Sala de ADR: ./bin/ara822 serve   ·   Exportar: ./bin/ara822 exportar srt",
        "",
    ]
    return "\n".join(linhas)


# ---------- gráfico SVG (mapa de falas) ----------

CORES_STATUS = {"ok": "#3f9e6b", "longa": "#d64541", "curta": "#e0a458"}
CORES_PERSONAGEM = ["#7fb3d5", "#f2c879", "#c39bd3", "#82c99b", "#e5989b"]


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def grafico_svg(falas=None):
    """Mapa de falas por personagem ao longo do tempo (SVG determinístico)."""
    falas = falas if falas is not None else falas_demo()
    analises = [analisar_fala(f) for f in falas]
    personagens = []
    for a in analises:
        if a["personagem"] not in personagens:
            personagens.append(a["personagem"])
    fim_total = max(a["fim"] for a in analises)
    W, margem_e, margem_d, topo = 980, 130, 30, 86
    altura_faixa, vao = 44, 18
    H = topo + len(personagens) * (altura_faixa + vao) + 56
    util = W - margem_e - margem_d
    escala = util / fim_total
    partes = [
        f'<rect width="{W}" height="{H}" fill="#14181f"/>',
        f'<text x="{margem_e}" y="38" font-family="Georgia, serif" font-size="25" '
        f'font-weight="bold" fill="#f2ead8">Mapa de falas — A Última Balsa (demo)</text>',
        f'<text x="{margem_e}" y="62" font-family="monospace" font-size="13" '
        f'fill="#9fb0c3">cada bloco é uma fala na sua janela original; a cor é a sincronia '
        f'(verde ok · vermelho longa · âmbar curta)</text>',
    ]
    # grade de tempo a cada 5 s
    t = 0
    while t <= fim_total:
        x = margem_e + t * escala
        partes.append(f'<line x1="{x:.1f}" y1="{topo - 8}" x2="{x:.1f}" y2="{H - 40}" '
                      f'stroke="#2a3242" stroke-width="1"/>')
        partes.append(f'<text x="{x:.1f}" y="{H - 20}" text-anchor="middle" '
                      f'font-family="monospace" font-size="12" fill="#9fb0c3">{t}s</text>')
        t += 5
    for i, nome in enumerate(personagens):
        y = topo + i * (altura_faixa + vao)
        cor_nome = CORES_PERSONAGEM[i % len(CORES_PERSONAGEM)]
        partes.append(f'<text x="{margem_e - 12}" y="{y + altura_faixa / 2 + 5}" '
                      f'text-anchor="end" font-family="Georgia, serif" font-size="16" '
                      f'fill="{cor_nome}">{_esc(nome)}</text>')
        partes.append(f'<rect x="{margem_e}" y="{y}" width="{util}" height="{altura_faixa}" '
                      f'fill="#1c222d" stroke="#2a3242"/>')
    for a in analises:
        i = personagens.index(a["personagem"])
        y = topo + i * (altura_faixa + vao) + 5
        x = margem_e + a["inicio"] * escala
        larg = max(6, a["duracao"] * escala)
        cor = CORES_STATUS[a["status"]]
        partes.append(
            f'<rect x="{x:.1f}" y="{y}" width="{larg:.1f}" height="{altura_faixa - 10}" '
            f'rx="4" fill="{cor}" opacity="0.88"/>')
        partes.append(
            f'<text x="{x + larg / 2:.1f}" y="{y + 22}" text-anchor="middle" '
            f'font-family="monospace" font-size="12" font-weight="bold" '
            f'fill="#14181f">#{a["indice"]}</text>')
        if a["status"] != "ok":
            partes.append(
                f'<text x="{x + larg / 2:.1f}" y="{y - 4}" text-anchor="middle" '
                f'font-family="monospace" font-size="11" fill="{cor}">'
                f'{a["cpsTraducao"]:.1f} cps</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
            f'width="{W}" height="{H}" role="img" '
            f'aria-label="Mapa de falas por personagem">\n'
            + "\n".join(partes) + "\n</svg>\n")
