# Entrega — exercício de criação de mapa temático

**Disciplina:** CSI803 – Banco de Dados Geográficos — UFOP/DECSI
**Professor:** Bruno R. Monteiro
**Aluno:** Lucas Mendes Figueiroa — matrícula 19.2.8979

**Repositório:** <https://github.com/LucasMendesFigueiroa/mapa-tematico>

**Arquivo entregue:** [`entrega/mapa-tematico-javali.pdf`](https://github.com/LucasMendesFigueiroa/mapa-tematico/blob/master/entrega/mapa-tematico-javali.pdf)
— 2 páginas em A3 paisagem; página 1 com a fonte dos dados, os procedimentos de
extração e preparação e a interpretação; página 2 com o mapa temático.

---

## O que foi feito

**Tema.** A frente de invasão do javali-europeu (*Sus scrofa*) no Brasil, espécie
exótica invasora declarada praga de significância econômica e ambiental
(IN 03/2013 MAPA/Ibama). O mapa responde a uma pergunta: *até onde o javali
chegou e em que ritmo?*

**Dados.** 1.936 ocorrências georreferenciadas do **GBIF** (14 conjuntos de
dados; SISBio/ICMBio e iNaturalist respondem por 97%) cruzadas com a **malha
municipal e estadual do IBGE** (malhas v3, SIRGAS 2000). Nenhum dos dois é dado
de censo: as ocorrências vêm de coleções científicas e de ciência cidadã, e só
ganham geografia depois do cruzamento espacial.

**Tratamento.** Limpeza (sem ano, incerteza posicional acima de 10 km, ponto
fora do território) → junção espacial ponto-em-polígono (`within`) com a malha
do IBGE → agregação por município e por UF → domínios em tabelas próprias →
carga em GeoPackage (EPSG:4674). Restaram **1.910 ocorrências em 233 municípios
de 18 UFs**. Todo o processo está em scripts Python versionados e é
reexecutável do zero com `executar_tudo.ps1`.

**Mapa.** Coroplético dos municípios pela década do primeiro registro, pontos
das ocorrências individuais, mapa auxiliar de densidade por UF (registros por
10 mil km², em projeção Policônica EPSG:5880) e gráfico da série anual com a
curva acumulada de municípios invadidos.

## Onde está cada coisa no repositório

| Caminho | Conteúdo |
|---|---|
| `entrega/mapa-tematico-javali.pdf` | **o arquivo da entrega** |
| `README.md` | fonte dos dados, procedimentos, como reproduzir, limitações |
| `DICIONARIO.md` | atributos, tipos, domínios e unidades de cada camada |
| `scripts/01..09_*.py` | pipeline, da coleta na API ao PDF |
| `dados/tratados/javali.gpkg` | base pronta para abrir no QGIS |
| `dados/brutos/PROVENIENCIA.md` | URL, data, tamanho e SHA-256 de cada download |
| `qgis/mapa_javali.qgz` | projeto QGIS com a simbologia e o layout de 2 páginas |
| `docs/validacao.txt` | saída da validação automática da base |
| `docs/omtg.svg` | diagrama de classes OMT-G |
| `docs/transformacao.svg` | diagrama de transformação |
| `docs/apresentacao.svg` | diagrama de apresentação |
| `web/index.html` | mapa interativo (abre com duplo clique, sem servidor) |

## Software

QGIS 3.44 LTR e Python 3.12 (GeoPandas, Shapely, PyQGIS, matplotlib); Leaflet no
visualizador web.
