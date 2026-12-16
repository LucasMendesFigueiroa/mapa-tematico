#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Inicializacao do QGIS em modo nao-grafico, compartilhada pelos scripts 06 e 07.

Os scripts rodam com o interpretador que acompanha o QGIS:

    "C:/Program Files/QGIS 3.44.15/bin/python-qgis-ltr.bat" scripts/06_...py

Esse .bat ja define QGIS_PREFIX_PATH, PATH, PYTHONPATH e GDAL_DATA; aqui so se
instancia o QgsApplication sem interface (argumento `False`), o que permite
montar projeto e layout e exportar PDF sem abrir o QGIS.
"""
from __future__ import annotations

import os
import sys

from qgis.core import QgsApplication


def inicia() -> QgsApplication:
    prefixo = os.environ.get("QGIS_PREFIX_PATH")
    if not prefixo:
        sys.exit(
            "QGIS_PREFIX_PATH nao definido.\n"
            "Rode este script com o Python do QGIS, por exemplo:\n"
            '  "C:/Program Files/QGIS 3.44.15/bin/python-qgis-ltr.bat" '
            "scripts/06_monta_projeto_qgis.py")
    QgsApplication.setPrefixPath(prefixo, True)
    app = QgsApplication([], False)
    app.initQgis()
    return app


def encerra(app: QgsApplication) -> None:
    app.exitQgis()
