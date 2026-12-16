#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Exercicio de mapa tematico - E1: coleta das ocorrencias de javali (Sus scrofa)
no Brasil na API do GBIF.

Fonte   : GBIF - Global Biodiversity Information Facility
          API : https://api.gbif.org/v1/occurrence/search
          Site: https://www.gbif.org/species/7705930
Licenca : cada conjunto de dados do GBIF tem licenca propria (CC0, CC BY ou
          CC BY-NC). O script consulta /dataset/{key} de cada conjunto que
          aparece no resultado e registra titulo, licenca e citacao, para que
          a atribuicao exigida possa ser feita no README.

FILTROS USADOS NA BUSCA (todos no servidor, nao no cliente):
    country=BR                 so registros no Brasil
    taxonKey=7705930           Sus scrofa Linnaeus, 1758 (inclui a sinonimia
                               aceita pelo backbone do GBIF; mais estavel do
                               que buscar por scientificName em texto)
    hasCoordinate=true         exige lat/lon
    hasGeospatialIssue=false   descarta coordenada que o proprio GBIF marcou
                               como suspeita (zero/zero, pais trocado, etc.)

A API pagina em ate 300 registros por requisicao e limita offset a 100.000;
como o total no Brasil fica na casa de 2.000, uma paginacao simples basta.

Saidas:
    dados/brutos/gbif_sus_scrofa.jsonl   um registro por linha, campos crus
    dados/brutos/gbif_datasets.json      conjuntos de origem + licenca
    dados/brutos/PROVENIENCIA.md         secao do GBIF (reescrita a cada corrida)

Uso:
    python scripts/01_coleta_gbif.py
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_proveniencia import atualiza_secao, sha256   # noqa: E402

API = "https://api.gbif.org/v1"
TAXON_KEY = 7705930            # Sus scrofa Linnaeus, 1758 (usageKey do backbone)
PAGINA = 300                   # maximo aceito pelo endpoint
AGENTE = "CSI803-mapa-tematico/1.0 (exercicio academico; python-urllib)"

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "dados/brutos/gbif_sus_scrofa.jsonl"
SAIDA_DS = RAIZ / "dados/brutos/gbif_datasets.json"
PROV = RAIZ / "dados/brutos/PROVENIENCIA.md"

# Campos preservados do registro bruto. O GBIF devolve ~100 campos por
# ocorrencia; guardar so o que o preparo usa mantem o bruto legivel e
# versionavel, e o descarte fica documentado aqui.
CAMPOS = [
    "gbifID", "datasetKey", "occurrenceID",
    "scientificName", "acceptedScientificName", "taxonKey", "taxonRank",
    "decimalLatitude", "decimalLongitude", "coordinateUncertaintyInMeters",
    "geodeticDatum", "year", "month", "day", "eventDate",
    "basisOfRecord", "individualCount", "occurrenceStatus",
    "country", "stateProvince", "locality",
    "institutionCode", "collectionCode", "recordedBy",
    "issues",
]

CONSULTA_BASE = {
    "country": "BR",
    "taxonKey": str(TAXON_KEY),
    "hasCoordinate": "true",
    "hasGeospatialIssue": "false",
}


def nome_licenca(url: str | None) -> str:
    """Traduz a URL de licenca devolvida pelo GBIF para a sigla usual."""
    if not url:
        return "nao informada"
    u = url.lower()
    if "publicdomain/zero" in u:
        return "CC0 1.0"
    m = re.search(r"licenses/([a-z-]+)/([0-9.]+)", u)
    if m:
        return f"CC {m.group(1).upper()} {m.group(2)}"
    return url


def pega_json(url: str, tentativas: int = 4) -> dict:
    """GET com retentativa simples (a API do GBIF as vezes devolve 503)."""
    erro = None
    for n in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.load(resp)
        except Exception as e:                      # noqa: BLE001
            erro = e
            espera = 2 ** n
            print(f"  ! falha ({e}); nova tentativa em {espera}s", flush=True)
            time.sleep(espera)
    raise SystemExit(f"GBIF indisponivel apos {tentativas} tentativas: {erro}")


def url_busca(offset: int, limit: int) -> str:
    q = dict(CONSULTA_BASE, offset=str(offset), limit=str(limit))
    return f"{API}/occurrence/search?" + urllib.parse.urlencode(q)


def coleta() -> tuple[list[dict], int]:
    """Baixa todas as paginas. Retorna (registros, total_informado_pela_api)."""
    primeira = pega_json(url_busca(0, PAGINA))
    total = int(primeira["count"])
    print(f"GBIF informa {total} ocorrencias para o filtro usado.")

    registros: list[dict] = []
    pagina = primeira
    offset = 0
    while True:
        for r in pagina["results"]:
            registros.append({c: r.get(c) for c in CAMPOS})
        print(f"  {len(registros)}/{total}", flush=True)
        if pagina.get("endOfRecords") or len(registros) >= total:
            break
        offset += PAGINA
        pagina = pega_json(url_busca(offset, PAGINA))
    return registros, total


def coleta_datasets(chaves: set[str]) -> list[dict]:
    """Titulo, licenca e citacao de cada conjunto de dados de origem."""
    saida = []
    for i, chave in enumerate(sorted(chaves), 1):
        d = pega_json(f"{API}/dataset/{chave}")
        org_key = d.get("publishingOrganizationKey")
        publicador = d.get("publishingOrganizationTitle")
        if not publicador and org_key:
            publicador = pega_json(f"{API}/organization/{org_key}").get("title")
        saida.append({
            "datasetKey": chave,
            "titulo": d.get("title"),
            "licenca": nome_licenca(d.get("license")),
            "licenca_url": d.get("license"),
            "publicador": publicador,
            "citacao": (d.get("citation") or {}).get("text"),
            "doi": d.get("doi"),
        })
        print(f"  dataset {i}/{len(chaves)}: {d.get('title')!r}", flush=True)
    return saida


def escreve_proveniencia(total_api: int, registros: list[dict],
                         datasets: list[dict], coletado_em: str) -> None:
    """Reescreve a secao do GBIF em dados/brutos/PROVENIENCIA.md."""
    contagem: dict[str, int] = {}
    for r in registros:
        contagem[r["datasetKey"]] = contagem.get(r["datasetKey"], 0) + 1

    linhas = [
        f"- Coletado em: {coletado_em}",
        f"- Endpoint: `{API}/occurrence/search`",
        f"- Consulta: `{urllib.parse.urlencode(CONSULTA_BASE)}`",
        "- Link equivalente no site: "
        "<https://www.gbif.org/occurrence/search?"
        f"{urllib.parse.urlencode(CONSULTA_BASE)}>",
        f"- Total informado pela API (`count`): **{total_api}**",
        f"- Registros gravados: **{len(registros)}**",
        f"- Arquivo: `dados/brutos/{SAIDA.name}` "
        f"({SAIDA.stat().st_size} bytes)",
        f"- SHA-256: `{sha256(SAIDA)}`",
        "- SRC de origem: EPSG:4326 (lat/lon WGS 84), reprojetado para "
        "EPSG:4674 (SIRGAS 2000) no preparo.",
        "",
        "### Conjuntos de dados de origem (atribuicao obrigatoria)",
        "",
        "| Conjunto | Publicador | Licenca | Registros |",
        "|---|---|---|---:|",
    ]
    for d in sorted(datasets, key=lambda x: -contagem.get(x["datasetKey"], 0)):
        titulo = (d["titulo"] or d["datasetKey"]).replace("|", "/")
        linhas.append(
            f"| [{titulo}](https://www.gbif.org/dataset/{d['datasetKey']}) "
            f"| {d['publicador'] or '-'} | {d['licenca']} "
            f"| {contagem.get(d['datasetKey'], 0)} |"
        )

    atualiza_secao(PROV, "GBIF - ocorrencias de Sus scrofa (javali)",
                   "\n".join(linhas))


def main() -> int:
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    coletado_em = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    registros, total_api = coleta()
    if len(registros) != total_api:
        print(f"  aviso: gravados {len(registros)} de {total_api} informados "
              f"(a API pode ter mudado entre paginas).")

    with SAIDA.open("w", encoding="utf-8", newline="\n") as f:
        for r in registros:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"gravado {SAIDA.relative_to(RAIZ)} ({len(registros)} linhas)")

    chaves = {r["datasetKey"] for r in registros if r.get("datasetKey")}
    print(f"consultando {len(chaves)} conjuntos de dados de origem...")
    datasets = coleta_datasets(chaves)
    SAIDA_DS.write_text(json.dumps(datasets, ensure_ascii=False, indent=2),
                        encoding="utf-8")

    escreve_proveniencia(total_api, registros, datasets, coletado_em)
    print(f"gravado {PROV.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
