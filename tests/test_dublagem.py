import json
import os
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "src"))

from dublagem import core  # noqa: E402
from dublagem.server import criar_servidor  # noqa: E402


class TestSrt(unittest.TestCase):
    def test_parse_basico_e_personagem(self):
        falas = core.falas_demo()
        self.assertEqual(len(falas), 10)
        self.assertEqual(falas[0].personagem, "Marina")
        self.assertEqual(falas[0].inicio, 2.0)
        self.assertEqual(falas[0].duracao, 3.0)
        self.assertEqual(falas[4].personagem, "Tomás")

    def test_parse_recusa_erros(self):
        with self.assertRaises(core.ErroDublagem):
            core.parse_srt("")
        with self.assertRaises(core.ErroDublagem):
            core.parse_srt("1\nsem timecode\nfala\n")
        with self.assertRaises(core.ErroDublagem):
            core.parse_srt("1\n00:00:05,000 --> 00:00:02,000\nMARINA: oi\n")
        with self.assertRaises(core.ErroDublagem):
            core.parear(core.parse_srt(core.SRT_ORIGINAL_DEMO),
                        core.parse_srt("1\n00:00:01,000 --> 00:00:02,000\nMARINA: oi\n"))

    def test_formatar_tempo_ida_e_volta(self):
        self.assertEqual(core.formatar_tempo(3723.456), "01:02:03,456")
        self.assertEqual(core.formatar_tc_curto(65.5), "01:05,50")


class TestSincronia(unittest.TestCase):
    def test_demo_valores_fixos(self):
        d = core.demo()
        r = d["resumo"]
        self.assertEqual((r["falas"], r["ok"], r["longas"], r["curtas"]), (10, 7, 2, 1))
        self.assertEqual(r["aproveitamento"], 70)
        self.assertEqual(r["cpsMedioTraducao"], 9.8)
        longa = d["falas"][2]
        self.assertEqual(longa["status"], "longa")
        self.assertEqual(longa["cpsTraducao"], 17.2)
        self.assertEqual(longa["razao"], 1.73)
        self.assertEqual(longa["sugestao"], "Precisamos atravessar para o outro lado?")
        self.assertTrue(longa["sugestaoCabe"])
        curta = d["falas"][3]
        self.assertEqual((curta["status"], curta["razao"]), ("curta", 0.67))
        # demo determinística
        self.assertEqual(json.dumps(core.demo(), sort_keys=True),
                         json.dumps(d, sort_keys=True))

    def test_enxugar_corta_muletas_sem_inventar(self):
        sugestao, coube = core.enxugar(
            "Então, tipo assim, a gente precisa ir agora mesmo, sabe?", 30)
        self.assertNotIn("tipo assim", sugestao)
        self.assertNotIn("sabe", sugestao)
        self.assertIn("precisamos", sugestao.lower())
        self.assertTrue(coube)

    def test_takes_por_personagem(self):
        folha = core.folha_de_takes(core.falas_demo(), core.ELENCO_DEMO)
        self.assertEqual(folha["totalTakes"], 13)
        self.assertEqual(folha["tempoEstudioTotalMin"], 15.8)
        marina = next(g for g in folha["personagens"] if g["personagem"] == "Marina")
        self.assertEqual((marina["ator"], marina["falas"], marina["takesEstimados"]),
                         ("Lia Prado", 4, 5))

    def test_exportacoes(self):
        falas = core.falas_demo()
        srt = core.exportar_srt(falas)
        self.assertIn("MARINA: Precisamos atravessar para o outro lado?", srt)
        # o SRT exportado volta a ser lido pelo próprio parser
        self.assertEqual(len(core.parse_srt(srt)), 10)
        csv_texto = core.exportar_csv(falas, core.ELENCO_DEMO)
        linhas = csv_texto.strip().split("\n")
        self.assertEqual(len(linhas), 11)  # cabeçalho + 10 falas
        self.assertTrue(linhas[0].startswith("indice,personagem,ator"))

    def test_grafico_deterministico_e_confere_com_asset(self):
        svg = core.grafico_svg()
        self.assertEqual(svg, core.grafico_svg())
        with open(os.path.join(RAIZ, "assets", "grafico.svg"), encoding="utf-8") as f:
            self.assertEqual(svg, f.read())
        for nome in ("Marina", "Barqueiro", "Tomás"):
            self.assertIn(nome, svg)


class TestCli(unittest.TestCase):
    def rodar(self, *args):
        return subprocess.run([os.path.join(RAIZ, "bin", "ara822"), *args],
                              capture_output=True, text=True, timeout=30)

    def test_demo_sincronia_takes(self):
        demo = self.rodar("demo")
        self.assertEqual(demo.returncode, 0, demo.stderr)
        self.assertIn("10 falas · 3 personagens · 7 ok · 2 longa(s) · 1 curta(s)",
                      demo.stdout)
        sinc = self.rodar("sincronia", os.path.join(RAIZ, "exemplo/original.srt"),
                          os.path.join(RAIZ, "exemplo/traducao.srt"))
        self.assertIn("aproveitamento 70%", sinc.stdout)
        takes = self.rodar("takes")
        self.assertIn("Total: 13 takes", takes.stdout)
        self.assertIn("ara822-dublagem 1.0.0", self.rodar("--version").stdout)
        self.assertIn("sala de ADR", self.rodar("--help").stdout)

    def test_exportar_e_erro(self):
        self.assertIn("MARINA:", self.rodar("exportar", "srt").stdout)
        self.assertEqual(self.rodar("exportar", "pdf").returncode, 1)
        self.assertEqual(self.rodar("comando-que-nao-existe").returncode, 2)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.porta}"
        cls.thread = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def get(self, caminho):
        with urllib.request.urlopen(self.base + caminho, timeout=10) as r:
            return r.status, r.read().decode("utf-8")

    def test_pagina_sala_de_adr_sem_cdn(self):
        status, html = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("sala de ADR", html)
        self.assertIn("contagem", html)
        self.assertIn("Estante de falas", html)
        self.assertNotIn("https://", html.replace("https://www.w3.org", ""))

    def test_health_e_demo(self):
        _, corpo = self.get("/api/health")
        saude = json.loads(corpo)
        self.assertEqual((saude["ok"], saude["agente"], saude["porta"]),
                         (True, "ara822-dublagem", 8220))
        _, corpo = self.get("/api/demo")
        self.assertEqual(json.loads(corpo)["resumo"]["falas"], 10)
        status, svg = self.get("/api/grafico.svg")
        self.assertEqual(status, 200)
        self.assertIn("Mapa de falas", svg)

    def test_post_sincronia_e_erros(self):
        corpo = json.dumps({"original": core.SRT_ORIGINAL_DEMO,
                            "traducao": core.SRT_TRADUCAO_DEMO}).encode()
        req = urllib.request.Request(self.base + "/api/sincronia", data=corpo,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            dados = json.loads(r.read())
        self.assertEqual(dados["resumo"]["ok"], 7)
        ruim = urllib.request.Request(self.base + "/api/sincronia",
                                      data=b'{"original": "x"}',
                                      headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(ruim, timeout=10)
        self.assertEqual(ctx.exception.code, 400)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/api/nada")
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
