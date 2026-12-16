# Proveniencia dos dados brutos

Arquivo gerado pelos scripts de coleta. Os dados brutos em si nao
sao versionados (ver `.gitignore`); este registro permite refaze-los
e conferir que nao mudaram.

## GBIF - ocorrencias de Sus scrofa (javali)

- Coletado em: 2026-12-15 15:34:04 UTC
- Endpoint: `https://api.gbif.org/v1/occurrence/search`
- Consulta: `country=BR&taxonKey=7705930&hasCoordinate=true&hasGeospatialIssue=false`
- Link equivalente no site: <https://www.gbif.org/occurrence/search?country=BR&taxonKey=7705930&hasCoordinate=true&hasGeospatialIssue=false>
- Total informado pela API (`count`): **1936**
- Registros gravados: **1936**
- Arquivo: `dados/brutos/gbif_sus_scrofa.jsonl` (1769598 bytes)
- SHA-256: `62b2b460714b5d600c7008de5dc0b5e2aa3ddeedcc8506d5262ea14c9b9537a0`
- SRC de origem: EPSG:4326 (lat/lon WGS 84), reprojetado para EPSG:4674 (SIRGAS 2000) no preparo.

### Conjuntos de dados de origem (atribuicao obrigatoria)

| Conjunto | Publicador | Licenca | Registros |
|---|---|---|---:|
| [ICMBio / Dados de ocorrência de espécies do Sistema de Autorização e Informações de Biodiversidade (SISBio) do ICMBio](https://www.gbif.org/dataset/ffe38a37-d659-4b1a-a935-5a5264e3cc0a) | Instituto Chico Mendes de Conservação da Biodiversidade - ICMBIO | CC BY 4.0 | 1746 |
| [iNaturalist Research-grade Observations](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7) | iNaturalist.org | CC BY-NC 4.0 | 133 |
| [PELD - MANP / Amostragem de Mamíferos em reflorestamentos e fragmentos de floresta estacional semidecidual, norte do Paraná, Brasil](https://www.gbif.org/dataset/78f7dcfe-c780-42e2-aee9-b89a360f10e9) | Universidade Estadual de Londrina (UEL) | CC BY-NC 4.0 | 17 |
| [Global Roadkill Data: a dataset on terrestrial vertebrate mortality caused by collision with vehicles (Systematic Records)](https://www.gbif.org/dataset/d3b6cb30-0a64-4f82-91ea-0bb14637ee17) | CIBIO (Research Center in Biodiversity and Genetic Resources) Portugal | CC BY 4.0 | 12 |
| [Onçafari / Registros de vertebrados terrestres por armadilhas fotográficas nas Fazendas Vera Lúcia e Barra Mansa, Pantanal, Mato Grosso do Sul, Brasil](https://www.gbif.org/dataset/fd69f9f2-65fd-4593-a380-a2a07adde9e5) | Onçafari | CC BY-NC 4.0 | 7 |
| [NABU/naturgucker](https://www.gbif.org/dataset/6ac3f774-d9fb-4796-b3e9-92bf6c81c084) | naturgucker.de | CC BY 4.0 | 5 |
| [Occurrences in SinBiota](https://www.gbif.org/dataset/c1c5ef4b-8309-4f04-9247-3f7644260c85) | Programa BIOTA/FAPESP - The Virtual Institute of Biodiversity | CC BY-NC 4.0 | 5 |
| [Brandt Meio Ambiente - Monitoramento da mastofauna terrestre - Usina Hidrelétrica de São Simão](https://www.gbif.org/dataset/780b82b2-a855-4e4e-ae32-abbe69e0381b) | Brandt Meio Ambiente Ltda | CC BY-NC 4.0 | 4 |
| [Observation.org, Nature data from around the World](https://www.gbif.org/dataset/8a863029-f435-446a-821e-275f4f641165) | Observation.org | CC BY-NC 4.0 | 2 |
| [Mammal Collection (MHNG-MAMO) of Muséum d'histoire naturelle de Genève](https://www.gbif.org/dataset/5a659248-1f70-11e3-b2c5-00145eb45e9a) | Swiss Natural History Collections - SwissNatColl | CC BY 4.0 | 1 |
| [Global Roadkill Data: a dataset on terrestrial vertebrate mortality caused by collision with vehicles (Opportunistic Records)](https://www.gbif.org/dataset/65908f95-5ab6-48d9-bf6d-6da274ed730e) | CIBIO (Research Center in Biodiversity and Genetic Resources) Portugal | CC BY 4.0 | 1 |
| [ZUEC-MAM - Coleção de Mamíferos do Museu de Zoologia da UNICAMP](https://www.gbif.org/dataset/8cc8f167-d9eb-4b50-905a-34895bb13325) | Universidade Estadual de Campinas | CC BY-NC 4.0 | 1 |
| [INSDC Sequences](https://www.gbif.org/dataset/d8cd16ba-bb74-4420-821e-083f2bac17c2) | European Nucleotide Archive (EMBL-EBI) | CC BY 4.0 | 1 |
| [Inventário da Fauna do Município de Araraquara](https://www.gbif.org/dataset/fe7657bc-aa54-4b5d-b084-f5c91275ad62) | Sistema de Informação sobre a Biodiversidade Brasileira - SiBBr | CC BY-NC 4.0 | 1 |

## IBGE - malhas municipais e estaduais

- Coletado em: 2026-12-15 15:35:00 UTC
- Malhas: `https://servicodados.ibge.gov.br/api/v3/malhas` (`qualidade=intermediaria`, GeoJSON)
- Localidades: `https://servicodados.ibge.gov.br/api/v1/localidades`
- Licenca: dados abertos do IBGE, uso livre mediante citacao da fonte
- SRC de origem: EPSG:4674 (SIRGAS 2000), o mesmo adotado na base
- Municipios na malha: **5570** (lista de localidades: 5571)
- Atributo unico das malhas: `codarea` (codigo IBGE); nome e UF vem da API de localidades, casados pelo codigo no preparo.

| Arquivo | Feicoes/itens | Bytes | SHA-256 |
|---|---:|---:|---|
| `estados.json` | 27 | 2446 | `6b001067b04e037095410ce8d33e11a2d77bf63750354a09608b12f086324f04` |
| `municipios.json` | 5571 | 2372053 | `28df854e73f8664a78049fed4bd0ca281047cb69dff73ae7e3660812938feb98` |
| `malha_ufs.json` | 27 | 251135 | `09bc90c2391229ed1b07f11bbde0986180139f64b5e882379d8926c21eff0052` |
| `malha_municipios_AC.json` | 22 | 103358 | `270afebd3ffbca1750592cadb20ec65f65b88e3c91b4ab4c11871872a0679772` |
| `malha_municipios_AL.json` | 102 | 86342 | `ab1b1e740bb633ccc58906c3bdd43965d9556336bda73152a5312134cd4f3fee` |
| `malha_municipios_AP.json` | 16 | 123540 | `c9253f81329301e2984c94d4cb3f08d0dd72b383d37c5a3677f7afa8c3f33f38` |
| `malha_municipios_AM.json` | 62 | 677470 | `2496481609f0c34d0189ce076e4970b75185cf38775fe0b46cedee23c4f730b4` |
| `malha_municipios_BA.json` | 417 | 873982 | `909017a4f91e7950cea123d2601a53b64c70acdb2b256548be25ca9e703cc572` |
| `malha_municipios_CE.json` | 184 | 311039 | `f292f3fc5fd5aba049cb153800055e9e07767af55b1afe1c15977613f9662d85` |
| `malha_municipios_DF.json` | 1 | 2603 | `b6a1159a1029a4534f183ed96a14360b3b2dc602501dc3ddfd2b71952cb97c2b` |
| `malha_municipios_ES.json` | 78 | 153934 | `b65b4ce5d7c72504e99e363068c35206398ce5d380ec4d1e4065e17cd7669e19` |
| `malha_municipios_GO.json` | 246 | 734377 | `b047558c4a611c3b52da514486b2b4898f56c4b38d69ed765cd74b41ebec48fe` |
| `malha_municipios_MA.json` | 217 | 457327 | `74e94df4a853440b185d791650fde2938c10c39a4468045c58c0673db22e453b` |
| `malha_municipios_MT.json` | 141 | 850075 | `ec3845b293909a7a2f65a30855b243621c9230aec16058ec175167a7413f381a` |
| `malha_municipios_MS.json` | 79 | 373409 | `2390b70e792ca4f24c54e8e26afbd1457f1e019b295fa852f56602a26524223f` |
| `malha_municipios_MG.json` | 853 | 1824901 | `6700b0db2c39a9238a47c553fa12020b0bcb0b66fce3416cafa8d3aab4e93ec6` |
| `malha_municipios_PA.json` | 144 | 755558 | `88ec5a369b5e29c86bf6c9a71d1f77e9176f52d94e99f0b155dab851bed9a163` |
| `malha_municipios_PB.json` | 223 | 215340 | `16f6cb8495460d850a7d58dd607c787fd405610721555e8dfc25ed931c3190ad` |
| `malha_municipios_PR.json` | 399 | 727970 | `e9e25db0578e6ee9d10b4658af18cba2b9b3b72fd18a973f2806a6073770a859` |
| `malha_municipios_PE.json` | 185 | 223489 | `148078d58bbc3cd164385492e519c02f12a7d57b898eb038742b01432b20d67f` |
| `malha_municipios_PI.json` | 224 | 284921 | `67639849b3f900062ab35204bfbcd746d0aa891a6abfb185c4b5dd5ec2a87fb1` |
| `malha_municipios_RJ.json` | 92 | 153090 | `e3db2bf8a62083e3244397484c743871035141b1b53c4b2b41f662e55b794c6c` |
| `malha_municipios_RN.json` | 167 | 129491 | `68fd860f10672e0e4ec0006bbd417a93b2692ee99201a5d9db2978ff2fd6946e` |
| `malha_municipios_RS.json` | 497 | 880952 | `18b8734d915aba772757c73cf9b68e9b0ca71499a6a5856b4424f6a41a431c82` |
| `malha_municipios_RO.json` | 52 | 232110 | `080c2a101d64d8ff8eaa084c3eb2f972ad552c31beb2bcc5e4f50cb41e2f99fe` |
| `malha_municipios_RR.json` | 15 | 133062 | `4b69972f864220f2f56b1734b0e8dba5cbd2c88f909bbe09180da0b607f71d21` |
| `malha_municipios_SC.json` | 295 | 450837 | `2e97966746dab34a05e3a02f4a79e2b85550fce5afa5baac5e47e8f5141be5da` |
| `malha_municipios_SP.json` | 645 | 1011746 | `a9296e20334db2f4c6d86e74d97dec46842ab0c849f5b93076633c5e8348668d` |
| `malha_municipios_SE.json` | 75 | 81308 | `ed4ec46239674003552c2a99e016968696ef8b6979dda3cf6042a749475ef2c5` |
| `malha_municipios_TO.json` | 139 | 456346 | `6d1776c4626279723ff49d0a8f9f8f24f93f87d767a6a3060f0daebb2b1eb611` |

URLs usadas (mesmo padrao para as 27 UFs):

```
https://servicodados.ibge.gov.br/api/v1/localidades/estados?orderBy=nome
https://servicodados.ibge.gov.br/api/v1/localidades/municipios?view=nivelado
https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/vnd.geo+json&intrarregiao=UF&qualidade=intermediaria
https://servicodados.ibge.gov.br/api/v3/malhas/estados/31?formato=application/vnd.geo+json&intrarregiao=municipio&qualidade=intermediaria
```
