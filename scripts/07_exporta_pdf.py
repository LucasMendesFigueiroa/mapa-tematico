#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Exercicio de mapa tematico - E6: exportacao do PDF de entrega.

Abre `qgis/mapa_javali.qgz`, pega o layout de duas paginas e exporta
`entrega/mapa-tematico-javali.pdf` - A3 paisagem, vetorial, com texto
pesquisavel e as geometrias preservadas como vetor (sem rasterizar), que e o
que o enunciado pede: pagina 1 com fonte, procedimentos e interpretacao;
pagina 2 com o mapa.

Ao final confere, com o proprio GDAL/Poppler-free (leitura do cabecalho do
PDF via pypdf, se disponivel), quantas paginas sairam e em que orientacao.

Uso:
    python scripts/07_exporta_pdf.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from qgis.core import QgsLayoutExporter, QgsProject

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_qgis import encerra, inicia                     # noqa: E402

PROJETO = RAIZ / "qgis/mapa_javali.qgz"
SAIDA = RAIZ / "entrega/mapa-tematico-javali.pdf"
NOME_LAYOUT = "Mapa tematico - javali"


def confere(pdf: Path) -> None:
    """Confere paginas e orientacao; silencia se o pypdf nao existir."""
    try:
        from pypdf import PdfReader
    except ImportError:
        print("  (pypdf nao instalado; conferencia do PDF pulada)")
        return
    leitor = PdfReader(str(pdf))
    print(f"  paginas: {len(leitor.pages)}")
    for i, pagina in enumerate(leitor.pages, 1):
        larg = float(pagina.mediabox.width) * 25.4 / 72
        alt = float(pagina.mediabox.height) * 25.4 / 72
        orient = "paisagem" if larg > alt else "retrato"
        print(f"    pagina {i}: {larg:.0f} x {alt:.0f} mm ({orient})")


def main() -> int:
    if not PROJETO.exists():
        sys.exit(f"{PROJETO} nao existe; rode antes "
                 f"scripts/06_monta_projeto_qgis.py")

    app = inicia()
    try:
        projeto = QgsProject.instance()
        if not projeto.read(str(PROJETO)):
            sys.exit(f"falha ao abrir {PROJETO}")

        layout = projeto.layoutManager().layoutByName(NOME_LAYOUT)
        if layout is None:
            disponiveis = [l.name() for l in projeto.layoutManager().layouts()]
            sys.exit(f"layout {NOME_LAYOUT!r} nao encontrado; "
                     f"ha {disponiveis}")

        SAIDA.parent.mkdir(parents=True, exist_ok=True)
        opcoes = QgsLayoutExporter.PdfExportSettings()
        opcoes.dpi = 300
        opcoes.rasterizeWholeImage = False
        opcoes.forceVectorOutput = True
        opcoes.appendGeoreference = True        # grava a georreferencia do mapa
        opcoes.exportMetadata = True
        opcoes.simplifyGeometries = True

        exportador = QgsLayoutExporter(layout)
        resultado = exportador.exportToPdf(str(SAIDA), opcoes)
        if resultado != QgsLayoutExporter.Success:
            sys.exit(f"falha na exportacao (codigo {resultado}): "
                     f"{exportador.errorFile()}")

        print(f"gravado {SAIDA.relative_to(RAIZ)} "
              f"({SAIDA.stat().st_size / 1e6:.1f} MB)")
        confere(SAIDA)
        return 0
    finally:
        encerra(app)


if __name__ == "__main__":
    sys.exit(main())
