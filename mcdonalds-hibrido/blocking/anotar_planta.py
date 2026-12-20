# Anota a planta (PLANTA_ID.png) com legendas, cameras e escala.
from PIL import Image, ImageDraw, ImageFont
import math, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders")
im = Image.open(os.path.join(R, "PLANTA_ID.png")).convert("RGB")
d = ImageDraw.Draw(im, "RGBA")
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 21)
fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
K = 1920 / 28.0
W = -2.5
P = lambda x, y: (960 + (x - 4.0) * K, 540 - (y + 0.5) * K)

def cam(x, y, rz, lens, cor, L=4.0):
    h = math.atan(12.445 / lens)
    a0, a1 = math.radians(90 + rz) + h, math.radians(90 + rz) - h
    d.polygon([P(x, y), P(x + L * math.cos(a0), y + L * math.sin(a0)), P(x + L * math.cos(a1), y + L * math.sin(a1))],
              fill=cor + (38,), outline=cor + (255,))
    cx, cy = P(x, y); d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=cor + (255,))

def lab(x, y, t, cor=(255, 255, 255), ft=f):
    px, py = P(x, y)
    b = d.textbbox((px, py), t, font=ft)
    d.rectangle((b[0] - 5, b[1] - 3, b[2] + 5, b[3] + 3), fill=(0, 0, 0, 185))
    d.text((px, py), t, font=ft, fill=cor)

def faixa(y0, y1, cor):                       # marca um vao na parede oeste
    a, b = P(W - 0.2, y1), P(W, y0)
    d.rectangle((a[0], a[1], b[0], b[1]), fill=cor + (255,))

faixa(0.3, 1.9, (255, 217, 102)); faixa(-2.6, -1.4, (255, 102, 0)); faixa(-7.5, -3.0, (204, 136, 0))
cam(8.40, -0.45, 84, 35, (255, 255, 255)); cam(9.60, -1.50, 80, 18, (255, 120, 220), L=3.2); cam(8.03, -2.65, 33.7, 35, (120, 255, 255), L=3.0)
lab(W - 6.3, 1.35, "JANELA fosca — ref 2", (255, 217, 102))
lab(W - 6.3, -1.75, "PORTA DE SAÍDA — ref 2", (255, 102, 0))
lab(W - 6.3, -5.0, "JANELÃO COM M adesivado — ref 1", (255, 255, 0)); lab(W - 6.3, -5.45, "(fora do quadro desta cena;", (255, 255, 0), fs); lab(W - 6.3, -5.85, "serve para a próxima)", (255, 255, 0), fs)
lab(0.3, 3.15, "parede de menu: telas à esquerda do vão — ref 2", (0, 255, 255), fs)
lab(4.2, 6.0, "COZINHA (vão de 5,4 m na parede de menu)", (90, 150, 255))
lab(W + 0.3, -0.6, "BALCÕES COMPUTADOR · PEDIDO — ref 2", (110, 170, 255))
lab(3.3, 1.25, "BALCÃO HERO · RETIRADA — ref 3", (0, 255, 0))
lab(2.2, 2.2, "lado da equipe", (200, 200, 200), fs); lab(2.2, -3.0, "lado do cliente (salão)", (200, 200, 200), fs)
lab(W + 0.2, -1.2, "figurantes (vermelho)", (255, 90, 90), fs)
lab(W + 2.4, -5.4, "booths + mureta junto ao vidro — ref 6", (140, 140, 255), fs)
lab(6.75, 0.55, "copo", (0, 204, 68), fs)
lab(10.9, -0.2, "CAM_S01 · 35mm", (255, 255, 255)); lab(10.9, -0.65, "câmera do desenho", (255, 255, 255), fs)
lab(10.9, -1.6, "CAM_S02 · 18mm · master wide", (255, 120, 220), fs)
lab(10.9, -2.7, "CAM_S03 · 35mm", (120, 255, 255), fs); lab(10.9, -3.1, "ângulo do frame de estúdio (ref 3)", (120, 255, 255), fs)
x0, y0 = P(10.9, -8.3); d.line((x0, y0, x0 + 2 * K, y0), fill=(255, 255, 255), width=4)
d.text((x0, y0 - 28), "2 m", font=f, fill=(255, 255, 255))
lab(10.9, 3.6, "S01 — LOJA · planta do blocking", (255, 255, 255)); lab(10.9, 3.15, "sala 13 × 12,3 m · pé-direito 3,2 m · parede da janela afastada 2,5 m", (255, 255, 255), fs)
im.save(os.path.join(R, "PLANTA_anotada.png"))
