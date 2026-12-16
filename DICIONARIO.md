# Dicionário de dados

Base: `dados/tratados/javali.gpkg` (OGC GeoPackage 1.3).
Todas as camadas espaciais em **SIRGAS 2000 — EPSG:4674**.
Áreas calculadas em **EPSG:5880** (SIRGAS 2000 / Brazil Polyconic) e expressas
em km².

Convenções: **PK** = identificador; **derivado** = calculado em
`scripts/03_preparo.py`, não existe na fonte; **domínio** = valor restrito a
uma tabela de domínio deste mesmo GeoPackage.

---

## `ocorrencia` — Point (1.910 feições)

Um registro de *Sus scrofa* no Brasil, já localizado no município por junção
espacial.

| Atributo | Tipo | Obrig. | Domínio / unidade | Origem |
|---|---|---|---|---|
| `id_ocorrencia` | texto | sim | **PK** — `gbifID` | GBIF |
| `cod_municipio` | texto(7) | sim | código IBGE; FK → `municipio` | derivado (junção espacial) |
| `nome_municipio` | texto | sim | — | IBGE (pelo código) |
| `sigla_uf` | texto(2) | sim | FK → `uf` | derivado (junção espacial) |
| `ano` | inteiro | sim | 2000–ano corrente | GBIF (`year`) |
| `mes` | inteiro | não | 1–12 | GBIF (`month`) |
| `decada` | texto | sim | **domínio** `dominio_decada` | derivado do `ano` |
| `base_registro` | texto | sim | **domínio** `dominio_base_registro` | GBIF (`basisOfRecord`) |
| `incerteza_m` | inteiro | não | metros; ≤ 10.000 | GBIF (`coordinateUncertaintyInMeters`) |
| `conjunto_dados` | texto | sim | UUID do conjunto no GBIF | GBIF (`datasetKey`) |
| `instituicao` | texto | não | — | GBIF (`institutionCode`) |
| `geometry` | Point | sim | EPSG:4674 | GBIF (lat/lon), reprojetado |

Não foram levados para a base tratada: `recordedBy` (nome de quem registrou —
dado pessoal, não usado em nenhuma visualização) e os demais ~90 campos do
Darwin Core que o preparo não consome.

---

## `municipio` — MultiPolygon (5.570 feições)

Malha municipal do IBGE, camada de contexto e unidade de referência da junção
espacial.

| Atributo | Tipo | Obrig. | Domínio / unidade | Origem |
|---|---|---|---|---|
| `cod_municipio` | texto(7) | sim | **PK** — código IBGE | IBGE (malhas, `codarea`) |
| `nome_municipio` | texto | sim | — | IBGE (localidades) |
| `sigla_uf` | texto(2) | sim | FK → `uf` | IBGE (localidades) |
| `nome_uf` | texto | sim | — | IBGE |
| `nome_regiao` | texto | sim | Norte … Centro-Oeste | IBGE |
| `nome_mesorregiao` | texto | sim | — | IBGE |
| `area_km2` | real | sim | km² (EPSG:5880) | derivado |
| `geometry` | MultiPolygon | sim | EPSG:4674 | IBGE |

---

## `municipio_javali` — MultiPolygon (233 feições)

Subconjunto de `municipio` com ao menos um registro, mais os agregados que o
mapa usa. É a classe temática do coroplético.

| Atributo | Tipo | Obrig. | Domínio / unidade | Origem |
|---|---|---|---|---|
| `cod_municipio` | texto(7) | sim | **PK**; FK → `municipio` | IBGE |
| `nome_municipio`, `sigla_uf`, `nome_uf`, `nome_regiao`, `nome_mesorregiao`, `area_km2` | — | sim | iguais aos de `municipio` | IBGE / derivado |
| `n_registros` | inteiro | sim | ≥ 1 | derivado (agregação espacial) |
| `ano_primeiro` | inteiro | sim | 2000–ano corrente | derivado — `min(ocorrencia.ano)` |
| `ano_ultimo` | inteiro | sim | ≥ `ano_primeiro` | derivado — `max(ocorrencia.ano)` |
| `decada_primeiro` | texto | sim | **domínio** `dominio_decada` | derivado — **variável mapeada** |
| `registros_por_mil_km2` | real | sim | registros / 1.000 km² | derivado |
| `geometry` | MultiPolygon | sim | EPSG:4674 | IBGE |

---

## `uf` — MultiPolygon (27 feições)

Unidades da federação, obtidas pela **dissolução** dos municípios (fusão por
`sigla_uf`), com os agregados do mapa auxiliar.

| Atributo | Tipo | Obrig. | Domínio / unidade | Origem |
|---|---|---|---|---|
| `cod_uf` | texto(2) | sim | **PK** — código IBGE | IBGE (localidades) |
| `sigla_uf` | texto(2) | sim | AC … TO | IBGE |
| `nome_uf` | texto | sim | — | IBGE |
| `nome_regiao` | texto | sim | — | IBGE |
| `area_km2` | real | sim | km² (EPSG:5880) | derivado |
| `n_registros` | inteiro | sim | ≥ 0 | derivado |
| `densidade_10mil_km2` | real | sim | registros / 10.000 km² | derivado — **variável do mapa auxiliar** |
| `ano_primeiro` | inteiro | não | nulo onde não há registro | derivado |
| `ano_ultimo` | inteiro | não | nulo onde não há registro | derivado |
| `decada_primeiro` | texto | não | **domínio** `dominio_decada` | derivado |
| `n_municipios` | inteiro | sim | — | derivado |
| `n_municipios_com_registro` | inteiro | sim | ≤ `n_municipios` | derivado |
| `pct_municipios_com_registro` | real | sim | 0–100 (%) | derivado |
| `geometry` | MultiPolygon | sim | EPSG:4674 | derivado (dissolução) |

---

## `dominio_decada` — tabela de atributos (3 linhas)

Classes do coroplético. Registrada no GeoPackage com
`data_type = 'attributes'`.

| `codigo` | `inicio` | `descricao` |
|---|---:|---|
| `2000-2009` | 2000 | Chegada registrada até 2009 |
| `2010-2019` | 2010 | Chegada registrada entre 2010 e 2019 |
| `2020-2029` | 2020 | Chegada registrada de 2020 em diante |

| Atributo | Tipo | Obrig. | Observação |
|---|---|---|---|
| `codigo` | texto | sim | **PK**; valor de `decada` e `decada_primeiro` |
| `inicio` | inteiro | sim | primeiro ano da classe |
| `descricao` | texto | sim | texto da legenda |
| `ordem` | inteiro | sim | ordem de exibição na legenda |

---

## `dominio_base_registro` — tabela de atributos (8 linhas)

Tradução dos valores de `basisOfRecord` do padrão **Darwin Core**, usado pelo
GBIF.

| `codigo` | `descricao` |
|---|---|
| `HUMAN_OBSERVATION` | Observação humana |
| `MACHINE_OBSERVATION` | Observação automática (armadilha/sensor) |
| `PRESERVED_SPECIMEN` | Espécime preservado em coleção |
| `LIVING_SPECIMEN` | Espécime vivo |
| `MATERIAL_SAMPLE` | Amostra de material |
| `MATERIAL_ENTITY` | Entidade material |
| `OBSERVATION` | Observação |
| `OCCURRENCE` | Ocorrência (sem detalhamento) |

| Atributo | Tipo | Obrig. | Observação |
|---|---|---|---|
| `codigo` | texto | sim | **PK**; valor de `ocorrencia.base_registro` |
| `descricao` | texto | sim | rótulo em português |
| `ordem` | inteiro | sim | ordem de exibição |

---

## Restrições de integridade verificadas

Checadas a cada execução de `scripts/04_valida.py`
(saída em `docs/validacao.txt`):

| Tipo | Restrição |
|---|---|
| Domínio | `base_registro` ∈ `dominio_base_registro`; `decada` e `decada_primeiro` ∈ `dominio_decada`; `2000 ≤ ano ≤` ano corrente |
| Chave | `id_ocorrencia` e `cod_municipio` únicos |
| Referencial | `ocorrencia.cod_municipio` → `municipio`; `municipio_javali.cod_municipio` → `municipio`; `ocorrencia.sigla_uf` → `uf` |
| **Espacial** | toda `ocorrencia` está **within** o seu `municipio` e a sua `uf` |
| Agregação | Σ `municipio_javali.n_registros` = Σ `uf.n_registros` = nº de ocorrências; `municipio_javali.ano_primeiro` = `min(ocorrencia.ano)` |
| Geometria | nenhuma geometria nula, vazia ou inválida (OGC Simple Features) |

---

## Dados derivados para a web

`scripts/08_exporta_web.py` gera, em `web/dados/`, as mesmas camadas em GeoJSON
**EPSG:4326** (exigência da RFC 7946), com fronteiras simplificadas por
Douglas-Peucker (tolerância 0,01°, ~1 km), além de `meta.json` (classes, cores
e números do mapa) e `dados.js` (tudo embutido, para o visualizador abrir sem
servidor). São arquivos derivados: a fonte de verdade é o GeoPackage.
