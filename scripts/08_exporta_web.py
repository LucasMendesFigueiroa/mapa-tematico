#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Exercicio de mapa tematico - E7: dados do visualizador web.

Exporta, do GeoPackage, as camadas que o mapa interativo (web/index.html)
consome, em GeoJSON WGS 84 (EPSG:4326 - exigencia da RFC 7946, que o Leaflet
segue), e um `meta.json` com as classes, cores e numeros do mapa, para que a
legenda da web nao possa divergir da legenda do PDF: as duas saem da mesma
fonte de verdade.

SIMPLIFICACAO: as fronteiras sao simplificadas (Douglas-Peucker, tolerancia de
~0,01 grau, cerca de 1 km) antes da exportacao. Isso e generalizacao
cartografica (aula 8): na escala em que o navegador mostra o Brasil inteiro, o
detalhe nao aparece, e o arquivo cai a uma fracao do tamanho.

Saidas:
    web/dados/municipio_javali.geojson
    web/dados/uf.geojson
    web/dados/ocorrencia.geojson
    web/dados/meta.json
    web/dados/dados.js      os tres GeoJSON + meta em um unico script

POR QUE TAMBEM O `dados.js`: aberto por duplo clique (`file://`), o navegador
bloqueia `fetch()` de arquivos locais por politica de origem, e o mapa ficaria
vazio. Carregando os mesmos dados como `<script>`, o visualizador funciona sem
servidor nenhum. Os .geojson continuam ali, no formato padrao, para uso no
QGIS ou em qualquer outra ferramenta.

Uso:
    python scripts/08_exporta_web.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd

RAIZ = Path(__file__).resolve().parent.parent
GPKG = RAIZ / "dados/tratados/javali.gpkg"
DEST = RAIZ / "web/dados"
TOLERANCIA = 0.01          # graus; ~1 km na latitude do Brasil

# As mesmas cores usadas no layout do QGIS (scripts/06_monta_projeto_qgis.py).
CORES_DECADA = {
    "2000-2009": {"cor": "#9dc8f7", "rotulo": "até 2009"},
    "2010-2019": {"cor": "#338ced", "rotulo": "entre 2010 e 2019"},
    "2020-2029": {"cor": "#0f4a96", "rotulo": "de 2020 em diante"},
}
CLASSES_DENSIDADE = [
    {"ate": 0.0, "cor": "#f4f4f4", "rotulo": "sem registro"},
    {"ate": 1.0, "cor": "#fde3d1", "rotulo": "menos de 1"},
    {"ate": 5.0, "cor": "#f9b184", "rotulo": "de 1 a 5"},
    {"ate": 20.0, "cor": "#f47230", "rotulo": "de 5 a 20"},
    {"ate": 1e9, "cor": "#b8470f", "rotulo": "20 ou mais"},
]
COR_PONTO = "#f47230"


def exporta(gdf: gpd.GeoDataFrame, nome: str, simplificar: bool) -> int:
    g = gdf.to_crs(epsg=4326)
    if simplificar:
        g["geometry"] = g.geometry.simplify(TOLERANCIA, preserve_topology=True)
    destino = DEST / f"{nome}.geojson"
    if destino.exists():
        destino.unlink()
    g.to_file(destino, driver="GeoJSON", COORDINATE_PRECISION=5)
    tamanho = destino.stat().st_size
    print(f"  {destino.name:<28} {len(g):>5} feições  "
          f"{tamanho / 1000:>7.0f} kB")
    return tamanho


def main() -> int:
    if not GPKG.exists():
        sys.exit(f"{GPKG} nao existe; rode antes scripts/03_preparo.py")
    DEST.mkdir(parents=True, exist_ok=True)

    mj = gpd.read_file(GPKG, layer="municipio_javali")[
        ["cod_municipio", "nome_municipio", "sigla_uf", "nome_uf",
         "area_km2", "n_registros", "ano_primeiro", "ano_ultimo",
         "decada_primeiro", "registros_por_mil_km2", "geometry"]]
    uf = gpd.read_file(GPKG, layer="uf")[
        ["sigla_uf", "nome_uf", "nome_regiao", "area_km2", "n_registros",
         "densidade_10mil_km2", "ano_primeiro", "n_municipios",
         "n_municipios_com_registro", "pct_municipios_com_registro",
         "geometry"]]
    oco = gpd.read_file(GPKG, layer="ocorrencia")[
        ["id_ocorrencia", "nome_municipio", "sigla_uf", "ano", "decada",
         "base_registro", "instituicao", "geometry"]]

    print("exportando GeoJSON para o visualizador web:")
    exporta(mj, "municipio_javali", simplificar=True)
    exporta(uf, "uf", simplificar=True)
    exporta(oco, "ocorrencia", simplificar=False)

    por_decada = (mj.groupby("decada_primeiro").size().to_dict())
    meta = {
        "gerado_em": datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S UTC"),
        "titulo": "Até onde chegou o javali",
        "subtitulo": "Ano do primeiro registro de Sus scrofa por município, "
                     f"{int(oco['ano'].min())}–{int(oco['ano'].max())}",
        "fonte": "Ocorrências: GBIF (Sus scrofa, Brasil). "
                 "Unidades espaciais: IBGE, malhas v3.",
        "n_ocorrencias": len(oco),
        "n_municipios": len(mj),
        "n_ufs_com_registro": int((uf["n_registros"] > 0).sum()),
        "ano_min": int(oco["ano"].min()),
        "ano_max": int(oco["ano"].max()),
        "decadas": [
            {"codigo": c, **CORES_DECADA[c],
             "n_municipios": int(por_decada.get(c, 0))}
            for c in CORES_DECADA],
        "classes_densidade": CLASSES_DENSIDADE,
        "cor_ponto": COR_PONTO,
        "serie_anual": {str(int(a)): int(n) for a, n
                        in oco.groupby("ano").size().items()},
    }
    (DEST / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  {'meta.json':<28} "
          f"{(DEST / 'meta.json').stat().st_size / 1000:>13.0f} kB")

    # versao embutida, para o visualizador abrir sem servidor
    partes = ["// Gerado por scripts/08_exporta_web.py - nao editar a mao.",
              f"// {meta['gerado_em']}"]
    for nome, variavel in (("meta", "META"),
                           ("municipio_javali", "MUNICIPIOS"),
                           ("uf", "UFS"),
                           ("ocorrencia", "OCORRENCIAS")):
        arquivo = DEST / (f"{nome}.json" if nome == "meta"
                          else f"{nome}.geojson")
        partes.append(f"const {variavel} = "
                      f"{arquivo.read_text(encoding='utf-8').strip()};")
    js = DEST / "dados.js"
    js.write_text("\n".join(partes) + "\n", encoding="utf-8")
    print(f"  {'dados.js':<28} "
          f"{js.stat().st_size / 1000:>13.0f} kB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
