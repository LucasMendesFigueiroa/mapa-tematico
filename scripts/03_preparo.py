#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Exercicio de mapa tematico - E2: tratamento dos dados e carga no GeoPackage.

Entradas (etapa E1):
    dados/brutos/gbif_sus_scrofa.jsonl
    dados/brutos/ibge/malha_municipios_<UF>.json, malha_ufs.json,
    dados/brutos/ibge/municipios.json, estados.json

Saidas:
    dados/tratados/javali.gpkg    base pronta para o QGIS
    docs/log_preparo.txt          registro de tudo que foi filtrado/derivado

O QUE ESTA ETAPA FAZ
--------------------
1. Monta as ocorrencias como pontos em EPSG:4674 (SIRGAS 2000), o mesmo SRC
   das malhas do IBGE, evitando reprojecao no SIG.
2. Limpa o bruto (duplicatas, ausencia, ano fora da janela, coordenada
   imprecisa), contando cada descarte.
3. Cruza ponto-em-poligono com a malha municipal (predicado `within`) para
   obter municipio e UF. O campo textual `stateProvince` do GBIF nao serve:
   vem com "Sp", "Sao paulo", acentuacao corrompida e valores vazios.
4. Deriva, por agregacao espacial, as classes `municipio_javali` (municipios
   com ao menos um registro) e os atributos de `uf`.
5. Define os dominios em tabelas proprias (`dominio_decada`,
   `dominio_base_registro`), como pede o enunciado do exercicio.

JANELA TEMPORAL: 2000-<ano corrente>. Antes de 2000 ha pouquissimos registros
(1 em 2001 no Brasil e nenhum antes), e o fenomeno de interesse - a expansao
do javali asselvajado - e posterior a decada de 1990.

INCERTEZA POSICIONAL: registros com `coordinateUncertaintyInMeters` acima de
10 km sao descartados, porque nessa escala a coordenada nao garante o
municipio; registros sem o campo preenchido sao mantidos (a maioria do GBIF
nao informa) e ficam marcados em `incerteza_m IS NULL`.

Uso:
    python scripts/03_preparo.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import pandas as pd
from osgeo import ogr
from shapely.geometry import MultiPolygon, Point
from shapely.ops import unary_union

ogr.UseExceptions()

RAIZ = Path(__file__).resolve().parent.parent
BRUTO_GBIF = RAIZ / "dados/brutos/gbif_sus_scrofa.jsonl"
BRUTO_IBGE = RAIZ / "dados/brutos/ibge"
SAIDA = RAIZ / "dados/tratados/javali.gpkg"
LOG = RAIZ / "docs/log_preparo.txt"

SRC = 4674          # SIRGAS 2000, geografico - SRC oficial brasileiro
SRC_AREA = 5880     # SIRGAS 2000 / Brazil Polyconic - calculo de area em metros
ANO_INICIAL = 2000
INCERTEZA_MAX_M = 10_000

# Dominio de `base_registro`: traducao dos valores de basisOfRecord do
# Darwin Core usados pelo GBIF. Ordem = ordem de exibicao na legenda.
BASE_REGISTRO = {
    "HUMAN_OBSERVATION": "Observacao humana",
    "MACHINE_OBSERVATION": "Observacao automatica (armadilha/sensor)",
    "PRESERVED_SPECIMEN": "Especime preservado em colecao",
    "LIVING_SPECIMEN": "Especime vivo",
    "MATERIAL_SAMPLE": "Amostra de material",
    "MATERIAL_ENTITY": "Entidade material",
    "OBSERVATION": "Observacao",
    "OCCURRENCE": "Ocorrencia (sem detalhamento)",
}

# Dominio de `decada_primeiro` / `decada`: classes do mapa tematico.
DECADAS = [
    (2000, "2000-2009", "Chegada registrada ate 2009"),
    (2010, "2010-2019", "Chegada registrada entre 2010 e 2019"),
    (2020, "2020-2029", "Chegada registrada de 2020 em diante"),
]

registro_log: list[str] = []


def log(msg: str = "") -> None:
    print(msg, flush=True)
    registro_log.append(msg)


# ----------------------------------------------------------------- leitura
def le_ocorrencias() -> pd.DataFrame:
    linhas = [json.loads(l) for l in
              BRUTO_GBIF.read_text(encoding="utf-8").splitlines() if l.strip()]
    return pd.DataFrame(linhas)


def declara_sirgas(g: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Reetiqueta a malha do IBGE como EPSG:4674 (SIRGAS 2000).

    A RFC 7946 obriga todo GeoJSON a declarar WGS 84 (CRS84), e e isso que a
    API do IBGE devolve no cabecalho do arquivo. O dado, porem, e produzido em
    SIRGAS 2000, SRC oficial brasileiro desde 2015; os dois referenciais sao
    coincidentes na pratica (diferenca submetrica, muito abaixo da
    generalizacao da malha). Aqui so se corrige o rotulo - nenhuma coordenada
    e alterada -, para que toda a base fique num unico SRC declarado.
    """
    return g.set_crs(epsg=SRC, allow_override=True)


def le_malha_municipal() -> gpd.GeoDataFrame:
    partes = []
    for arq in sorted(BRUTO_IBGE.glob("malha_municipios_*.json")):
        g = gpd.read_file(arq)
        g["sigla_uf_arquivo"] = arq.stem.rsplit("_", 1)[1]
        partes.append(g)
    malha = gpd.GeoDataFrame(pd.concat(partes, ignore_index=True),
                             crs=partes[0].crs)
    malha = declara_sirgas(malha)
    malha = malha.rename(columns={"codarea": "cod_municipio"})
    malha["cod_municipio"] = malha["cod_municipio"].astype(str).str.strip()
    return malha


def le_nomes_municipios() -> pd.DataFrame:
    dados = json.loads((BRUTO_IBGE / "municipios.json").read_text("utf-8"))
    df = pd.DataFrame(dados)
    df = df.rename(columns={
        "municipio-id": "cod_municipio",
        "municipio-nome": "nome_municipio",
        "UF-sigla": "sigla_uf",
        "UF-nome": "nome_uf",
        "regiao-nome": "nome_regiao",
        "mesorregiao-nome": "nome_mesorregiao",
    })
    df["cod_municipio"] = df["cod_municipio"].astype(str)
    return df[["cod_municipio", "nome_municipio", "sigla_uf", "nome_uf",
               "nome_regiao", "nome_mesorregiao"]]


def le_nomes_ufs() -> pd.DataFrame:
    nomes = pd.DataFrame(json.loads(
        (BRUTO_IBGE / "estados.json").read_text("utf-8")))
    nomes["cod_uf"] = nomes["id"].astype(str)
    nomes["nome_regiao"] = nomes["regiao"].apply(lambda r: r["nome"])
    nomes = nomes.rename(columns={"sigla": "sigla_uf", "nome": "nome_uf"})
    return nomes[["cod_uf", "sigla_uf", "nome_uf", "nome_regiao"]]


def monta_ufs(mun: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Deriva a classe `uf` por agregacao espacial dos municipios (fusao).

    POR QUE NAO USAR DIRETO A MALHA DE UFs DO IBGE:
    as duas malhas sao generalizadas de forma independente, entao a fronteira
    de uma UF nao coincide com a uniao das fronteiras dos seus municipios -
    na validacao, 4 ocorrencias ficavam dentro do municipio mas fora do
    poligono da UF. Derivando `uf` pela dissolucao de `municipio` (operacao
    de fusao/agregacao espacial, aula 8), a hierarquia espacial
    `uf` -> `municipio` fica topologicamente consistente por construcao, que
    e exatamente a restricao de integridade espacial da aula 9.
    A malha oficial de UFs continua sendo coletada e serve de conferencia da
    area total (ver log abaixo).
    """
    uf = (mun.dissolve(by="sigla_uf", as_index=False)
          [["sigla_uf", "geometry"]])
    return uf.merge(le_nomes_ufs(), on="sigla_uf", how="left")


def confere_area_uf(uf: gpd.GeoDataFrame) -> None:
    """Compara a area das UFs dissolvidas com a malha oficial de UFs."""
    oficial = declara_sirgas(gpd.read_file(BRUTO_IBGE / "malha_ufs.json"))
    oficial["cod_uf"] = oficial["codarea"].astype(str).str.strip()
    oficial["area_oficial"] = area_km2(oficial)
    comp = uf.merge(oficial[["cod_uf", "area_oficial"]], on="cod_uf")
    dif = ((comp["area_km2"] - comp["area_oficial"]).abs()
           / comp["area_oficial"] * 100)
    log(f"Conferencia de area contra a malha oficial de UFs: "
        f"diferenca maxima {dif.max():.2f}% ({comp.loc[dif.idxmax(), 'sigla_uf']})"
        f", media {dif.mean():.2f}%")


# ------------------------------------------------------------------ limpeza
def limpa(df: pd.DataFrame) -> pd.DataFrame:
    ano_atual = datetime.now(timezone.utc).year
    total = len(df)
    log(f"Ocorrencias no arquivo bruto ................. {total:>6}")

    antes = len(df)
    df = df.drop_duplicates(subset="gbifID")
    log(f"  - duplicatas de gbifID ..................... {antes - len(df):>6}")

    antes = len(df)
    df = df[df["occurrenceStatus"].fillna("PRESENT") != "ABSENT"]
    log(f"  - registros de ausencia (ABSENT) ........... {antes - len(df):>6}")

    antes = len(df)
    df = df[df["decimalLatitude"].notna() & df["decimalLongitude"].notna()]
    log(f"  - sem coordenada ........................... {antes - len(df):>6}")

    antes = len(df)
    df = df[df["year"].notna()]
    log(f"  - sem ano de registro ...................... {antes - len(df):>6}")

    df["year"] = df["year"].astype(int)
    antes = len(df)
    df = df[(df["year"] >= ANO_INICIAL) & (df["year"] <= ano_atual)]
    log(f"  - ano fora de {ANO_INICIAL}-{ano_atual} ..................... "
        f"{antes - len(df):>6}")

    antes = len(df)
    inc = pd.to_numeric(df["coordinateUncertaintyInMeters"], errors="coerce")
    df = df[inc.isna() | (inc <= INCERTEZA_MAX_M)]
    log(f"  - incerteza posicional > {INCERTEZA_MAX_M // 1000} km ............. "
        f"{antes - len(df):>6}")

    log(f"Ocorrencias apos a limpeza ................... {len(df):>6}")
    nao_mapeado = sorted(set(df["basisOfRecord"]) - set(BASE_REGISTRO))
    if nao_mapeado:
        raise SystemExit(
            f"basisOfRecord sem traducao no dominio: {nao_mapeado}")
    return df


def monta_pontos(df: pd.DataFrame) -> gpd.GeoDataFrame:
    geom = [Point(lon, lat) for lon, lat
            in zip(df["decimalLongitude"], df["decimalLatitude"])]
    # O GBIF normaliza toda coordenada para WGS 84 (EPSG:4326); SIRGAS 2000 e
    # WGS 84 sao praticamente coincidentes (diferenca < 1 m, muito abaixo da
    # precisao dos registros), mas a reprojecao e feita explicitamente para
    # que a base inteira fique num unico SRC declarado.
    g = gpd.GeoDataFrame(df.copy(), geometry=geom, crs="EPSG:4326")
    return g.to_crs(epsg=SRC)


# -------------------------------------------------------------- agregacoes
def area_km2(g: gpd.GeoDataFrame) -> pd.Series:
    return g.to_crs(epsg=SRC_AREA).geometry.area / 1e6


def parte_poligonal(geom):
    """Descarta as partes nao poligonais de uma geometria reparada."""
    if geom.geom_type in ("Polygon", "MultiPolygon"):
        return geom
    partes = [g for g in geom.geoms
              if g.geom_type in ("Polygon", "MultiPolygon")]
    return unary_union(partes)


def corrige_geometria(g: gpd.GeoDataFrame, rotulo: str) -> gpd.GeoDataFrame:
    """Repara geometrias invalidas (auto-intersecao) da malha generalizada.

    A generalizacao cartografica aplicada pelo IBGE ao servir a malha em
    `qualidade=intermediaria` pode cruzar segmentos de fronteiras muito
    recortadas, produzindo poligonos invalidos pelo criterio OGC Simple
    Features. `make_valid` reconstroi o poligono sem alterar sua area
    perceptivel; sem isso, operacoes de sobreposicao no QGIS e no PostGIS
    falhariam (aula 9 - restricoes de integridade espaciais).
    """
    g = g.copy()
    invalidas = ~g.geometry.is_valid
    if invalidas.any():
        # make_valid pode devolver GeometryCollection (poligono + fiapos de
        # linha nas auto-intersecoes); so a parte poligonal interessa.
        g.loc[invalidas, "geometry"] = (
            g.loc[invalidas, "geometry"].make_valid().apply(parte_poligonal))
        ainda = int((~g.geometry.is_valid).sum())
        log(f"  geometrias invalidas reparadas em {rotulo} ...... "
            f"{int(invalidas.sum()):>4}"
            + (f" (restaram {ainda} invalidas)" if ainda else ""))
    return g


def so_multipoligono(g: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Homogeneiza a geometria em MultiPolygon.

    A malha do IBGE mistura Polygon (municipio de area unica) e MultiPolygon
    (municipio com ilhas). Sem isso o GeoPackage declararia a camada como
    geometria generica, e o QGIS perderia a certeza do tipo.
    """
    g = g.copy()
    g["geometry"] = g.geometry.apply(
        lambda geom: geom if geom.geom_type == "MultiPolygon"
        else MultiPolygon([geom]))
    return g


def decada(ano: int) -> str:
    return f"{(ano // 10) * 10}-{(ano // 10) * 10 + 9}"


def main() -> int:
    log("=" * 72)
    log("CSI803 - mapa tematico do javali - log do preparo (E2)")
    log(f"Executado em: "
        f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC")
    log("=" * 72)
    log()

    # --- E2.1 ocorrencias -------------------------------------------------
    log("[1] Ocorrencias do GBIF")
    oco = monta_pontos(limpa(le_ocorrencias()))
    log()

    # --- E2.2 unidades espaciais de referencia ----------------------------
    log("[2] Unidades espaciais de referencia (IBGE)")
    malha = le_malha_municipal()
    nomes = le_nomes_municipios()
    mun = malha.merge(nomes, on="cod_municipio", how="left")
    sem_nome = mun["nome_municipio"].isna().sum()
    log(f"Municipios na malha .......................... {len(mun):>6}")
    log(f"Municipios na lista de localidades ........... {len(nomes):>6}")
    log(f"  (a lista inclui Brasilia-DF, que na malha e a propria UF)")
    if sem_nome:
        faltantes = mun.loc[mun['nome_municipio'].isna(),
                            'cod_municipio'].tolist()[:5]
        raise SystemExit(f"{sem_nome} municipios sem nome: {faltantes}")
    mun = corrige_geometria(mun, "municipio")
    mun["area_km2"] = area_km2(mun).round(2)
    mun = mun[["cod_municipio", "nome_municipio", "sigla_uf", "nome_uf",
               "nome_regiao", "nome_mesorregiao", "area_km2", "geometry"]]

    uf = monta_ufs(mun)
    uf = corrige_geometria(uf, "uf")
    uf["area_km2"] = area_km2(uf).round(2)
    log(f"UFs (por dissolucao dos municipios) .......... {len(uf):>6}")
    confere_area_uf(uf)
    log()

    # --- E2.3 cruzamento espacial ----------------------------------------
    log("[3] Cruzamento espacial ponto-em-poligono (predicado 'within')")
    juncao = gpd.sjoin(oco, mun[["cod_municipio", "nome_municipio",
                                 "sigla_uf", "nome_uf", "geometry"]],
                       how="left", predicate="within")
    # um ponto exatamente sobre a divisa pode casar com dois poligonos
    duplicados = juncao.index.duplicated(keep="first").sum()
    if duplicados:
        log(f"  pontos sobre divisa municipal (1o poligono mantido) "
            f"... {duplicados:>4}")
        juncao = juncao[~juncao.index.duplicated(keep="first")]

    fora = juncao["cod_municipio"].isna()
    log(f"  pontos fora de qualquer municipio ............ {fora.sum():>4}")
    for _, r in juncao[fora].iterrows():
        log(f"    gbifID {r['gbifID']}: "
            f"({r.geometry.y:.5f}, {r.geometry.x:.5f}) "
            f"stateProvince={r['stateProvince']!r}")
    log("    (coordenada no mar ou alem da fronteira; excluidos da base)")
    oco = juncao[~fora].copy()
    log(f"Ocorrencias georreferenciadas a municipio .... {len(oco):>6}")
    log(f"Municipios distintos com registro ............ "
        f"{oco['cod_municipio'].nunique():>6}")
    log(f"UFs distintas com registro ................... "
        f"{oco['sigla_uf'].nunique():>6}")
    log()

    # atributos finais da classe `ocorrencia`
    oco["id_ocorrencia"] = oco["gbifID"].astype(str)
    oco["ano"] = oco["year"].astype(int)
    oco["mes"] = pd.to_numeric(oco["month"], errors="coerce").astype("Int64")
    oco["decada"] = oco["ano"].apply(decada)
    oco["base_registro"] = oco["basisOfRecord"]
    oco["incerteza_m"] = pd.to_numeric(
        oco["coordinateUncertaintyInMeters"], errors="coerce").astype("Int64")
    oco["conjunto_dados"] = oco["datasetKey"]
    oco["instituicao"] = oco["institutionCode"]
    # `recordedBy` (nome de quem registrou) nao e levado para a base tratada:
    # e dado pessoal e nao e usado em nenhuma visualizacao.
    oco = oco[["id_ocorrencia", "cod_municipio", "nome_municipio", "sigla_uf",
               "ano", "mes", "decada", "base_registro", "incerteza_m",
               "conjunto_dados", "instituicao", "geometry"]]

    # --- E2.4 agregacao espacial por municipio ----------------------------
    log("[4] Agregacao espacial por municipio e por UF")
    agr = (oco.groupby("cod_municipio")
           .agg(n_registros=("id_ocorrencia", "size"),
                ano_primeiro=("ano", "min"),
                ano_ultimo=("ano", "max"))
           .reset_index())
    agr["decada_primeiro"] = agr["ano_primeiro"].apply(decada)
    mun_javali = mun.merge(agr, on="cod_municipio", how="inner")
    mun_javali["registros_por_mil_km2"] = (
        mun_javali["n_registros"] / mun_javali["area_km2"] * 1000).round(3)
    log(f"Municipios com registro ...................... "
        f"{len(mun_javali):>6}"
        f"  ({len(mun_javali) / len(mun) * 100:.1f}% do pais)")
    for d, sub in mun_javali.groupby("decada_primeiro"):
        log(f"  primeiro registro em {d} .................. {len(sub):>4}")

    por_uf = (oco.groupby("sigla_uf")
              .agg(n_registros=("id_ocorrencia", "size"),
                   ano_primeiro=("ano", "min"),
                   ano_ultimo=("ano", "max"))
              .reset_index())
    mun_por_uf = (mun_javali.groupby("sigla_uf")
                  .size().rename("n_municipios_com_registro").reset_index())
    uf = uf.merge(por_uf, on="sigla_uf", how="left")
    uf = uf.merge(mun_por_uf, on="sigla_uf", how="left")
    uf["n_registros"] = uf["n_registros"].fillna(0).astype(int)
    uf["n_municipios_com_registro"] = (
        uf["n_municipios_com_registro"].fillna(0).astype(int))
    uf["ano_primeiro"] = uf["ano_primeiro"].astype("Int64")
    uf["ano_ultimo"] = uf["ano_ultimo"].astype("Int64")
    uf["decada_primeiro"] = uf["ano_primeiro"].apply(
        lambda a: decada(int(a)) if pd.notna(a) else None)
    uf["densidade_10mil_km2"] = (
        uf["n_registros"] / uf["area_km2"] * 10_000).round(3)
    n_mun_uf = mun.groupby("sigla_uf").size().rename("n_municipios")
    uf = uf.merge(n_mun_uf.reset_index(), on="sigla_uf", how="left")
    uf["pct_municipios_com_registro"] = (
        uf["n_municipios_com_registro"] / uf["n_municipios"] * 100).round(1)
    uf = uf[["cod_uf", "sigla_uf", "nome_uf", "nome_regiao", "area_km2",
             "n_registros", "densidade_10mil_km2", "ano_primeiro",
             "ano_ultimo", "decada_primeiro", "n_municipios",
             "n_municipios_com_registro", "pct_municipios_com_registro",
             "geometry"]]
    log(f"UFs com ao menos um registro ................. "
        f"{(uf['n_registros'] > 0).sum():>6}")
    for _, r in uf.sort_values("n_registros", ascending=False).head(6).iterrows():
        log(f"  {r['sigla_uf']}: {r['n_registros']:>4} registros, "
            f"{r['densidade_10mil_km2']:>6.2f}/10 mil km2, "
            f"primeiro em {r['ano_primeiro']}")
    log()

    # --- E2.5 dominios ----------------------------------------------------
    dom_base = pd.DataFrame(
        [{"codigo": k, "descricao": v, "ordem": i}
         for i, (k, v) in enumerate(BASE_REGISTRO.items(), 1)])
    dom_decada = pd.DataFrame(
        [{"codigo": c, "inicio": i, "descricao": d, "ordem": n}
         for n, (i, c, d) in enumerate(DECADAS, 1)])

    # --- E2.6 escrita do GeoPackage ---------------------------------------
    log("[5] Escrita do GeoPackage")
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    if SAIDA.exists():
        SAIDA.unlink()
    camadas = [
        ("ocorrencia", oco),
        ("municipio", so_multipoligono(mun)),
        ("municipio_javali", so_multipoligono(mun_javali)),
        ("uf", so_multipoligono(uf)),
    ]
    for nome, g in camadas:
        g.to_file(SAIDA, layer=nome, driver="GPKG")
        log(f"  camada {nome:<18} {len(g):>6} feicoes  "
            f"{g.geometry.geom_type.unique().tolist()}  EPSG:{g.crs.to_epsg()}")

    escreve_tabelas_dominio({"dominio_base_registro": dom_base,
                             "dominio_decada": dom_decada})
    for nome, df in (("dominio_base_registro", dom_base),
                     ("dominio_decada", dom_decada)):
        log(f"  tabela {nome:<18} {len(df):>6} linhas   (sem geometria)")
    log()
    log(f"GeoPackage: {SAIDA.relative_to(RAIZ)} "
        f"({SAIDA.stat().st_size / 1e6:.1f} MB)")

    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text("\n".join(registro_log) + "\n", encoding="utf-8")
    print(f"gravado {LOG.relative_to(RAIZ)}")
    return 0


def escreve_tabelas_dominio(tabelas: dict[str, pd.DataFrame]) -> None:
    """Grava tabelas sem geometria no GeoPackage, via OGR.

    O geopandas so escreve camadas com geometria; as tabelas de dominio sao
    aspaciais e precisam ficar registradas em `gpkg_contents` com
    `data_type = 'attributes'`, o que o OGR faz ao criar a camada com
    `geom_type = ogr.wkbNone`.
    """
    fonte = ogr.Open(str(SAIDA), update=1)
    if fonte is None:
        raise SystemExit(f"nao foi possivel abrir {SAIDA} para atualizacao")
    for nome, df in tabelas.items():
        camada = fonte.CreateLayer(nome, geom_type=ogr.wkbNone)
        for coluna, tipo in df.dtypes.items():
            campo = ogr.FieldDefn(
                str(coluna),
                ogr.OFTInteger if pd.api.types.is_integer_dtype(tipo)
                else ogr.OFTString)
            camada.CreateField(campo)
        defn = camada.GetLayerDefn()
        for _, linha in df.iterrows():
            feicao = ogr.Feature(defn)
            for coluna in df.columns:
                valor = linha[coluna]
                feicao.SetField(str(coluna),
                                int(valor) if isinstance(valor, (int,))
                                else str(valor))
            camada.CreateFeature(feicao)
            feicao = None
    fonte = None


if __name__ == "__main__":
    sys.exit(main())
