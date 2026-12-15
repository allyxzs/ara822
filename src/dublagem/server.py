"""Servidor HTTP local (127.0.0.1) da sala de ADR."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from . import core
from .web import pagina_html

PORTA_PADRAO = 8220


def fazer_handler():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _json(self, codigo, obj):
            self._enviar(codigo, json.dumps(obj, ensure_ascii=False))

        def _erro(self, codigo, msg):
            self._json(codigo, {"erro": msg})

        def do_GET(self):
            caminho = urlparse(self.path).path
            try:
                if caminho == "/":
                    self._enviar(200, pagina_html(), "text/html; charset=utf-8")
                elif caminho == "/api/health":
                    self._json(200, {"ok": True, "agente": "ara822-dublagem",
                                     "porta": PORTA_PADRAO})
                elif caminho == "/api/demo":
                    self._json(200, core.demo())
                elif caminho == "/api/grafico.svg":
                    self._enviar(200, core.grafico_svg(),
                                 "image/svg+xml; charset=utf-8")
                elif caminho == "/api/sincronia":
                    self._erro(405, "use POST /api/sincronia com {original, traducao}")
                else:
                    self._erro(404, f"rota desconhecida: {caminho}")
            except Exception as e:  # pragma: no cover - rede de segurança
                self._erro(400, str(e))

        def do_POST(self):
            caminho = urlparse(self.path).path
            try:
                if caminho != "/api/sincronia":
                    self._erro(404 if caminho not in ("/", "/api/health", "/api/demo")
                               else 405, f"rota/método não permitido: POST {caminho}")
                    return
                tamanho = int(self.headers.get("Content-Length") or 0)
                if tamanho > 262144:
                    self._erro(400, "corpo grande demais (máx. 256 KiB)")
                    return
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
                original = corpo.get("original", "")
                traducao = corpo.get("traducao", "")
                if not original or not traducao:
                    raise core.ErroDublagem(
                        "informe {\"original\": \"...srt...\", \"traducao\": \"...srt...\"}")
                falas = core.parear(core.parse_srt(original),
                                    core.parse_srt(traducao))
                resultado = core.analisar(falas)
                resultado["takes"] = core.folha_de_takes(falas, corpo.get("elenco"))
                self._json(200, resultado)
            except (core.ErroDublagem, ValueError) as e:
                self._erro(400, str(e))

    return Handler


def criar_servidor(porta=PORTA_PADRAO):
    return ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler())


def servir(porta=PORTA_PADRAO):
    servidor = criar_servidor(porta)
    print(f"ARA 822 Dublagem — sala de ADR em http://127.0.0.1:{porta}/ "
          "(Ctrl+C para sair)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
