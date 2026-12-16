#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Exercicio de mapa tematico - E1: coleta das unidades espaciais de referencia
(municipios e UFs) no IBGE.

Fonte   : IBGE - Servicos de dados
          Malhas  : https://servicodados.ibge.gov.br/api/v3/malhas/
          Nomes   : https://servicodados.ibge.gov.br/api/v1/localidades/
Licenca : dados abertos do IBGE, uso livre com citacao da fonte
          (https://www.ibge.gov.br/acesso-informacao/institucional/
           politica-de-dados-abertos.html)

POR QUE A API DE MALHAS, E NAO O SHAPEFILE OFICIAL:
O recorte oficial `BR_Municipios_2024.zip` do geoftp tem 208 MB, o que nao cabe
num repositorio de exercicio nem e necessario na escala do mapa (Brasil em
folha A3). A API de malhas devolve o mesmo recorte territorial generalizado:
pedimos `qualidade=intermediaria`, que preserva a forma reconhecivel dos
municipios com cerca de 1% do tamanho (Brasil inteiro em ~12 MB de GeoJSON).
A generalizacao cartografica e, ela mesma, uma das transformacoes previstas na
aula 8 da disciplina, e esta registrada no diagrama de transformacao.

A malha vem com um unico atributo (`codarea`, o codigo IBGE de 7 digitos do
municipio ou 2 digitos da UF); nome, UF e regiao vem da API de localidades e
sao casados pelo codigo na etapa de preparo.

Saidas:
    dados/brutos/ibge/malha_municipios_<UF>.json   27 arquivos GeoJSON
    dados/brutos/ibge/malha_ufs.json
    dados/brutos/ibge/municipios.json              nomes (view=nivelado)
    dados/brutos/ibge/estados.json
    dados/brutos/PROVENIENCIA.md                   secao do IBGE

Uso:
    python scripts/02_coleta_ibge.py           # usa o que ja esta em disco
    python scripts/02_coleta_ibge.py --refaz   # baixa tudo de novo
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

MALHAS = "https://servicodados.ibge.gov.br/api/v3/malhas"
LOCALIDADES = "https://servicodados.ibge.gov.br/api/v1/localidades"
FORMATO = "formato=application/vnd.geo+json"
QUALIDADE = "intermediaria"
AGENTE = "CSI803-mapa-tematico/1.0 (exercicio academico; python-urllib)"

RAIZ = Path(__file__).resolve().parent.parent
DEST = RAIZ / "dados/brutos/ibge"
PROV = RAIZ / "dados/brutos/PROVENIENCIA.md"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_proveniencia import atualiza_secao, sha256   # noqa: E402


def baixa(url: str, destino: Path, refaz: bool) -> tuple[bool, int]:
    """Baixa `url` para `destino`. Retorna (baixou_agora, bytes)."""
    if destino.exists() and not refaz:
        return False, destino.stat().st_size

    erro = None
    for n in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(req, timeout=180) as resp:
                dados = resp.read()
            # falha cedo se a API devolver erro em HTML ou JSON vazio
            json.loads(dados.decode("utf-8"))
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(dados)
            return True, len(dados)
        except Exception as e:                       # noqa: BLE001
            erro = e
            espera = 2 ** n
            print(f"  ! falha ({e}); nova tentativa em {espera}s", flush=True)
            time.sleep(espera)
    raise SystemExit(f"IBGE indisponivel para {url}: {erro}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refaz", action="store_true",
                    help="rebaixa arquivos que ja existem em disco")
    args = ap.parse_args()

    coletado_em = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    DEST.mkdir(parents=True, exist_ok=True)
    registro: list[tuple[str, str, int, int, str]] = []

    # 1) nomes das UFs (define tambem a lista de codigos a percorrer)
    url_uf = f"{LOCALIDADES}/estados?orderBy=nome"
    _, n = baixa(url_uf, DEST / "estados.json", args.refaz)
    estados = json.loads((DEST / "estados.json").read_text(encoding="utf-8"))
    print(f"{len(estados)} UFs listadas.")
    registro.append(("estados.json", url_uf, len(estados), n,
                     sha256(DEST / "estados.json")))

    # 2) nomes dos municipios (view=nivelado traz UF, regiao e mesorregiao)
    url_mun = f"{LOCALIDADES}/municipios?view=nivelado"
    _, n = baixa(url_mun, DEST / "municipios.json", args.refaz)
    municipios = json.loads(
        (DEST / "municipios.json").read_text(encoding="utf-8"))
    print(f"{len(municipios)} municipios listados.")
    registro.append(("municipios.json", url_mun, len(municipios), n,
                     sha256(DEST / "municipios.json")))

    # 3) malha das UFs (uma requisicao para o pais inteiro)
    url = f"{MALHAS}/paises/BR?{FORMATO}&intrarregiao=UF&qualidade={QUALIDADE}"
    _, n = baixa(url, DEST / "malha_ufs.json", args.refaz)
    gj = json.loads((DEST / "malha_ufs.json").read_text(encoding="utf-8"))
    print(f"malha de UFs: {len(gj['features'])} feicoes, {n} bytes")
    registro.append(("malha_ufs.json", url, len(gj["features"]), n,
                     sha256(DEST / "malha_ufs.json")))

    # 4) malha municipal, uma requisicao por UF
    total_mun = 0
    for uf in estados:
        arq = DEST / f"malha_municipios_{uf['sigla']}.json"
        url = (f"{MALHAS}/estados/{uf['id']}?{FORMATO}"
               f"&intrarregiao=municipio&qualidade={QUALIDADE}")
        baixou, n = baixa(url, arq, args.refaz)
        gj = json.loads(arq.read_text(encoding="utf-8"))
        total_mun += len(gj["features"])
        print(f"  {uf['sigla']}: {len(gj['features'])} municipios, {n} bytes"
              f"{'' if baixou else ' (ja em disco)'}", flush=True)
        registro.append((arq.name, url, len(gj["features"]), n, sha256(arq)))
    print(f"total: {total_mun} municipios na malha.")

    corpo = [
        f"- Coletado em: {coletado_em}",
        f"- Malhas: `{MALHAS}` (`qualidade={QUALIDADE}`, GeoJSON)",
        f"- Localidades: `{LOCALIDADES}`",
        "- Licenca: dados abertos do IBGE, uso livre mediante citacao da fonte",
        "- SRC de origem: EPSG:4674 (SIRGAS 2000), o mesmo adotado na base",
        f"- Municipios na malha: **{total_mun}** "
        f"(lista de localidades: {len(municipios)})",
        "- Atributo unico das malhas: `codarea` (codigo IBGE); nome e UF vem"
        " da API de localidades, casados pelo codigo no preparo.",
        "",
        "| Arquivo | Feicoes/itens | Bytes | SHA-256 |",
        "|---|---:|---:|---|",
    ]
    for nome, _url, qtd, bytes_, h in registro:
        corpo.append(f"| `{nome}` | {qtd} | {bytes_} | `{h}` |")
    corpo += [
        "",
        "URLs usadas (mesmo padrao para as 27 UFs):",
        "",
        "```",
        f"{LOCALIDADES}/estados?orderBy=nome",
        f"{LOCALIDADES}/municipios?view=nivelado",
        f"{MALHAS}/paises/BR?{FORMATO}&intrarregiao=UF&qualidade={QUALIDADE}",
        f"{MALHAS}/estados/31?{FORMATO}&intrarregiao=municipio"
        f"&qualidade={QUALIDADE}",
        "```",
    ]
    atualiza_secao(PROV, "IBGE - malhas municipais e estaduais",
                   "\n".join(corpo))
    print(f"gravado {PROV.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
