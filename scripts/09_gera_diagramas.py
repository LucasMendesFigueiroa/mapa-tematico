#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Exercicio de mapa tematico - E8: diagramas do modelo OMT-G.

Gera, em SVG, os tres diagramas pedidos pela disciplina para esta base:

  docs/omtg.svg ............ diagrama de CLASSES (aula 7): as classes
                             georreferenciadas e convencionais, seus
                             atributos e os relacionamentos entre elas.
  docs/transformacao.svg ... diagrama de TRANSFORMACAO (aula 8): como cada
                             classe derivada e obtida das classes de origem,
                             com a operacao anotada sobre a conexao. As
                             classes que nao sao armazenadas aparecem com
                             contorno tracejado.
  docs/apresentacao.svg .... diagrama de APRESENTACAO (aula 8): para cada
                             representacao, a visualizacao adotada no mapa -
                             simbologia, parametros da legenda e o
                             detalhamento (cores, tamanhos, rotulos).

Os tres sao desenhados com as primitivas de `lib_omtg.py`, que reproduzem a
notacao das figuras das aulas.

Uso:
    python scripts/09_gera_diagramas.py
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_omtg import (                                   # noqa: E402
    CINZA, PRETO, altura_classe, caixa, chave, icone, ligacao, losango,
    ponta_seta, seta, svg, texto,
)

DOCS = RAIZ / "docs"

AZUL = ["#9dc8f7", "#338ced", "#0f4a96"]
LARANJA = "#f47230"
RAMPA_LARANJA = ["#f4f4f4", "#fde3d1", "#f9b184", "#f47230", "#b8470f"]


# =========================================================== 1. CLASSES ====
CLASSES = {
    "uf": (60, 110, "subdivisao", [
        ("cod_uf", "pk"), ("sigla_uf", ""), ("nome_uf", ""),
        ("nome_regiao", ""), ("area_km2", "der"), ("n_registros", "der"),
        ("densidade_10mil_km2", "der"), ("ano_primeiro", "der"),
        ("n_municipios_com_registro", "der"),
    ]),
    "municipio": (520, 110, "subdivisao", [
        ("cod_municipio", "pk"), ("nome_municipio", ""), ("sigla_uf", ""),
        ("nome_uf", ""), ("nome_regiao", ""), ("nome_mesorregiao", ""),
        ("area_km2", "der"),
    ]),
    "municipio_javali": (980, 110, "poligono", [
        ("cod_municipio", "pk"), ("n_registros", "der"),
        ("ano_primeiro", "der"), ("ano_ultimo", "der"),
        ("decada_primeiro", "der"), ("registros_por_mil_km2", "der"),
    ]),
    "ocorrencia": (520, 420, "ponto", [
        ("id_ocorrencia", "pk"), ("cod_municipio", ""), ("sigla_uf", ""),
        ("ano", ""), ("mes", ""), ("decada", ""), ("base_registro", ""),
        ("incerteza_m", ""), ("conjunto_dados", ""), ("instituicao", ""),
    ]),
    "dominio_base_registro": (60, 440, "convencional", [
        ("codigo", "pk"), ("descricao", ""),
    ]),
    "dominio_decada": (980, 620, "convencional", [
        ("codigo", "pk"), ("inicio", ""), ("descricao", ""),
    ]),
}

RELACOES = [
    # municipio compoe uf (agregacao espacial; losango no lado do TODO)
    ("agregacao", "compõe", [(520, 176), (292, 176)], "1..*", "1",
     (380, 160), "L", 1),
    # municipio_javali e a parte de municipio com ao menos um registro
    ("simples", "classifica", [(752, 170), (980, 170)], "1", "0..1",
     (848, 154), "R", None),
    # relacionamento espacial topologico obtido na juncao ponto-em-poligono
    ("topologico", "within", [(636, 420), (636, 286)], "0..*", "1",
     (648, 350), "U", None),
    ("simples", "classificada por", [(520, 500), (292, 500)], "0..*", "1",
     (390, 484), "L", None),
    ("simples", "classificada por",
     [(636, 640), (636, 667), (980, 667)], "0..*", "1", (812, 651), "R",
     None),
    ("simples", "classificado por", [(1096, 258), (1096, 620)], "0..1", "1",
     (1096, 430), "D", None),
]


def legenda_classes(x0: float, y0: float) -> str:
    larg, alt = 1150, 176
    p = [f'<rect x="{x0}" y="{y0}" width="{larg}" height="{alt}" fill="none" '
         f'stroke="{PRETO}" stroke-width="1" stroke-dasharray="3 3"/>',
         texto(x0 + 14, y0 + 22,
               "Legenda (notação das aulas 7 e 8 da disciplina)", 12,
               negrito=True)]

    cx, cy = x0 + 16, y0 + 40
    for rep, txt in (("subdivisao", "Geo-campo · Subdivisão planar"),
                     ("poligono", "Geo-objeto · Polígono"),
                     ("ponto", "Geo-objeto · Ponto")):
        p.append(f'<rect x="{cx}" y="{cy}" width="24" height="24" '
                 f'fill="none" stroke="{PRETO}" stroke-width="1.4"/>')
        p.append(icone(rep, cx, cy, 24))
        p.append(texto(cx + 34, cy + 16, txt))
        cy += 34
    p.append(f'<rect x="{cx}" y="{cy}" width="24" height="24" fill="none" '
             f'stroke="{PRETO}" stroke-width="1.4"/>')
    p.append(texto(cx + 34, cy + 16,
                   "Classe convencional (sem célula de ícone)"))

    cx, cy = x0 + 430, y0 + 48
    p.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + 56}" y2="{cy}" '
             f'stroke="{PRETO}" stroke-width="1.6"/>')
    p.append(texto(cx + 66, cy + 4, "Associação simples"))
    cy += 34
    p.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + 56}" y2="{cy}" '
             f'stroke="{PRETO}" stroke-width="1.6" stroke-dasharray="7 5"/>')
    p.append(texto(cx + 66, cy + 4, "Relacionamento espacial topológico"))
    cy += 34
    desenho, novo = losango((cx, cy), (cx + 56, cy))
    p.append(desenho)
    p.append(f'<line x1="{novo[0]:.1f}" y1="{cy}" x2="{cx + 56}" y2="{cy}" '
             f'stroke="{PRETO}" stroke-width="1.6" stroke-dasharray="7 5"/>')
    p.append(texto(cx + 66, cy + 4,
                   "Agregação espacial (losango no lado do todo)"))
    cy += 34
    p.append(seta(cx + 20, cy, "R"))
    p.append(texto(cx + 66, cy + 4, "Sentido de leitura do rótulo"))

    cx, cy = x0 + 840, y0 + 48
    p.append(chave(cx, cy - 4))
    p.append(texto(cx + 20, cy + 4, "Identificador da classe"))
    cy += 30
    p.append(texto(cx, cy + 4, "/atributo — derivado (calculado no preparo)"))
    cy += 30
    p.append(texto(cx, cy + 4, "Cardinalidade UML: 1, 0..1, 1..*, 0..*"))
    cy += 30
    for linha in ("Chaves estrangeiras não aparecem no esquema conceitual:",
                  "surgem no mapeamento para o modelo físico (aula 10).",
                  "Atributos completos em DICIONARIO.md."):
        p.append(texto(cx, cy + 4, linha, 10.5, CINZA))
        cy += 15
    return "".join(p)


def diagrama_classes() -> str:
    corpo = []
    for rel in RELACOES:
        corpo.append(ligacao(*rel))
    for nome, (x, y, rep, atrs) in CLASSES.items():
        corpo.append(caixa(nome, x, y, rep, atrs))
    corpo.append(legenda_classes(60, 760))
    return svg(1270, 960,
               "Diagrama de classes OMT-G — invasão do javali no Brasil",
               "CSI803 · Banco de Dados Geográficos · UFOP/DECSI · "
               "4 classes georreferenciadas · 2 classes convencionais · "
               "1 agregação espacial · 1 relacionamento espacial topológico",
               corpo)


# ====================================================== 2. TRANSFORMACAO ===
# (entradas, operacao, detalhe da operacao, saida, saida_materializada)
TRANSFORMACOES = [
    (
        [("ocorrencia", "ponto", [("id_ocorrencia", "pk"),
                                  ("decimalLatitude", ""),
                                  ("decimalLongitude", "")], True),
         ("municipio", "subdivisao", [("cod_municipio", "pk"),
                                      ("nome_municipio", "")], True)],
        "junção espacial",
        ["análise espacial · seleção por",
         "predicado topológico within",
         "(ponto em polígono), SIRGAS 2000"],
        ("ocorrencia", "ponto", [("id_ocorrencia", "pk"),
                                 ("cod_municipio", "der"),
                                 ("sigla_uf", "der")], True),
    ),
    (
        [("ocorrencia", "ponto", [("cod_municipio", ""), ("ano", "")], True),
         ("municipio", "subdivisao", [("cod_municipio", "pk"),
                                      ("area_km2", "")], True)],
        "agregação espacial",
        ["contagem por município e",
         "mín(ano) / máx(ano);",
         "classificação em décadas"],
        ("municipio_javali", "poligono", [("cod_municipio", "pk"),
                                          ("n_registros", "der"),
                                          ("ano_primeiro", "der")], True),
    ),
    (
        [("municipio", "subdivisao", [("cod_municipio", "pk"),
                                      ("sigla_uf", "")], True)],
        "fusão por sigla_uf",
        ["generalização cartográfica ·",
         "dissolução das fronteiras",
         "internas de cada estado"],
        ("uf", "subdivisao", [("cod_uf", "pk"), ("sigla_uf", ""),
                              ("area_km2", "der")], True),
    ),
    (
        [("ocorrencia", "ponto", [("sigla_uf", ""), ("ano", "")], True),
         ("uf", "subdivisao", [("cod_uf", "pk"), ("sigla_uf", "")], True)],
        "agregação espacial",
        ["contagem por UF e área medida em",
         "EPSG:5880 (policônica); razão entre",
         "as duas = densidade por 10 mil km²"],
        ("uf", "subdivisao", [("cod_uf", "pk"), ("n_registros", "der"),
                              ("densidade_10mil_km2", "der")], True),
    ),
    (
        [("municipio_javali", "poligono", [("cod_municipio", "pk")], True)],
        "simplificação",
        ["generalização cartográfica ·",
         "Douglas-Peucker, tolerância 0,01°",
         "(~1 km), só para o mapa web"],
        ("municipio_javali_web", "poligono", [("cod_municipio", "pk")],
         False),
    ),
]


def caixa_compacta(nome, x, y, rep, atrs, materializada=True):
    return caixa(nome, x, y, rep, atrs, materializada, largura=210)


def diagrama_transformacao() -> str:
    corpo = []
    y = 110
    for entradas, operacao, detalhe, saida in TRANSFORMACOES:
        alturas = [altura_classe(a[2]) for a in entradas]
        meio = y + max(alturas) / 2

        # entradas (uma ou duas, empilhadas em coluna)
        ye = y
        pontos_saida = []
        for nome, rep, atrs, mat in entradas:
            corpo.append(caixa_compacta(nome, 60, ye, rep, atrs, mat))
            pontos_saida.append((270, ye + altura_classe(atrs) / 2))
            ye += altura_classe(atrs) + 18

        # conexoes das entradas ate a caixa da operacao
        for px, py in pontos_saida:
            corpo.append(
                f'<polyline points="{px},{py:.1f} {330},{py:.1f} '
                f'{330},{meio:.1f} {int(430) - 10},{meio:.1f}" fill="none" '
                f'stroke="{PRETO}" stroke-width="1.6"/>')
        corpo.append(ponta_seta((400, meio), (430, meio)))

        # caixa da operacao
        alt_op = 86
        corpo.append(
            f'<rect x="430" y="{meio - alt_op / 2:.1f}" width="330" '
            f'height="{alt_op}" rx="8" fill="#f4f4f4" stroke="{PRETO}" '
            f'stroke-width="1.4"/>')
        corpo.append(texto(595, meio - alt_op / 2 + 22, operacao, 13,
                           ancora="middle", negrito=True))
        ty = meio - alt_op / 2 + 42
        for linha in detalhe:
            corpo.append(texto(595, ty, linha, 10.5, CINZA, "middle"))
            ty += 15

        # conexao ate a saida
        corpo.append(
            f'<line x1="760" y1="{meio:.1f}" x2="{860 - 10}" '
            f'y2="{meio:.1f}" stroke="{PRETO}" stroke-width="1.6"/>')
        corpo.append(ponta_seta((830, meio), (860, meio)))

        nome, rep, atrs, mat = saida
        corpo.append(caixa_compacta(
            nome, 860, meio - altura_classe(atrs) / 2, rep, atrs, mat))

        y = ye + 42

    # legenda
    y0 = y + 6
    corpo.append(f'<rect x="60" y="{y0}" width="1010" height="86" '
                 f'fill="none" stroke="{PRETO}" stroke-width="1" '
                 f'stroke-dasharray="3 3"/>')
    corpo.append(texto(74, y0 + 24, "Legenda", 12, negrito=True))
    corpo.append(f'<rect x="74" y="{y0 + 38}" width="40" height="18" '
                 f'fill="#ffffff" stroke="{PRETO}" stroke-width="1.6"/>')
    corpo.append(texto(124, y0 + 52,
                       "classe materializada (gravada no GeoPackage)"))
    corpo.append(f'<rect x="490" y="{y0 + 38}" width="40" height="18" '
                 f'fill="#ffffff" stroke="{PRETO}" stroke-width="1.6" '
                 f'stroke-dasharray="7 5"/>')
    corpo.append(texto(540, y0 + 52,
                       "classe não materializada (arquivo derivado, "
                       "regerável a qualquer momento)"))
    return svg(1130, y0 + 120,
               "Diagrama de transformação — como cada classe derivada é "
               "obtida",
               "CSI803 · Banco de Dados Geográficos · UFOP/DECSI · "
               "a operação e seus parâmetros estão anotados sobre a conexão "
               "(aula 8)",
               corpo)


# ======================================================= 3. APRESENTACAO ===
# (classe, representacao, nome da apresentacao, finalidade,
#  [linhas de simbologia], [(cor|None, texto)] do detalhamento)
APRESENTACOES = [
    ("municipio_javali", "poligono",
     "Coroplético por década do primeiro registro",
     "mostrar até onde e quando chegou a frente de invasão",
     ["escolha de atributos gráficos + classificação",
      "atributo: decada_primeiro (domínio controlado)",
      "3 classes · legenda com rótulo por classe"],
     [(AZUL[0], "#9dc8f7 — até 2009 (6 municípios)"),
      (AZUL[1], "#338ced — entre 2010 e 2019 (131)"),
      (AZUL[2], "#0f4a96 — de 2020 em diante (96)"),
      (None, "contorno branco 0,06 mm; rampa sequencial de uma só matiz,"),
      (None, "clara → escura, do mais antigo ao mais recente")]),

    ("ocorrencia", "ponto",
     "Pontos de ocorrência",
     "mostrar o registro individual sob o coroplético",
     ["escolha de atributos gráficos",
      "símbolo simples, sem classificação",
      "destaque: anel branco para separar do fundo"],
     [(LARANJA, "#f47230 — círculo de 1,5 mm, opacidade 85%"),
      (None, "contorno branco 0,2 mm (anel de separação)"),
      (None, "matiz oposta à do coroplético, para que ponto e polígono"),
      (None, "nunca se confundam")]),

    ("uf", "subdivisao",
     "Contorno e rótulo das unidades da federação",
     "dar referência geográfica sem competir com o tema",
     ["escolha de atributos gráficos + rotulagem",
      "rótulo: sigla_uf, posicionamento horizontal",
      "sem preenchimento"],
     [(None, "linha cinza #9c9c9c, 0,2 mm"),
      (None, "rótulo Arial 8 pt, cinza #666666"),
      (None, "halo branco de 0,8 mm (destaque sobre polígonos escuros)")]),

    ("uf", "subdivisao",
     "Coroplético de densidade (mapa auxiliar)",
     "corrigir o efeito do tamanho do estado no total de registros",
     ["classificação por intervalos definidos",
      "atributo: densidade_10mil_km2",
      "5 classes · a classe zero não é intensidade baixa"],
     [(RAMPA_LARANJA[0], "#f4f4f4 — sem registro (cinza neutro)"),
      (RAMPA_LARANJA[1], "#fde3d1 — menos de 1"),
      (RAMPA_LARANJA[2], "#f9b184 — de 1 a 5"),
      (RAMPA_LARANJA[3], "#f47230 — de 5 a 20"),
      (RAMPA_LARANJA[4], "#b8470f — 20 ou mais")]),

    ("municipio", "subdivisao",
     "Fundo de contexto",
     "situar o leitor no território sem atrair o olhar",
     ["escolha de atributos gráficos",
      "sem classificação e sem rótulo",
      "desenhado abaixo de todas as outras camadas"],
     [("#f4f4f4", "#f4f4f4 — preenchimento"),
      ("#d8d8d8", "#d8d8d8 — contorno de 0,06 mm")]),
]


def diagrama_apresentacao() -> str:
    corpo = []
    y = 104
    for classe, rep, nome, finalidade, simbologia, detalhe in APRESENTACOES:
        atrs = [("...", "")]
        alt_caixa = altura_classe(atrs)
        alt = max(132, 34 + max(len(simbologia), len(detalhe)) * 17 + 24)
        meio = y + alt / 2

        corpo.append(caixa(classe, 60, meio - alt_caixa / 2, rep, atrs,
                           largura=200))
        corpo.append(f'<line x1="260" y1="{meio:.1f}" x2="380" '
                     f'y2="{meio:.1f}" stroke="{PRETO}" stroke-width="1.6" '
                     f'stroke-dasharray="7 5"/>')

        x0, larg = 380, 760
        corpo.append(f'<rect x="{x0}" y="{y}" width="{larg}" height="{alt}" '
                     f'fill="#ffffff" stroke="{PRETO}" stroke-width="1.6" '
                     f'stroke-dasharray="7 5"/>')
        corpo.append(f'<line x1="{x0}" y1="{y + 34}" x2="{x0 + larg}" '
                     f'y2="{y + 34}" stroke="{PRETO}" stroke-width="1.2" '
                     f'stroke-dasharray="7 5"/>')
        corte = x0 + 330
        corpo.append(f'<line x1="{corte}" y1="{y + 34}" x2="{corte}" '
                     f'y2="{y + alt}" stroke="{PRETO}" stroke-width="1.2" '
                     f'stroke-dasharray="7 5"/>')

        corpo.append(texto(x0 + 12, y + 15, f"{classe} · {nome}", 12,
                           negrito=True))
        corpo.append(texto(x0 + 12, y + 29, f"finalidade: {finalidade}",
                           10.5, CINZA))

        ty = y + 52
        for linha in simbologia:
            corpo.append(texto(x0 + 12, ty, linha, 10.5))
            ty += 17

        ty = y + 52
        for cor, linha in detalhe:
            if cor:
                corpo.append(f'<rect x="{corte + 12}" y="{ty - 9:.1f}" '
                             f'width="16" height="11" fill="{cor}" '
                             f'stroke="#999999" stroke-width="0.8"/>')
            corpo.append(texto(corte + (36 if cor else 12), ty, linha, 10.5))
            ty += 17

        y += alt + 22

    corpo.append(texto(60, y + 18,
                       "Notação da aula 8: à esquerda, a representação em "
                       "notação de classe; à direita, o retângulo tracejado "
                       "em três partes —", 10.5, CINZA))
    corpo.append(texto(60, y + 33,
                       "topo com classe, nome da apresentação e finalidade; "
                       "embaixo à esquerda a simbologia e os parâmetros da "
                       "legenda; à direita o detalhamento.", 10.5, CINZA))
    return svg(1200, y + 60,
               "Diagrama de apresentação — a simbologia do mapa temático",
               "CSI803 · Banco de Dados Geográficos · UFOP/DECSI · "
               "uma apresentação por representação usada no layout do QGIS",
               corpo)


def main() -> int:
    DOCS.mkdir(parents=True, exist_ok=True)
    saidas = {
        "omtg.svg": diagrama_classes(),
        "transformacao.svg": diagrama_transformacao(),
        "apresentacao.svg": diagrama_apresentacao(),
    }
    for nome, conteudo in saidas.items():
        (DOCS / nome).write_text(conteudo, encoding="utf-8")
        print(f"gerado docs/{nome} "
              f"({(DOCS / nome).stat().st_size / 1000:.0f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
