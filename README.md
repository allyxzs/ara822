# ARA 822 · Dublagem

![Demonstração da sala de ADR](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="Logo do ARA 822 — tela de ADR com contagem 3·2·1 e fones">

**Vozes, sincronia labial e localização de mídia.**

Ferramenta local e privada para preparar uma sessão de dublagem: a partir
do SRT original e do SRT traduzido, ela monta o roteiro de dublagem com
timecodes, mede a sincronia de cada fala (caracteres por segundo da
tradução dentro da janela original), alerta fala longa demais para a boca
e fala curta demais para o movimento labial, sugere enxugamento do texto,
monta a folha de takes por personagem/ator e exporta SRT e CSV de
estúdio. Python só com a biblioteca padrão, nada sai da máquina.

## O que faz

- **Roteiro a partir de SRT**: pareia original e tradução bloco a bloco,
  lê o personagem do prefixo (`MARINA: fala…`) e valida timecodes,
  duração positiva e número igual de blocos nos dois arquivos.
- **Métrica de sincronia labial**: para cada fala, caracteres articuláveis
  (sem espaços) por segundo da tradução na janela original (**cps**) e a
  **razão** de caracteres tradução/original. Razão acima de **1,15** (ou
  cps acima de 20) = fala **longa**; abaixo de **0,75** = fala **curta**;
  entre os dois, **ok**.
- **Enxugamento sugerido**: para fala longa, corta muletas (“tipo assim”,
  “sabe?”, “né”), troca rodeios (“a gente precisa” → “precisamos”) e
  intensificadores, sem inventar palavras — e avisa honestamente quando a
  sugestão ainda passa do alvo, dizendo quantos caracteres faltam cortar.
- **Folha de takes por personagem/ator**: falas, alertas, takes estimados
  (1 por fala + 1 retake por alerta) e tempo de estúdio (2 min de
  preparação por personagem + 45 s por take), com elenco configurável.
- **Exportação de estúdio**: SRT da tradução já com os enxugamentos
  aplicados e CSV com uma linha por fala (personagem, ator, timecodes,
  cps, razão, status, sugestão) para a planilha da sessão.
- **Sala de ADR interativa**: tela grande com a fala atual, contagem
  regressiva 3-2-1, letreiro NO AR, onda de voz, estante de falas com selo
  de sincronia e fones pendurados na parede.

## Demonstração

`./bin/ara822 demo` roda offline a sessão fictícia de **“A Última Balsa”**
(10 falas, 3 personagens). Saída conferida:

```text
ARA 822 · Dublagem — demo "A Última Balsa"
10 falas · 3 personagens · 7 ok · 2 longa(s) · 1 curta(s) · aproveitamento 70%

Sincronia por fala (cps = caracteres/s da tradução na janela original):
  #1  00:02,00 → 00:05,00  Marina     11,3 cps  razão 1,00  ok     Você prometeu que esperava o sino tocar.
  #2  00:06,00 → 00:08,50  Barqueiro  11,2 cps  razão 1,04  ok     O rio não espera ninguém, menina.
  #3  00:09,50 → 00:13,50  Marina     17,2 cps  razão 1,73  LONGA  Então, tipo assim, a gente precisa atravessar para o outro lado agora mesmo, sabe?
      enxugamento sugerido: Precisamos atravessar para o outro lado?
  #4  00:14,50 → 00:16,50  Barqueiro   4,0 cps  razão 0,67  CURTA  Bilhete.
  #5  00:17,50 → 00:21,00  Tomás      10,6 cps  razão 0,95  ok     Marina! Espera! Eu trouxe a carta do teu pai!
  #6  00:22,00 → 00:25,50  Marina      7,7 cps  razão 0,82  ok     Volta. Por favor, volta a balsa.
  #7  00:26,50 → 00:30,00  Barqueiro   8,0 cps  razão 1,04  ok     Quem decide agora é a correnteza.
  #8  00:31,00 → 00:35,00  Tomás      13,0 cps  razão 1,37  LONGA  Eu vim correndo da estação inteira só para te alcançar a tempo!
      enxugamento sugerido: Eu vim correndo da estação para te alcançar a tempo!  (ainda 4 caracteres acima do alvo — cortar mais)
  #9  00:36,00 → 00:38,00  Marina      4,5 cps  razão 1,12  ok     Você veio.
  #10 00:39,00 → 00:43,00  Barqueiro  10,0 cps  razão 1,03  ok     Segurem firme, vocês dois. A água está subindo.

Folha de takes por personagem:
  Barqueiro voz de Rui Tavares   4 falas · 1 alerta(s) · 5 takes · 5,8 min de estúdio
  Marina    voz de Lia Prado     4 falas · 1 alerta(s) · 5 takes · 5,8 min de estúdio
  Tomás     voz de Caio Menezes  2 falas · 1 alerta(s) · 3 takes · 4,2 min de estúdio
Total: 13 takes · 15,8 min de estúdio
```

A fala #3 é o caso clássico: razão **1,73** não cabe na boca — o
enxugamento corta as muletas e entrega uma versão que cabe. A #8 melhora,
mas a ferramenta avisa que ainda faltam 4 caracteres: quem decide o corte
final é o diretor de dublagem, não o programa.

![Sala de ADR com a fala #3 na tela](assets/print.png)

## Mapa de falas da demo

Gerado pelo próprio código (`./bin/ara822 grafico`), determinístico
byte a byte — cada bloco é uma fala na sua janela, colorido pela sincronia:

![Mapa de falas por personagem ao longo do tempo](assets/grafico.svg)

## Como rodar

Requer Python 3.10+ (só biblioteca padrão; sem `pip install`).

```sh
./bin/ara822 demo                                   # sessão fictícia
./bin/ara822 demo --json                            # a mesma demo em JSON
./bin/ara822 sincronia                              # sincronia da demo
./bin/ara822 sincronia exemplo/original.srt exemplo/traducao.srt
./bin/ara822 takes                                  # folha de takes da demo
./bin/ara822 takes original.srt traducao.srt --elenco exemplo/elenco.json
./bin/ara822 exportar srt > dublagem.srt            # SRT com enxugamentos
./bin/ara822 exportar csv > sessao.csv              # CSV de estúdio
./bin/ara822 grafico                                # imprime assets/grafico.svg
./bin/ara822 serve                                  # sala de ADR (127.0.0.1:8220)
./bin/ara822 --help
```

### Formato dos seus arquivos

Dois SRTs com o mesmo número de blocos e prefixo de personagem no
original; o elenco é um JSON `{"Personagem": "Ator"}`. Veja
`exemplo/original.srt`, `exemplo/traducao.srt` e `exemplo/elenco.json`
(que são exatamente a demo):

```srt
3
00:00:09,500 --> 00:00:13,500
MARINA: Then take me to the other side right now, please.
```

## Interface web — a sala de ADR

`./bin/ara822 serve` sobe em <http://127.0.0.1:8220/> (só localhost) a
sala de ADR: tela grande de projeção com a fala atual, o original embaixo
e o selo de sincronia; botão de gravar com contagem regressiva 3-2-1,
letreiro NO AR e onda de voz durante a janela da fala; estante de falas
agrupada por personagem (clique para carregar na tela); roteiro sobre a
estante de leitura com o enxugamento sugerido; fones pendurados na
parede, como manda o figurino.

### API JSON local

| Rota | O que devolve |
| --- | --- |
| `GET /` | a sala de ADR (HTML, sem CDN) |
| `GET /api/health` | `{"ok": true, "agente": "ara822-dublagem", "porta": 8220}` |
| `GET /api/demo` | sessão completa: falas analisadas, resumo, elenco e takes |
| `GET /api/grafico.svg` | mapa de falas da demo em SVG |
| `POST /api/sincronia` | `{"original": "…srt…", "traducao": "…srt…"}` → análise + takes |

## Testes

```sh
make test    # python3 -m unittest discover -s tests -v
make check   # testes + grafico byte a byte + demo
```

Os testes cobrem o parser SRT (e seus erros), a sincronia da demo com
valores fixos (7 ok / 2 longas / 1 curta, 70%), o enxugamento, a folha de
takes (13 takes, 15,8 min), as exportações SRT/CSV (o SRT exportado é
relido pelo próprio parser), a CLI e o servidor (health, demo, POST de
sincronia, 400/404).

## Privacidade

Tudo roda na sua máquina: sem nuvem, sem conta, sem telemetria, sem CDN e
sem dependências externas — só a biblioteca padrão do Python. O servidor
escuta apenas em `127.0.0.1:8220`. Roteiros, traduções e elenco não saem
daqui.

## Licença

MIT — Copyright (c) 2026 allyxzs. Veja [LICENSE](LICENSE).
