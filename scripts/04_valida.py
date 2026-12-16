#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Exercicio de mapa tematico - E3: validacao da base tratada.

Confere, no GeoPackage gerado por `03_preparo.py`:
  estrutura .... camadas esperadas, SRID e tipo geometrico declarados nos
                 metadados do proprio GeoPackage (gpkg_contents e
                 gpkg_geometry_columns), nao so no que o geopandas infere;
  geometria .... invalidas (OGC Simple Features), vazias e nulas;
  atributos .... nulos em campo obrigatorio e valor fora do dominio;
  referencial .. chaves orfas entre as classes;
  espacial ..... cada ocorrencia esta DENTRO do municipio que lhe foi
                 atribuido no cruzamento (restricao de integridade espacial,
                 aula 9);
  agregacao .... a soma dos agregados bate com a contagem de pontos;
  origem ....... o total confere com o `count` atual da API do GBIF.

Saida: docs/validacao.txt. Termina com codigo 1 se algum teste falhar.

Uso:
    python scripts/04_valida.py
    python scripts/04_valida.py --sem-rede    # pula a conferencia no GBIF
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
GPKG = RAIZ / "dados/tratados/javali.gpkg"
SAIDA = RAIZ / "docs/validacao.txt"
PROV = RAIZ / "dados/brutos/PROVENIENCIA.md"

API_GBIF = "https://api.gbif.org/v1/occurrence/search"
CONSULTA_GBIF = {
    "country": "BR", "taxonKey": "7705930",
    "hasCoordinate": "true", "hasGeospatialIssue": "false", "limit": "0",
}

ESPERADO = {
    "ocorrencia": ("MULTIPOINT|POINT", 4674),
    "municipio": ("MULTIPOLYGON", 4674),
    "municipio_javali": ("MULTIPOLYGON", 4674),
    "uf": ("MULTIPOLYGON", 4674),
}
ASPACIAIS = ("dominio_base_registro", "dominio_decada")

linhas: list[str] = []
falhas = 0


def diz(msg: str = "") -> None:
    print(msg, flush=True)
    linhas.append(msg)


def checa(rotulo: str, ok: bool, detalhe: str = "") -> None:
    global falhas
    if not ok:
        falhas += 1
    marca = "OK  " if ok else "FALHA"
    # o detalhe so interessa quando o teste falha
    diz(f"  [{marca}] {rotulo}{(' - ' + detalhe) if (detalhe and not ok) else ''}")


def metadados() -> tuple[pd.DataFrame, pd.DataFrame]:
    with sqlite3.connect(GPKG) as con:
        conteudo = pd.read_sql_query(
            "SELECT table_name, data_type, srs_id FROM gpkg_contents", con)
        geo = pd.read_sql_query(
            "SELECT table_name, column_name, geometry_type_name, srs_id "
            "FROM gpkg_geometry_columns", con)
    return conteudo, geo


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sem-rede", action="store_true")
    args = ap.parse_args()

    if not GPKG.exists():
        sys.exit(f"{GPKG} nao existe; rode antes scripts/03_preparo.py")

    diz("=" * 72)
    diz("CSI803 - mapa tematico do javali - validacao da base (E3)")
    diz(f"Executado em: {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC")
    diz(f"Arquivo: dados/tratados/{GPKG.name} "
        f"({GPKG.stat().st_size / 1e6:.1f} MB)")
    diz("=" * 72)
    diz()

    conteudo, geo = metadados()

    # ---------------------------------------------------------- estrutura
    diz("[1] Estrutura declarada no GeoPackage")
    tabelas = set(conteudo["table_name"])
    checa("camadas esperadas presentes",
          set(ESPERADO) | set(ASPACIAIS) <= tabelas,
          f"faltam {sorted((set(ESPERADO) | set(ASPACIAIS)) - tabelas)}"
          if not (set(ESPERADO) | set(ASPACIAIS)) <= tabelas else "")
    for nome, (tipo_esperado, srid) in ESPERADO.items():
        reg = geo[geo["table_name"] == nome]
        tipo = reg["geometry_type_name"].iloc[0] if len(reg) else "-"
        srs = int(reg["srs_id"].iloc[0]) if len(reg) else -1
        checa(f"{nome}: geometria {tipo}, SRID {srs}",
              tipo in tipo_esperado.split("|") and srs == srid,
              f"esperado {tipo_esperado} / EPSG:{srid}")
    for nome in ASPACIAIS:
        tipo = conteudo.loc[conteudo["table_name"] == nome,
                            "data_type"].tolist()
        checa(f"{nome}: registrada como tabela de atributos",
              tipo == ["attributes"], f"data_type={tipo}")
    diz()

    camadas = {nome: gpd.read_file(GPKG, layer=nome) for nome in ESPERADO}
    with sqlite3.connect(GPKG) as con:
        dominios = {n: pd.read_sql_query(f'SELECT * FROM "{n}"', con)
                    for n in ASPACIAIS}

    # ---------------------------------------------------------- geometria
    diz("[2] Geometria")
    for nome, g in camadas.items():
        nulas = int(g.geometry.isna().sum())
        vazias = int(g.geometry.is_empty.sum())
        invalidas = int((~g.geometry.is_valid).sum())
        checa(f"{nome}: {len(g)} feicoes, {nulas} nulas, {vazias} vazias, "
              f"{invalidas} invalidas",
              nulas == 0 and vazias == 0 and invalidas == 0)
    diz()

    # ---------------------------------------------------------- atributos
    diz("[3] Atributos obrigatorios e dominios")
    obrigatorios = {
        "ocorrencia": ["id_ocorrencia", "cod_municipio", "sigla_uf", "ano",
                       "decada", "base_registro"],
        "municipio": ["cod_municipio", "nome_municipio", "sigla_uf",
                      "area_km2"],
        "municipio_javali": ["cod_municipio", "n_registros", "ano_primeiro",
                             "ano_ultimo", "decada_primeiro"],
        "uf": ["cod_uf", "sigla_uf", "nome_uf", "area_km2", "n_registros"],
    }
    for nome, campos in obrigatorios.items():
        nulos = {c: int(camadas[nome][c].isna().sum()) for c in campos}
        checa(f"{nome}: sem nulo em {', '.join(campos)}",
              all(v == 0 for v in nulos.values()),
              str({k: v for k, v in nulos.items() if v}))

    checa("ocorrencia.id_ocorrencia unico",
          camadas["ocorrencia"]["id_ocorrencia"].is_unique)
    checa("municipio.cod_municipio unico",
          camadas["municipio"]["cod_municipio"].is_unique)

    base_validas = set(dominios["dominio_base_registro"]["codigo"])
    fora = set(camadas["ocorrencia"]["base_registro"]) - base_validas
    checa("ocorrencia.base_registro dentro do dominio", not fora, str(fora))

    decadas_validas = set(dominios["dominio_decada"]["codigo"])
    fora = ((set(camadas["ocorrencia"]["decada"])
             | set(camadas["municipio_javali"]["decada_primeiro"]))
            - decadas_validas)
    checa("decada / decada_primeiro dentro do dominio", not fora, str(fora))

    anos = camadas["ocorrencia"]["ano"]
    checa(f"ocorrencia.ano entre 2000 e {datetime.now().year} "
          f"(observado {int(anos.min())}-{int(anos.max())})",
          bool(anos.min() >= 2000 and anos.max() <= datetime.now().year))

    mj = camadas["municipio_javali"]
    checa("municipio_javali: ano_primeiro <= ano_ultimo",
          bool((mj["ano_primeiro"] <= mj["ano_ultimo"]).all()))
    checa("municipio_javali: n_registros >= 1",
          bool((mj["n_registros"] >= 1).all()))
    diz()

    # -------------------------------------------------------- referencial
    diz("[4] Integridade referencial")
    cods = set(camadas["municipio"]["cod_municipio"])
    orfas = set(camadas["ocorrencia"]["cod_municipio"]) - cods
    checa("ocorrencia.cod_municipio -> municipio", not orfas,
          f"{len(orfas)} orfas")
    orfas = set(mj["cod_municipio"]) - cods
    checa("municipio_javali.cod_municipio -> municipio", not orfas,
          f"{len(orfas)} orfas")
    siglas = set(camadas["uf"]["sigla_uf"])
    orfas = set(camadas["ocorrencia"]["sigla_uf"]) - siglas
    checa("ocorrencia.sigla_uf -> uf", not orfas, f"{len(orfas)} orfas")
    diz()

    # ------------------------------------------------------ espacial (E9)
    diz("[5] Restricoes de integridade espacial")
    oco = camadas["ocorrencia"]
    mun = camadas["municipio"][["cod_municipio", "geometry"]]
    conferencia = oco[["id_ocorrencia", "cod_municipio", "geometry"]].merge(
        mun, on="cod_municipio", how="left", suffixes=("_pt", "_mun"))
    dentro = gpd.GeoSeries(conferencia["geometry_pt"], crs=oco.crs).within(
        gpd.GeoSeries(conferencia["geometry_mun"], crs=oco.crs))
    checa(f"toda ocorrencia esta dentro do seu municipio "
          f"({int(dentro.sum())}/{len(conferencia)})",
          bool(dentro.all()))

    uf_geo = camadas["uf"].set_index("sigla_uf").geometry
    amostra = oco.merge(uf_geo.rename("geom_uf"), left_on="sigla_uf",
                        right_index=True, how="left")
    dentro_uf = gpd.GeoSeries(amostra.geometry.values, crs=oco.crs).within(
        gpd.GeoSeries(amostra["geom_uf"].values, crs=oco.crs))
    checa(f"toda ocorrencia esta dentro da sua UF "
          f"({int(dentro_uf.sum())}/{len(amostra)})", bool(dentro_uf.all()))
    diz()

    # --------------------------------------------------------- agregacao
    diz("[6] Coerencia das agregacoes")
    checa(f"soma de municipio_javali.n_registros == feicoes de ocorrencia "
          f"({int(mj['n_registros'].sum())} == {len(oco)})",
          int(mj["n_registros"].sum()) == len(oco))
    checa(f"soma de uf.n_registros == feicoes de ocorrencia "
          f"({int(camadas['uf']['n_registros'].sum())} == {len(oco)})",
          int(camadas["uf"]["n_registros"].sum()) == len(oco))
    checa(f"soma de uf.n_municipios == municipio "
          f"({int(camadas['uf']['n_municipios'].sum())} == "
          f"{len(camadas['municipio'])})",
          int(camadas["uf"]["n_municipios"].sum())
          == len(camadas["municipio"]))
    checa(f"soma de uf.n_municipios_com_registro == municipio_javali "
          f"({int(camadas['uf']['n_municipios_com_registro'].sum())} == "
          f"{len(mj)})",
          int(camadas["uf"]["n_municipios_com_registro"].sum()) == len(mj))

    por_uf = oco.groupby("sigla_uf").size()
    bate = all(int(camadas["uf"].set_index("sigla_uf").loc[s, "n_registros"])
               == int(n) for s, n in por_uf.items())
    checa("contagem por UF confere com os pontos", bate)

    primeiro = oco.groupby("cod_municipio")["ano"].min()
    bate = (mj.set_index("cod_municipio")["ano_primeiro"]
            .sort_index().equals(primeiro.sort_index().astype(int)))
    checa("municipio_javali.ano_primeiro == min(ocorrencia.ano)", bate)
    diz()

    # ------------------------------------------------------------- origem
    diz("[7] Conferencia com a fonte")
    bruto = RAIZ / "dados/brutos/gbif_sus_scrofa.jsonl"
    n_bruto = sum(1 for _ in bruto.open(encoding="utf-8")) if bruto.exists() \
        else -1
    checa(f"linhas no bruto ({n_bruto}) >= feicoes tratadas ({len(oco)})",
          n_bruto >= len(oco))
    if args.sem_rede:
        diz("  [----] conferencia no GBIF pulada (--sem-rede)")
    else:
        try:
            url = f"{API_GBIF}?{urllib.parse.urlencode(CONSULTA_GBIF)}"
            req = urllib.request.Request(
                url, headers={"User-Agent": "CSI803-mapa-tematico/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                atual = int(json.load(resp)["count"])
            checa(f"total atual na API do GBIF ({atual}) == linhas no bruto "
                  f"({n_bruto})", atual == n_bruto,
                  "a fonte recebeu novos registros desde a coleta; "
                  "rode 01 e 03 de novo para atualizar")
        except Exception as e:                       # noqa: BLE001
            diz(f"  [----] GBIF inacessivel agora ({e}); conferencia pulada")
    diz()

    diz("=" * 72)
    diz(f"RESULTADO: {'TUDO OK' if falhas == 0 else str(falhas) + ' FALHA(S)'}")
    diz("=" * 72)

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"gravado {SAIDA.relative_to(RAIZ)}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
