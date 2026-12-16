#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Utilidades compartilhadas pelos scripts de coleta.

Mantem `dados/brutos/PROVENIENCIA.md` como um documento de secoes
independentes: cada script de coleta reescreve apenas a sua secao
(`## <titulo>`), preservando as demais e a ordem em que apareceram.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

CABECALHO = (
    "# Proveniencia dos dados brutos\n"
    "\n"
    "Arquivo gerado pelos scripts de coleta. Os dados brutos em si nao sao\n"
    "versionados (ver `.gitignore`); este registro permite refaze-los e\n"
    "conferir que a origem nao mudou.\n"
)


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def atualiza_secao(arquivo: Path, titulo: str, corpo: str) -> None:
    """Substitui (ou acrescenta ao fim) a secao `## titulo` do arquivo."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    texto = arquivo.read_text(encoding="utf-8") if arquivo.exists() else ""
    if not texto.startswith("# Proveniencia"):
        texto = CABECALHO

    alvo = f"## {titulo}"
    secao = f"{alvo}\n\n{corpo.strip()}\n"

    partes: list[str] = []
    atual: list[str] = []
    for linha in texto.splitlines():
        if linha.startswith("## "):
            partes.append("\n".join(atual))
            atual = [linha]
        else:
            atual.append(linha)
    partes.append("\n".join(atual))

    preambulo = partes[0].strip() + "\n"
    secoes = [p.strip() + "\n" for p in partes[1:] if p.strip()]

    substituida = False
    for i, s in enumerate(secoes):
        if s.startswith(alvo):
            secoes[i] = secao
            substituida = True
            break
    if not substituida:
        secoes.append(secao)

    arquivo.write_text(preambulo + "\n" + "\n".join(secoes), encoding="utf-8")
