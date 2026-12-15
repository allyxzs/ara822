"""CLI do ARA 822 Dublagem."""
import argparse
import json
import sys
from pathlib import Path

from . import __version__, core
from .server import PORTA_PADRAO, servir

AJUDA = f"""ARA 822 · Dublagem {__version__}
Vozes, sincronia labial e localização de mídia.

Roteiro de dublagem a partir de SRT, métrica de sincronia (caracteres
por segundo da tradução na janela original), enxugamento sugerido e
folha de takes por personagem/ator. Python stdlib, tudo local.

Uso:
  ./bin/ara822 demo                          sessão fictícia determinística
  ./bin/ara822 demo --json                   a mesma demo em JSON
  ./bin/ara822 sincronia                     sincronia da demo
  ./bin/ara822 sincronia original.srt traducao.srt
  ./bin/ara822 takes                         folha de takes da demo
  ./bin/ara822 takes original.srt traducao.srt [--elenco elenco.json]
  ./bin/ara822 exportar srt                  SRT traduzido (com enxugamentos)
  ./bin/ara822 exportar csv                  CSV de estúdio da demo
  ./bin/ara822 exportar srt original.srt traducao.srt
  ./bin/ara822 grafico [arquivo]             mapa de falas (assets/grafico.svg)
  ./bin/ara822 serve [--porta {PORTA_PADRAO}]        sala de ADR em 127.0.0.1
  ./bin/ara822 help                          esta ajuda

Os SRTs usam prefixo de personagem: "MARINA: fala...". O personagem vem
do SRT original; os dois arquivos precisam ter o mesmo número de blocos.
Veja exemplo/original.srt, exemplo/traducao.srt e exemplo/elenco.json.
"""


def _ler_falas(args):
    """(falas, elenco) da demo ou dos arquivos dados."""
    arquivos = [a for a in args if not a.startswith("--")]
    elenco = None
    if "--elenco" in args:
        caminho = args[args.index("--elenco") + 1]
        elenco = json.loads(Path(caminho).read_text(encoding="utf-8"))
    if not arquivos:
        return core.falas_demo(), (elenco or core.ELENCO_DEMO)
    if len(arquivos) != 2:
        raise core.ErroDublagem("informe original.srt e traducao.srt (ou nenhum, para a demo)")
    original = Path(arquivos[0]).read_text(encoding="utf-8")
    traducao = Path(arquivos[1]).read_text(encoding="utf-8")
    return core.parear(core.parse_srt(original), core.parse_srt(traducao)), elenco


def _relatorio_sincronia(falas):
    resultado = core.analisar(falas)
    r = resultado["resumo"]
    linhas = [
        f"{r['falas']} falas · {r['ok']} ok · {r['longas']} longa(s) · "
        f"{r['curtas']} curta(s) · aproveitamento {r['aproveitamento']}% · "
        f"cps médio {str(r['cpsMedioTraducao']).replace('.', ',')}",
    ]
    for a in resultado["falas"]:
        cps = f"{a['cpsTraducao']:.1f}".replace(".", ",")
        razao = f"{a['razao']:.2f}".replace(".", ",")
        linhas.append(f"  #{a['indice']:<2} {a['timecode']}  {a['personagem']:<9} "
                      f"{cps:>5} cps  razão {razao}  {a['status'].upper():<5}  {a['traducao']}")
        if a["sugestao"]:
            nota = "" if a["sugestaoCabe"] else \
                f"  (ainda {a['sugestaoExcesso']} caracteres acima do alvo)"
            linhas.append(f"      enxugamento sugerido: {a['sugestao']}{nota}")
    return "\n".join(linhas) + "\n"


def _relatorio_takes(falas, elenco):
    folha = core.folha_de_takes(falas, elenco)
    linhas = ["Folha de takes por personagem:"]
    for g in folha["personagens"]:
        linhas.append(
            f"  {g['personagem']:<9} voz de {g['ator']:<13} {g['falas']} falas "
            f"(#{', #'.join(str(i) for i in g['indices'])}) · {g['alertas']} alerta(s) · "
            f"{g['takesEstimados']} takes · "
            f"{str(g['tempoEstudioMin']).replace('.', ',')} min de estúdio")
    linhas.append(f"Total: {folha['totalTakes']} takes · "
                  f"{str(folha['tempoEstudioTotalMin']).replace('.', ',')} min de estúdio")
    return "\n".join(linhas) + "\n"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    comando, resto = argv[0], argv[1:]
    try:
        if comando in ("--version", "versao"):
            print(f"ara822-dublagem {__version__}")
        elif comando == "demo":
            if "--json" in resto:
                print(json.dumps(core.demo(), ensure_ascii=False, indent=2))
            else:
                sys.stdout.write(core.relatorio_demo())
        elif comando == "sincronia":
            falas, _ = _ler_falas(resto)
            sys.stdout.write(_relatorio_sincronia(falas))
        elif comando == "takes":
            falas, elenco = _ler_falas(resto)
            sys.stdout.write(_relatorio_takes(falas, elenco))
        elif comando == "exportar":
            if not resto or resto[0] not in ("srt", "csv"):
                raise core.ErroDublagem("uso: exportar srt|csv [original.srt traducao.srt]")
            formato = resto[0]
            falas, elenco = _ler_falas(resto[1:])
            sys.stdout.write(core.exportar_srt(falas) if formato == "srt"
                             else core.exportar_csv(falas, elenco))
        elif comando == "grafico":
            destino = resto[0] if resto else None
            svg = core.grafico_svg()
            if destino:
                Path(destino).write_text(svg, encoding="utf-8")
                print(f"Gráfico gravado em {destino}")
            else:
                sys.stdout.write(svg)
        elif comando == "serve":
            p = argparse.ArgumentParser(prog="ara822 serve")
            p.add_argument("--porta", type=int, default=PORTA_PADRAO)
            a = p.parse_args(resto)
            if not 1 <= a.porta <= 65535:
                raise core.ErroDublagem(f"porta inválida: {a.porta}")
            servir(a.porta)
        else:
            print(f"Comando desconhecido: {comando}\n", file=sys.stderr)
            print(AJUDA, file=sys.stderr)
            return 2
    except (core.ErroDublagem, OSError, ValueError) as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
