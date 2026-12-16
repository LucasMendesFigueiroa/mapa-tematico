#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Primitivas de desenho da notacao OMT-G em SVG.

A notacao segue as figuras das aulas 7 (Modelo OMT-G) e 8 (Diagramas de
Transformacao e Apresentacao):

  Classe georreferenciada ... caixa com celula quadrada no canto superior
                              esquerdo, onde fica o icone da representacao
  Classe convencional ....... caixa UML simples, sem celula de icone
  Geo-campo/Subdiv. Planar .. celulas irregulares (linhas sinuosas)
  Geo-objeto/Poligono ....... quadrado vazado
  Geo-objeto/Ponto .......... estrela vazada
  Associacao simples ........ linha solida, rotulo com seta de leitura
  Rel. espacial topologico .. linha tracejada, rotulo com seta de leitura
  Agregacao espacial ........ losango vazado (no lado do TODO) + tracejado
  Classe nao materializada .. contorno tracejado (aula 8, transformacao)
  Cardinalidade ............. notacao UML: 1, 0..1, 1..*, 0..*

Este modulo so desenha; o conteudo dos diagramas esta em
`09_gera_diagramas.py`. Baseado no gerador escrito para o exercicio anterior
da disciplina (projeto pantanal-desmatamento-fogo).
"""
from __future__ import annotations

import html
import math

PRETO = "#000000"
CINZA = "#444444"
FONTE = "Arial, Helvetica, sans-serif"

LARG_CX = 232     # largura padrao da caixa de classe
CAB = 30          # altura da faixa do nome (e lado da celula do icone)
LIN = 18          # altura de cada linha de atributo
PAD = 10          # folga no fim do compartimento de atributos


def esc(t: str) -> str:
    return html.escape(str(t), quote=True)


# ---------------------------------------------------------------- icones ---
def icone(rep: str, x: float, y: float, lado: float) -> str:
    """Icone da representacao, dentro da celula (x, y, lado)."""
    p = lado * 0.18
    x0, y0 = x + p, y + p
    x1, y1 = x + lado - p, y + lado - p
    w, h = x1 - x0, y1 - y0

    if rep == "poligono":
        return (f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" '
                f'height="{h:.1f}" fill="none" stroke="{PRETO}" '
                f'stroke-width="1.4"/>')

    if rep == "ponto":
        cx, cy = x + lado / 2, y + lado / 2
        re_, ri = w / 2, w / 2 * 0.40
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            r = re_ if k % 2 == 0 else ri
            pts.append(f"{cx + r * math.cos(ang):.1f},"
                       f"{cy + r * math.sin(ang):.1f}")
        return (f'<polygon points="{" ".join(pts)}" fill="none" '
                f'stroke="{PRETO}" stroke-width="1.3" '
                f'stroke-linejoin="round"/>')

    if rep == "subdivisao":
        divisoes = (
            [(0.17, 0.00), (0.31, 0.20), (0.21, 0.40), (0.34, 0.56),
             (0.19, 0.72), (0.30, 0.88), (0.25, 1.00)],
            [(0.27, 0.37), (0.46, 0.25), (0.63, 0.35), (0.81, 0.20),
             (1.00, 0.27)],
            [(0.23, 0.74), (0.45, 0.88), (0.66, 0.74), (0.83, 0.85),
             (1.00, 0.78)],
        )
        tracos = []
        for pontos in divisoes:
            d = " ".join(f"{x0 + a * w:.1f},{y0 + b * h:.1f}"
                         for a, b in pontos)
            tracos.append(f'<polyline points="{d}" fill="none" '
                          f'stroke="{PRETO}" stroke-width="1.15" '
                          f'stroke-linejoin="round" stroke-linecap="round"/>')
        return (f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" '
                f'height="{h:.1f}" fill="none" stroke="{PRETO}" '
                f'stroke-width="1.15"/>' + "".join(tracos))
    return ""


def chave(x: float, y: float) -> str:
    """Glifo de identificador (chave primaria)."""
    return (f'<g stroke="{PRETO}" stroke-width="1.1" fill="none">'
            f'<circle cx="{x + 3:.1f}" cy="{y:.1f}" r="2.6"/>'
            f'<path d="M {x + 5.6:.1f} {y:.1f} H {x + 11.5:.1f}"/>'
            f'<path d="M {x + 8.4:.1f} {y:.1f} V {y + 3:.1f}"/>'
            f'<path d="M {x + 11:.1f} {y:.1f} V {y + 3.4:.1f}"/>'
            f'</g>')


# --------------------------------------------------------------- classes ---
def altura_classe(atributos: list) -> float:
    return CAB + len(atributos) * LIN + PAD


def caixa(nome: str, x: float, y: float, rep: str, atributos: list,
          materializada: bool = True, largura: float = LARG_CX) -> str:
    """Caixa de classe OMT-G.

    `rep`: 'subdivisao' | 'poligono' | 'ponto' | 'convencional'.
    `atributos`: lista de (nome, marca), marca em {'pk', 'der', ''}.
    `materializada=False` desenha o contorno tracejado da aula 8 (classe
    mantida so em area temporaria).
    """
    h = altura_classe(atributos)
    geo = rep != "convencional"
    traco = "" if materializada else ' stroke-dasharray="7 5"'
    partes = [
        f'<rect x="{x}" y="{y}" width="{largura}" height="{h:.1f}" '
        f'fill="#ffffff" stroke="{PRETO}" stroke-width="1.6"{traco}/>',
        f'<line x1="{x}" y1="{y + CAB}" x2="{x + largura}" y2="{y + CAB}" '
        f'stroke="{PRETO}" stroke-width="1.6"/>',
    ]
    if geo:
        partes.append(
            f'<line x1="{x + CAB}" y1="{y}" x2="{x + CAB}" y2="{y + CAB}" '
            f'stroke="{PRETO}" stroke-width="1.6"/>')
        partes.append(icone(rep, x, y, CAB))
        cx_nome = x + CAB + (largura - CAB) / 2
    else:
        cx_nome = x + largura / 2

    partes.append(
        f'<text x="{cx_nome:.1f}" y="{y + CAB / 2 + 4.5:.1f}" '
        f'text-anchor="middle" font-family="{FONTE}" font-size="13" '
        f'font-weight="bold" fill="{PRETO}">{esc(nome)}</text>')

    ty = y + CAB + 13
    for atr, marca in atributos:
        if marca == "pk":
            partes.append(chave(x + 9, ty - 4))
        rotulo = ("/" + atr) if marca == "der" else atr
        partes.append(
            f'<text x="{x + 24:.1f}" y="{ty:.1f}" font-family="{FONTE}" '
            f'font-size="11.5" fill="{PRETO}">{esc(rotulo)}</text>')
        ty += LIN
    return "".join(partes)


# -------------------------------------------------------------- ligacoes ---
def seta(x: float, y: float, direcao: str, tam: float = 9) -> str:
    d = {"L": (-1, 0), "R": (1, 0), "U": (0, -1), "D": (0, 1)}[direcao]
    hx, hy = x + d[0] * tam, y + d[1] * tam
    px, py = -d[1], d[0]
    a = f"{hx:.1f},{hy:.1f}"
    b = (f"{hx - d[0] * 5 + px * 3.2:.1f},"
         f"{hy - d[1] * 5 + py * 3.2:.1f}")
    c = (f"{hx - d[0] * 5 - px * 3.2:.1f},"
         f"{hy - d[1] * 5 - py * 3.2:.1f}")
    return (f'<line x1="{x - d[0] * tam:.1f}" y1="{y - d[1] * tam:.1f}" '
            f'x2="{hx:.1f}" y2="{hy:.1f}" stroke="{PRETO}" '
            f'stroke-width="1.6"/>'
            f'<polygon points="{a} {b} {c}" fill="{PRETO}"/>')


def ponta_seta(pa: tuple, pb: tuple, tam: float = 10) -> str:
    """Ponta de seta solida em pb, no sentido pa -> pb (transformacao)."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    px, py = -uy, ux
    a = f"{pb[0]:.1f},{pb[1]:.1f}"
    b = (f"{pb[0] - ux * tam + px * tam * 0.38:.1f},"
         f"{pb[1] - uy * tam + py * tam * 0.38:.1f}")
    c = (f"{pb[0] - ux * tam - px * tam * 0.38:.1f},"
         f"{pb[1] - uy * tam - py * tam * 0.38:.1f}")
    return f'<polygon points="{a} {b} {c}" fill="{PRETO}"/>'


def losango(pa: tuple, pb: tuple) -> tuple:
    """Losango vazado encostado em pa, no sentido pa -> pb."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    comp, meia = 18.0, 7.0
    cx, cy = pa[0] + ux * comp / 2, pa[1] + uy * comp / 2
    px, py = -uy, ux
    pts = [
        (pa[0], pa[1]),
        (cx + px * meia / 2, cy + py * meia / 2),
        (pa[0] + ux * comp, pa[1] + uy * comp),
        (cx - px * meia / 2, cy - py * meia / 2),
    ]
    d = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    return (f'<polygon points="{d}" fill="#ffffff" stroke="{PRETO}" '
            f'stroke-width="1.6"/>',
            (pa[0] + ux * comp, pa[1] + uy * comp))


def cardinalidade(pa: tuple, pb: tuple, texto: str) -> str:
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    x = pa[0] + ux * 16 - uy * 9
    y = pa[1] + uy * 16 + ux * 9
    return (f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle" '
            f'font-family="{FONTE}" font-size="11" fill="{PRETO}">'
            f'{esc(texto)}</text>')


def ligacao(tipo: str, rotulo: str, pts: list, c0: str, c1: str,
            rxy: tuple, direcao: str, todo=None) -> str:
    """Liga duas classes.

    `tipo`: 'simples' | 'topologico' | 'agregacao'.
    `todo`: 0 ou 1 - ponta da linha que leva o losango da agregacao.
    """
    pontos = [tuple(p) for p in pts]
    partes = []
    if tipo == "agregacao":
        if todo == 1:
            svg, novo = losango(pontos[-1], pontos[-2])
            pontos[-1] = novo
        else:
            svg, novo = losango(pontos[0], pontos[1])
            pontos[0] = novo
        partes.append(svg)

    traco = (' stroke-dasharray="7 5"'
             if tipo in ("topologico", "agregacao") else "")
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
    partes.append(f'<polyline points="{d}" fill="none" stroke="{PRETO}" '
                  f'stroke-width="1.6"{traco}/>')
    partes.append(cardinalidade(pts[0], pts[1], c0))
    partes.append(cardinalidade(pts[-1], pts[-2], c1))

    rx, ry = rxy
    partes.append(seta(rx, ry, direcao))
    if direcao in ("L", "R"):
        tx, ty, anc = rx, ry - 11, "middle"
    else:
        tx, ty, anc = rx + 14, ry + 4, "start"
    partes.append(
        f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anc}" '
        f'font-family="{FONTE}" font-size="11.5" font-style="italic" '
        f'fill="{PRETO}">{esc(rotulo)}</text>')
    return "".join(partes)


def texto(x: float, y: float, conteudo: str, tamanho: float = 11.5,
          cor: str = PRETO, ancora: str = "start", negrito: bool = False,
          italico: bool = False) -> str:
    estilo = ' font-weight="bold"' if negrito else ""
    estilo += ' font-style="italic"' if italico else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{ancora}" '
            f'font-family="{FONTE}" font-size="{tamanho}"{estilo} '
            f'fill="{cor}">{esc(conteudo)}</text>')


def svg(largura: float, altura: float, titulo: str, subtitulo: str,
        corpo: list) -> str:
    partes = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" '
        f'height="{altura}" viewBox="0 0 {largura} {altura}">',
        f'<rect width="{largura}" height="{altura}" fill="#ffffff"/>',
        texto(largura / 2, 44, titulo, 19, PRETO, "middle", negrito=True),
        texto(largura / 2, 68, subtitulo, 12, CINZA, "middle"),
    ]
    partes += corpo
    partes.append("</svg>")
    return "\n".join(partes)
