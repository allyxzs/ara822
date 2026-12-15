#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Cena: a sala de ADR — tela grande de projeção com a fala #3 da demo
(a longa, 17,2 cps), contagem regressiva, estante de falas à direita
e fones pendurados. No GIF, a contagem 3-2-1 roda e a onda de voz anima.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# (índice, personagem, status) — dados reais da demo
FALAS = [(1, "Marina", "ok"), (2, "Barqueiro", "ok"), (3, "Marina", "longa"),
         (4, "Barqueiro", "curta"), (5, "Tomás", "ok"), (6, "Marina", "ok"),
         (7, "Barqueiro", "ok"), (8, "Tomás", "longa"), (9, "Marina", "ok"),
         (10, "Barqueiro", "ok")]
COR_STATUS = {"ok": (63, 158, 107), "longa": (214, 69, 65), "curta": (224, 164, 88)}


def fonte(caminho, tam):
    return ImageFont.truetype(caminho, tam)


def fones(d, cx, cy):
    d.arc([cx - 34, cy - 30, cx + 34, cy + 38], 180, 360, fill=(58, 70, 92), width=9)
    for lado in (-1, 1):
        x = cx + lado * 34
        d.rounded_rectangle([x - 13, cy + 2, x + 13, cy + 42], 9,
                            fill=(38, 49, 74), outline=(127, 179, 213), width=2)
    d.ellipse([cx - 5, cy - 42, cx + 5, cy - 32], fill=(242, 200, 121))


def cena(quadro=0):
    img = Image.new("RGB", (W, H), (13, 16, 21))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 92):  # painéis acústicos
        d.rectangle([x, 0, x + 46, H], fill=(17, 22, 31))
    d.text((30, 20), "ARA 822 · Dublagem", font=fonte(SERIF, 29), fill=(242, 234, 216))
    d.text((32, 56), "sala de ADR — “A Última Balsa” · 10 falas · 13 takes",
           font=fonte(SERIF_I, 15), fill=(159, 176, 195))
    # letreiro NO AR
    aceso = quadro >= 6
    d.rounded_rectangle([640, 22, 742, 56], 5,
                        outline=(255, 107, 94) if aceso else (90, 60, 58), width=2)
    d.text((656, 29), "NO AR", font=fonte(MONO_B, 19),
           fill=(255, 107, 94) if aceso else (90, 60, 58))
    # tela de projeção
    tx, ty, tw, th = 30, 92, 500, 252
    d.rounded_rectangle([tx - 8, ty - 8, tx + tw + 8, ty + th + 8], 8, fill=(5, 7, 10))
    d.rectangle([tx, ty, tx + tw, ty + th], fill=(28, 36, 51))
    d.rectangle([tx, ty + th - 60, tx + tw, ty + th], fill=(22, 28, 40))
    # silhueta da balsa na tela
    d.polygon([(tx + 150, ty + 168), (tx + 350, ty + 168), (tx + 322, ty + 192),
               (tx + 178, ty + 192)], fill=(10, 13, 20))
    d.rectangle([tx + 228, ty + 128, tx + 272, ty + 168], fill=(10, 13, 20))
    d.ellipse([tx + 392, ty + 30, tx + 428, ty + 66], fill=(242, 200, 121))
    d.text((tx + 22, ty + 16), "MARINA · voz de Lia Prado",
           font=fonte(MONO, 14), fill=(127, 179, 213))
    if quadro < 6:  # contagem 3-2-1 (2 quadros por número)
        numero = str(3 - quadro // 2)
        d.rectangle([tx, ty, tx + tw, ty + th], fill=(0, 0, 0))
        d.text((tx + tw // 2 - 34, ty + 52), numero,
               font=fonte(MONO_B, 150), fill=(242, 200, 121))
    else:
        d.text((tx + 22, ty + th - 48),
               "“Precisamos atravessar para o outro lado?”",
               font=fonte(SERIF_I, 19), fill=(242, 234, 216))
        # onda de voz animada
        for i in range(34):
            altura = 5 + abs(math.sin(quadro * 0.9 + i * 0.7)) * 30
            x = tx + 150 + i * 7
            d.rectangle([x, ty + 108 - altura / 2, x + 4, ty + 108 + altura / 2],
                        fill=(127, 179, 213))
    d.text((tx + 22, ty + th + 20),
           "fala #3 · 00:09,50 → 00:13,50 · 17,2 cps · LONGA → enxugada",
           font=fonte(MONO, 14), fill=(242, 200, 121))
    # estante de falas
    ex = 566
    d.text((ex, 92), "Estante de falas", font=fonte(SERIF, 16), fill=(242, 200, 121))
    y = 122
    for indice, personagem, status in FALAS:
        ativo = indice == 3
        d.rounded_rectangle([ex, y, ex + 224, y + 24], 3,
                            fill=(38, 49, 74) if ativo else (28, 34, 45),
                            outline=(242, 200, 121) if ativo else (42, 50, 66))
        d.rectangle([ex, y, ex + 5, y + 24], fill=COR_STATUS[status])
        d.text((ex + 12, y + 4), f"#{indice} {personagem}",
               font=fonte(MONO, 13), fill=(242, 234, 216))
        d.text((ex + 168, y + 4), status, font=fonte(MONO_B, 12),
               fill=COR_STATUS[status])
        y += 30
        if indice in (3, 7):  # tábua da prateleira
            d.rectangle([ex - 4, y - 2, ex + 228, y + 4], fill=(58, 44, 28))
            y += 8
    fones(d, 768, 96)
    # contador de quadros da sessão (também evita quadros idênticos no GIF)
    for i in range(12):
        x = 30 + i * 16
        d.ellipse([x, 436, x + 9, 445],
                  fill=(242, 200, 121) if i <= quadro else (58, 70, 92))
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(quadro=8).save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(quadro=i).quantize(colors=128) for i in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=240, loop=0)
    print("assets/print.png e assets/demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
