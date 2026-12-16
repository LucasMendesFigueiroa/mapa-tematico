#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Exercicio de mapa tematico - E4: grafico de apoio do layout.

Le a base tratada e gera o PNG com dois paineis que entram na pagina do mapa:
  A) registros de javali por ano (barras);
  B) municipios com registro, acumulado (degraus).

Sao dois paineis, e nao um grafico de dois eixos: as duas series tem unidades
diferentes (registros x municipios) e sobrepo-las num eixo duplo distorceria a
comparacao.

Cores: as mesmas do mapa - laranja (#f47230) para as ocorrencias e o azul mais
escuro da rampa sequencial (#0f4a96) para o acumulado de municipios, de modo
que a pagina inteira leia como um so sistema visual.

Saida: docs/serie_javali.png (300 dpi)

Uso:
    python scripts/05_grafico_serie.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt            # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
GPKG = RAIZ / "dados/tratados/javali.gpkg"
SAIDA = RAIZ / "docs/serie_javali.png"

LARANJA = "#f47230"        # ocorrencias (slot categorico 2)
AZUL_ESCURO = "#0f4a96"    # rampa sequencial, passo 650
TINTA = "#191919"          # texto principal
TINTA_FRACA = "#666666"    # texto secundario, eixos


def estilo(ax) -> None:
    """Eixos recessivos: so a base, sem moldura, grade horizontal leve."""
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color(TINTA_FRACA)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(colors=TINTA_FRACA, labelsize=6.5, length=2.5,
                   width=0.6)
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)


def main() -> int:
    if not GPKG.exists():
        sys.exit(f"{GPKG} nao existe; rode antes scripts/03_preparo.py")

    oco = gpd.read_file(GPKG, layer="ocorrencia")
    por_ano = oco.groupby("ano").size().sort_index()
    anos = list(range(int(por_ano.index.min()), int(por_ano.index.max()) + 1))
    por_ano = por_ano.reindex(anos, fill_value=0)

    # municipios distintos acumulados: cada municipio conta no ano em que
    # aparece pela primeira vez
    primeiro = oco.groupby("cod_municipio")["ano"].min()
    novos = primeiro.value_counts().reindex(anos, fill_value=0).sort_index()
    acumulado = novos.cumsum()

    # 5,2 x 2,3 polegadas = 133 x 58 mm: o tamanho exato do quadro no layout
    # A3, para que o PNG entre em escala 1:1 e os rotulos saiam legiveis no
    # papel (em figura maior, reduzida no layout, a fonte viraria 4 pt).
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(5.2, 2.3), dpi=300,
        gridspec_kw={"width_ratios": [1.3, 1], "wspace": 0.3})
    fig.patch.set_facecolor("white")

    # --- painel A: registros por ano -------------------------------------
    ax1.bar(anos, por_ano.values, color=LARANJA, width=0.7,
            linewidth=0, zorder=3)
    ax1.set_title("Registros de javali por ano", loc="left", fontsize=8,
                  color=TINTA, pad=6, fontweight="bold")
    ax1.set_ylabel("registros", fontsize=6.5, color=TINTA_FRACA)
    ax1.yaxis.set_major_locator(MaxNLocator(5, integer=True))
    estilo(ax1)
    # rotulo direto so nos dois picos, nunca em todas as barras
    for ano in por_ano.nlargest(2).index:
        ax1.annotate(f"{int(por_ano[ano])}", (ano, por_ano[ano]),
                     textcoords="offset points", xytext=(0, 3),
                     ha="center", fontsize=6.5, color=TINTA)

    # --- painel B: municipios acumulados ---------------------------------
    ax2.step(anos, acumulado.values, where="post", color=AZUL_ESCURO,
             linewidth=2, zorder=3)
    ax2.fill_between(anos, acumulado.values, step="post",
                     color=AZUL_ESCURO, alpha=0.10, zorder=2)
    ax2.set_title("Municípios com registro (acumulado)", loc="left",
                  fontsize=10, color=TINTA, pad=8, fontweight="bold")
    ax2.set_ylabel("municípios", fontsize=6.5, color=TINTA_FRACA)
    ax2.yaxis.set_major_locator(MaxNLocator(5, integer=True))
    estilo(ax2)
    ax2.annotate(f"{int(acumulado.iloc[-1])}",
                 (anos[-1], acumulado.iloc[-1]),
                 textcoords="offset points", xytext=(-4, 6),
                 ha="right", fontsize=7, color=AZUL_ESCURO,
                 fontweight="bold")

    for ax in (ax1, ax2):
        ax.set_xlim(anos[0] - 0.8, anos[-1] + 0.8)
        ax.set_xticks([a for a in anos if a % 5 == 0])

    fig.text(0.004, -0.04,
             "Fonte: GBIF (ocorrências de Sus scrofa no Brasil) e IBGE "
             "(malha municipal). Registros com ano informado, 2000–"
             f"{anos[-1]}.",
             fontsize=5.5, color=TINTA_FRACA, ha="left")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SAIDA, bbox_inches="tight", facecolor="white")
    print(f"gravado {SAIDA.relative_to(RAIZ)} "
          f"({SAIDA.stat().st_size / 1000:.0f} kB)")
    print(f"  anos {anos[0]}-{anos[-1]}, pico {int(por_ano.max())} registros "
          f"em {int(por_ano.idxmax())}, {int(acumulado.iloc[-1])} municipios")
    return 0


if __name__ == "__main__":
    sys.exit(main())
