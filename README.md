# Até onde chegou o javali

Mapa temático da **frente de invasão do javali-europeu (*Sus scrofa*) no
Brasil**, montado a partir de ocorrências abertas do **GBIF** cruzadas com a
**malha municipal do IBGE** — da coleta na API ao PDF de entrega, tudo
reprodutível por script.

Exercício de **criação de mapa temático** da disciplina **CSI803 – Banco de
Dados Geográficos** (UFOP/DECSI, Prof. Bruno R. Monteiro).

**Entrega:** [`entrega/mapa-tematico-javali.pdf`](entrega/mapa-tematico-javali.pdf)
— 2 páginas em A3 paisagem (página 1: fonte, procedimentos e interpretação;
página 2: o mapa).

![Página do mapa](docs/previa_layout_2.png)

---

## 1. A pergunta do mapa

O javali-europeu é espécie exótica invasora no Brasil e **praga de
significância econômica e ambiental declarada** (IN Ibama/MAPA 03/2013, que
autoriza seu controle). Não existe censo de javalis: o que existe são
**registros de onde o animal foi visto, fotografado, atropelado ou coletado**.

O mapa não tenta medir quantos javalis há. Ele responde a outra pergunta, que
o dado disponível sustenta:

> **Até onde chegou o javali, e em que ritmo?**

A variável mapeada é o **ano do primeiro registro em cada município** — basta
um registro para marcar a chegada, o que a torna robusta ao volume desigual de
amostragem. Sobre o coroplético vêm os pontos das ocorrências individuais, e um
mapa auxiliar normaliza o total de registros pela área de cada UF.

**O que o mapa mostra:** um núcleo antigo no Sul e no Pantanal (6 municípios
com registro até 2009) e, a partir de 2010, espalhamento pelo interior
paulista, Triângulo Mineiro e Centro-Oeste — 131 municípios entram entre 2010 e
2019 e outros 96 de 2020 em diante, chegando a 233 municípios em 18 UFs.

---

## 2. Números da base

| | |
|---|---:|
| Ocorrências georreferenciadas | **1.910** |
| Municípios com ao menos um registro | **233** (4,2% do país) |
| UFs com registro | **18** de 27 |
| Período | **2001–2026** |
| UF com mais registros | MS (670), SP (418), SC (356) |
| Maior densidade | SC, 37,1 registros por 10 mil km² |

| Camada | Geometria | SRID | Feições | Conteúdo |
|---|---|---|---:|---|
| `ocorrencia` | Point | 4674 | 1.910 | Registros de *Sus scrofa*, já localizados no município |
| `municipio` | MultiPolygon | 4674 | 5.570 | Malha municipal do IBGE (contexto) |
| `municipio_javali` | MultiPolygon | 4674 | 233 | Municípios com registro, com os agregados do mapa |
| `uf` | MultiPolygon | 4674 | 27 | UFs derivadas por dissolução dos municípios |
| `dominio_decada` | — | — | 3 | Domínio das classes do mapa |
| `dominio_base_registro` | — | — | 8 | Domínio do tipo de registro (Darwin Core) |

Tudo em um GeoPackage único:
[`dados/tratados/javali.gpkg`](dados/tratados/javali.gpkg) (14 MB), em
**SIRGAS 2000 (EPSG:4674)**. Atributos, tipos e domínios em
[`DICIONARIO.md`](DICIONARIO.md).

---

## 3. Fonte dos dados

### 3.1 GBIF — ocorrências de *Sus scrofa*

- **Fonte:** GBIF, *Global Biodiversity Information Facility* —
  <https://www.gbif.org/>
- **Endpoint:** `https://api.gbif.org/v1/occurrence/search`
- **Consulta:** `country=BR&taxonKey=7705930&hasCoordinate=true&hasGeospatialIssue=false`
  ([mesma busca no site](https://www.gbif.org/occurrence/search?country=BR&taxonKey=7705930&hasCoordinate=true&hasGeospatialIssue=false))
- **Coleta:** 15/12/2026 — **1.936 registros** de **14 conjuntos de dados**
- **SRC de origem:** EPSG:4326 (o GBIF normaliza tudo para WGS 84)

O `taxonKey` 7705930 é o identificador de *Sus scrofa* Linnaeus, 1758 no
*backbone* taxonômico do GBIF — mais estável do que buscar pelo nome em texto.
`hasGeospatialIssue=false` descarta coordenadas que o próprio GBIF marca como
suspeitas (zero/zero, país trocado, etc.).

Os dois maiores conjuntos respondem por 97% dos registros: **SISBio/ICMBio**
(1.746, CC BY 4.0) e **iNaturalist** (133, CC BY-NC 4.0). A lista completa,
com publicador, licença e contagem por conjunto, está em
[`dados/brutos/PROVENIENCIA.md`](dados/brutos/PROVENIENCIA.md) e em
`dados/brutos/gbif_datasets.json`.

### 3.2 IBGE — unidades espaciais de referência

- **Malhas:** `https://servicodados.ibge.gov.br/api/v3/malhas/`
  (`qualidade=intermediaria`, GeoJSON) — 5.570 municípios, uma requisição por UF
- **Nomes:** `https://servicodados.ibge.gov.br/api/v1/localidades/`
- **Licença:** dados abertos do IBGE, uso livre mediante citação da fonte

O recorte oficial `BR_Municipios_2024.zip` tem 208 MB e não cabe num
repositório de exercício — nem é necessário na escala de uma folha A3. A API de
malhas devolve o mesmo recorte territorial generalizado, com cerca de 1% do
tamanho. A malha vem só com o código IBGE (`codarea`); nome, UF e região vêm da
API de localidades e são casados pelo código no preparo.

URL, data, tamanho em bytes e SHA-256 de cada arquivo baixado estão em
[`dados/brutos/PROVENIENCIA.md`](dados/brutos/PROVENIENCIA.md) — os brutos em
si não são versionados, mas podem ser refeitos e conferidos.

---

## 4. Extração e preparação

```
API do GBIF e do IBGE → limpeza → junção espacial ponto-em-polígono
                      → agregação espacial → GeoPackage → QGIS → PDF
```

**Limpeza** (log completo em [`docs/log_preparo.txt`](docs/log_preparo.txt)):

| Etapa | Registros |
|---|---:|
| Baixados do GBIF | 1.936 |
| − sem ano informado | −8 |
| − incerteza posicional acima de 10 km | −17 |
| − fora de qualquer município (um ponto no mar, na costa gaúcha) | −1 |
| **Na base final** | **1.910** |

**Cruzamento espacial.** O campo de estado do GBIF é texto livre e chega sujo
(`"Sp"`, `"São paulo"`, acentuação corrompida, vazios), então município e UF
**não** vêm do texto: vêm de uma junção espacial ponto-em-polígono (predicado
`within`) com a malha do IBGE.

**Derivações.** Por agregação espacial: contagem, ano do primeiro e do último
registro por município; contagem, área (medida em EPSG:5880, policônica) e
densidade por 10 mil km² por UF. A camada de UFs é obtida pela **dissolução**
dos municípios — assim a hierarquia espacial `uf` → `município` fica
topologicamente consistente por construção (sem isso, 4 ocorrências ficavam
dentro do município e fora do polígono da UF, porque as duas malhas do IBGE são
generalizadas de forma independente).

**Domínios.** `decada` / `decada_primeiro` e `base_registro` têm domínio
controlado, em tabelas próprias dentro do GeoPackage.

**Validação automática** ([`docs/validacao.txt`](docs/validacao.txt)) — na
última execução, **todos os testes passaram**:

- estrutura declarada no GeoPackage (SRID e tipo geométrico de cada camada);
- 0 geometrias inválidas, vazias ou nulas (3 polígonos da malha generalizada
  foram reparados com `make_valid` no preparo);
- 0 nulos em campo obrigatório, 0 valores fora do domínio, 0 chaves órfãs;
- **restrição de integridade espacial**: as 1.910 ocorrências estão dentro do
  município *e* da UF a que foram atribuídas;
- agregações coerentes com a contagem de pontos;
- total conferido contra o `count` atual da API do GBIF.

---

## 5. O mapa

Produzido no **QGIS 3.44**, com o projeto e o layout montados por código
(PyQGIS) — apagar o `.qgz` e rodar o script devolve exatamente o mesmo mapa.

- **Projeto:** [`qgis/mapa_javali.qgz`](qgis/mapa_javali.qgz) (abre e edita
  normalmente na interface do QGIS)
- **Layout:** uma única composição A3 paisagem de **duas páginas**
- **Projeção do mapa:** Policônica do Brasil (EPSG:5880)

Simbologia, com justificativa de cada escolha, no **diagrama de apresentação**:

| | |
|---|---|
| `municipio_javali` | coroplético por `decada_primeiro`, rampa sequencial azul de uma só matiz (clara → escura, do mais antigo ao mais recente) |
| `ocorrencia` | pontos laranja de 1,5 mm com anel branco — matiz oposta à do coroplético |
| `uf` | contorno cinza e rótulo da sigla com halo branco |
| `uf` (auxiliar) | coroplético de densidade em 5 classes fixas, com cinza neutro para "sem registro" — ausência não é intensidade baixa |
| `municipio` | fundo de contexto cinza-claro |

---

## 6. Diagramas (aulas 7 e 8)

| Diagrama | Arquivo |
|---|---|
| Classes OMT-G | [`docs/omtg.svg`](docs/omtg.svg) |
| Transformação | [`docs/transformacao.svg`](docs/transformacao.svg) |
| Apresentação | [`docs/apresentacao.svg`](docs/apresentacao.svg) |

![Diagrama de classes OMT-G](docs/omtg.svg)

O diagrama de transformação registra as cinco operações que produzem as classes
derivadas (junção espacial, duas agregações espaciais, fusão e simplificação) e
marca com contorno tracejado o que não é materializado. O de apresentação
descreve a simbologia de cada representação, na notação de três partes da aula 8.

---

## 7. Mapa interativo

[`web/index.html`](web/index.html) — abre com **duplo clique**, sem servidor e
sem internet: Leaflet está no próprio repositório e os dados vão embutidos em
`web/dados/dados.js`. Permite ligar e desligar camadas, filtrar por década,
andar no tempo com uma linha do tempo e consultar cada município ou ocorrência.
A legenda sai do mesmo `meta.json` que o mapa impresso usa, então as duas não
podem divergir.

---

## 8. Como reproduzir

Pré-requisito: **QGIS 3.44 LTR** instalado. O interpretador que vem com ele já
traz PyQGIS, GDAL, GeoPandas, pandas e matplotlib — não é preciso criar
ambiente virtual nem instalar nada.

```powershell
# da raiz do repositório
powershell -ExecutionPolicy Bypass -File executar_tudo.ps1
```

Ou, passo a passo:

```powershell
$py = "C:\Program Files\QGIS 3.44.15\bin\python-qgis-ltr.bat"
& $py scripts\01_coleta_gbif.py          # ocorrências no GBIF
& $py scripts\02_coleta_ibge.py          # malhas e nomes do IBGE
& $py scripts\03_preparo.py              # limpeza, cruzamento, GeoPackage
& $py scripts\04_valida.py               # validação da base
& $py scripts\05_grafico_serie.py        # gráfico de apoio
& $py scripts\06_monta_projeto_qgis.py   # projeto e layout do QGIS
& $py scripts\07_exporta_pdf.py          # PDF de entrega
& $py scripts\08_exporta_web.py          # dados do mapa interativo
& $py scripts\09_gera_diagramas.py       # diagramas OMT-G
```

| Script | O que faz |
|---|---|
| `01_coleta_gbif.py` | Pagina a API do GBIF, grava o bruto em JSONL e registra proveniência e licenças |
| `02_coleta_ibge.py` | Baixa a malha municipal (27 requisições), a lista de UFs e os nomes |
| `03_preparo.py` | Limpa, cruza no espaço, agrega, define domínios e escreve o GeoPackage |
| `04_valida.py` | 7 blocos de testes; termina com código ≠ 0 se algo falhar |
| `05_grafico_serie.py` | Série anual e municípios acumulados (PNG em escala de impressão) |
| `06_monta_projeto_qgis.py` | Projeto `.qgz`, simbologia e layout de 2 páginas (PyQGIS) |
| `07_exporta_pdf.py` | Exporta o PDF vetorial e confere páginas e orientação |
| `08_exporta_web.py` | GeoJSON simplificado + `meta.json` + `dados.js` do mapa web |
| `09_gera_diagramas.py` | Os três diagramas OMT-G em SVG |
| `lib_proveniencia.py`, `lib_qgis.py`, `lib_omtg.py` | Utilidades compartilhadas |

---

## 9. Limitações

- **Viés de esforço amostral.** Onde ninguém procura, nada aparece: a presença
  é confiável, a ausência não. Um município sem registro pode ter javali.
- **O pico de 2009** (462 registros) vem de uma campanha concentrada de
  registro do ICMBio, não de uma explosão populacional naquele ano. É outro
  motivo para mapear *quando chegou* em vez de *quantos registros há*.
- **Malha generalizada.** As fronteiras municipais são as da API do IBGE em
  qualidade intermediária; servem à escala do mapa, não a medições de precisão.
- **Recorte temporal.** Só registros de 2000 em diante (antes disso há 1
  registro no país inteiro).

---

## 10. Licenças e atribuição

**Dados:** os registros vêm de 14 conjuntos do GBIF com licença própria — 6 em
CC BY 4.0 (entre eles o SISBio/ICMBio, maior fonte) e 8 em CC BY-NC 4.0. Como há
conjuntos não comerciais na mistura, a base derivada neste repositório é
redistribuída sob **CC BY-NC 4.0**, com a atribuição conjunto a conjunto em
[`dados/brutos/PROVENIENCIA.md`](dados/brutos/PROVENIENCIA.md). As malhas são
dados abertos do IBGE, usados com citação da fonte.

**Código:** MIT. Ver [`LICENSE`](LICENSE).

**Leaflet** 1.9.4 (BSD-2-Clause), em `web/vendor/`.

Citação sugerida dos dados de ocorrência:

> GBIF.org (15 de dezembro de 2026). *GBIF Occurrence Download* — *Sus scrofa*,
> Brasil, registros com coordenada. <https://www.gbif.org/>
