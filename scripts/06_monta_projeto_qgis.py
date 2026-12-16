#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
Exercicio de mapa tematico - E5: projeto QGIS e composicao do mapa.

Monta `qgis/mapa_javali.qgz` por codigo (PyQGIS), com:
  - as quatro camadas do GeoPackage, simbolizadas;
  - rotulagem das UFs;
  - um layout A3 PAISAGEM de DUAS PAGINAS:
        pagina 1 - texto: fonte, procedimentos, leitura e limitacoes;
        pagina 2 - o mapa tematico, com mapa auxiliar, legenda, escala,
                   norte, grafico de apoio e creditos.

POR QUE MONTAR O PROJETO POR CODIGO:
o projeto fica reproduzivel (apagar o .qgz e rodar de novo devolve exatamente
o mesmo mapa), e cada decisao de simbologia fica escrita e comentada, que e o
conteudo do diagrama de apresentacao da aula 8 - ver docs/apresentacao.svg.
O arquivo .qgz continua sendo um projeto QGIS normal, que abre e pode ser
editado na interface.

SIMBOLOGIA (resumo; detalhe em DICIONARIO.md e docs/apresentacao.svg):
  municipio .......... fundo de contexto, cinza muito claro
  municipio_javali ... coropletico por `decada_primeiro` (rampa sequencial
                       azul, claro = chegada antiga, escuro = chegada recente)
  ocorrencia ......... pontos laranja com anel branco
  uf ................. so contorno + rotulo da sigla
  mapa auxiliar ...... UFs em coropletico por `densidade_10mil_km2`
                       (rampa sequencial laranja, graduada em 5 classes)

Uso:
    python scripts/06_monta_projeto_qgis.py
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from qgis.core import (
    QgsApplication, QgsCategorizedSymbolRenderer,
    QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFillSymbol,
    QgsGraduatedSymbolRenderer, QgsLayoutExporter, QgsLayoutItemLabel,
    QgsLayoutItemLegend, QgsLayoutItemMap, QgsLayoutItemPage,
    QgsLayoutItemPicture, QgsLayoutItemScaleBar, QgsLayoutPoint,
    QgsLayoutSize, QgsLegendStyle, QgsMarkerSymbol, QgsPalLayerSettings,
    QgsPrintLayout, QgsProject, QgsRectangle, QgsRendererCategory,
    QgsRendererRange, QgsSingleSymbolRenderer, QgsTextBufferSettings,
    QgsTextFormat, QgsUnitTypes, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
)
from osgeo import gdal
from qgis.PyQt.QtGui import QColor, QFont

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_qgis import encerra, inicia                     # noqa: E402

GPKG = RAIZ / "dados/tratados/javali.gpkg"
PROJETO = RAIZ / "qgis/mapa_javali.qgz"
GRAFICO = RAIZ / "docs/serie_javali.png"
PREVIA = RAIZ / "docs/previa_layout"

# ---------------------------------------------------------------- autoria
# Preencha com os nomes do grupo: o texto entra no rodape das duas paginas.
AUTORES = "Lucas Mendes Figueiroa (19.2.8979)"
DISCIPLINA = ("CSI803 – Banco de Dados Geográficos – UFOP/DECSI "
              "– Prof. Bruno R. Monteiro")

# ------------------------------------------------------------------ cores
# Rampa sequencial azul (passos 200, 400 e 650 da paleta de referencia):
# claro = chegada mais antiga, escuro = chegada mais recente.
AZUL = {"2000-2009": "#9dc8f7", "2010-2019": "#338ced", "2020-2029": "#0f4a96"}
ROTULO_DECADA = {
    "2000-2009": "até 2009",
    "2010-2019": "entre 2010 e 2019",
    "2020-2029": "de 2020 em diante",
}
LARANJA = "#f47230"            # ocorrencias
LARANJA_CLARO = "#fde3d1"      # extremo claro da rampa do mapa auxiliar
LARANJA_ESCURO = "#b8470f"     # extremo escuro da rampa do mapa auxiliar
CINZA_FUNDO = "#f4f4f4"
CINZA_LINHA = "#d8d8d8"
CINZA_UF = "#9c9c9c"
TINTA = "#191919"
TINTA_FRACA = "#666666"

MM = QgsUnitTypes.LayoutMillimeters
A3_L = (420.0, 297.0)
MARGEM = 15.0


# ------------------------------------------------------------- utilidades
def camada(nome: str, titulo: str) -> QgsVectorLayer:
    lyr = QgsVectorLayer(f"{GPKG}|layername={nome}", titulo, "ogr")
    if not lyr.isValid():
        sys.exit(f"camada invalida: {nome}")
    return lyr


def estatisticas(oco, mj, uf, mun) -> dict:
    """Numeros que entram no texto da pagina 1, lidos da propria base."""
    anos = [f["ano"] for f in oco.getFeatures()]
    ufs_com = [f for f in uf.getFeatures() if f["n_registros"] > 0]
    topo = sorted(ufs_com, key=lambda f: -f["n_registros"])[:3]
    densa = sorted(ufs_com, key=lambda f: -f["densidade_10mil_km2"])[0]
    por_decada = {}
    for f in mj.getFeatures():
        por_decada[f["decada_primeiro"]] = \
            por_decada.get(f["decada_primeiro"], 0) + 1
    return {
        "n_oco": oco.featureCount(),
        "n_mun": mj.featureCount(),
        "n_uf": len(ufs_com),
        "ano_min": min(anos),
        "ano_max": max(anos),
        "topo": [(f["sigla_uf"], f["n_registros"]) for f in topo],
        "densa": (densa["sigla_uf"], densa["densidade_10mil_km2"]),
        "por_decada": por_decada,
        "n_mun_total": mun.featureCount(),
        "n_dom_decada": camada("dominio_decada", "d").featureCount(),
        "n_dom_base": camada("dominio_base_registro", "d").featureCount(),
    }


# ------------------------------------------------------------ simbologia
def simboliza(mun, mj, oco, uf) -> None:
    mun.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
        "color": CINZA_FUNDO, "outline_color": CINZA_LINHA,
        "outline_width": "0.06"})))

    categorias = []
    for codigo, cor in AZUL.items():
        simbolo = QgsFillSymbol.createSimple({
            "color": cor, "outline_color": "#ffffff", "outline_width": "0.06"})
        categorias.append(
            QgsRendererCategory(codigo, simbolo, ROTULO_DECADA[codigo]))
    mj.setRenderer(QgsCategorizedSymbolRenderer("decada_primeiro", categorias))

    ponto = QgsMarkerSymbol.createSimple({
        "name": "circle", "color": LARANJA, "outline_color": "#ffffff",
        "outline_width": "0.2", "size": "1.5"})
    ponto.setOpacity(0.85)
    oco.setRenderer(QgsSingleSymbolRenderer(ponto))

    uf.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
        "color": "transparent", "outline_color": CINZA_UF,
        "outline_width": "0.2"})))

    # rotulo das UFs: sigla em cinza, com halo branco para nao sumir sobre
    # os poligonos escuros
    cfg = QgsPalLayerSettings()
    cfg.fieldName = "sigla_uf"
    formato = QgsTextFormat()
    formato.setFont(QFont("Arial", 9))
    formato.setSize(8)
    formato.setColor(QColor(TINTA_FRACA))
    buffer_ = QgsTextBufferSettings()
    buffer_.setEnabled(True)
    buffer_.setSize(0.8)
    buffer_.setColor(QColor("#ffffff"))
    formato.setBuffer(buffer_)
    cfg.setFormat(formato)
    cfg.placement = QgsPalLayerSettings.Placement.Horizontal
    uf.setLabeling(QgsVectorLayerSimpleLabeling(cfg))
    uf.setLabelsEnabled(True)


def simboliza_auxiliar(uf_aux) -> None:
    """Mapa auxiliar: densidade de registros por 10 mil km2.

    As classes sao FIXAS, e nao calculadas por quantis ou Jenks, por duas
    razoes: (a) nove UFs tem densidade zero e, num metodo automatico, cairiam
    na mesma classe das UFs com registro esparso, dizendo "pouco" onde o
    certo e "nenhum"; (b) limites redondos (1, 5 e 20 registros por 10 mil
    km2) sao mais faceis de ler na legenda do que quebras com tres decimais.
    A classe zero recebe cinza neutro - ausencia nao e intensidade baixa.
    """
    faixas = [
        (-0.001, 0.0001, "sem registro", CINZA_FUNDO),
        (0.0001, 1.0, "menos de 1", "#fde3d1"),
        (1.0, 5.0, "de 1 a 5", "#f9b184"),
        (5.0, 20.0, "de 5 a 20", LARANJA),
        (20.0, 1000.0, "20 ou mais", LARANJA_ESCURO),
    ]
    intervalos = []
    for inferior, superior, rotulo, cor in faixas:
        simbolo = QgsFillSymbol.createSimple({
            "color": cor, "outline_color": "#ffffff", "outline_width": "0.12"})
        intervalos.append(
            QgsRendererRange(inferior, superior, simbolo, rotulo))
    uf_aux.setRenderer(
        QgsGraduatedSymbolRenderer("densidade_10mil_km2", intervalos))


# ---------------------------------------------------------------- layout
def texto(layout, html: str, x: float, y: float, larg: float, alt: float,
          pagina: int) -> QgsLayoutItemLabel:
    item = QgsLayoutItemLabel(layout)
    item.setMode(QgsLayoutItemLabel.Mode.ModeHtml)
    item.setText(html)
    layout.addLayoutItem(item)
    item.attemptResize(QgsLayoutSize(larg, alt, MM))
    item.attemptMove(QgsLayoutPoint(x, y, MM), page=pagina)
    return item


def extensao_brasil(uf, destino: QgsCoordinateReferenceSystem,
                    folga: float = 0.03) -> QgsRectangle:
    tr = QgsCoordinateTransform(uf.crs(), destino, QgsProject.instance())
    ext = tr.transformBoundingBox(uf.extent())
    ext.grow(max(ext.width(), ext.height()) * folga)
    return ext


def milhar(n: int) -> str:
    """1910 -> '1.910' (separador de milhar brasileiro)."""
    return f"{n:,}".replace(",", ".")


def html_base(corpo: str, tamanho: int = 9) -> str:
    return (f'<div style="font-family:Arial,Helvetica,sans-serif;'
            f'font-size:{tamanho}pt;color:{TINTA};line-height:1.45">'
            f'{corpo}</div>')


def titulo_secao(txt: str) -> str:
    return (f'<p style="margin:0 0 4px 0;font-size:10.5pt;font-weight:bold;'
            f'color:{AZUL["2020-2029"]}">{txt}</p>')


def pagina_texto(layout, est: dict, hoje: str) -> None:
    """Pagina 1: fonte, procedimentos, leitura e limitacoes."""
    texto(layout, html_base(
        f'<p style="margin:0;font-size:30pt;font-weight:bold;'
        f'letter-spacing:-0.5px">Até onde chegou o javali</p>'
        f'<p style="margin:4px 0 0 0;font-size:13pt;color:{TINTA_FRACA}">'
        f'A frente de invasão do javali-europeu '
        f'(<i>Sus scrofa</i>) no Brasil, {est["ano_min"]}–{est["ano_max"]}'
        f'</p>'), MARGEM, 14, 390, 28, 0)

    tiles = [
        (milhar(est["n_oco"]), "registros georreferenciados"),
        (f'{est["n_mun"]}', "municípios com registro"),
        (f'{est["n_uf"]}', "unidades da federação"),
        (f'{est["ano_min"]}–{est["ano_max"]}', "período coberto"),
    ]
    celulas = "".join(
        f'<td style="padding:0 18px 0 0">'
        f'<div style="font-size:21pt;font-weight:bold;'
        f'color:{AZUL["2020-2029"]}">{v}</div>'
        f'<div style="font-size:8.5pt;color:{TINTA_FRACA}">{r}</div></td>'
        for v, r in tiles)
    texto(layout, html_base(
        f'<table cellspacing="0" cellpadding="0"><tr>{celulas}</tr></table>'),
        MARGEM, 46, 390, 24, 0)

    col1 = (
        titulo_secao("1. Fonte dos dados") +
        '<p style="margin:0 0 6px 0"><b>Ocorrências da espécie — GBIF</b> '
        '(<i>Global Biodiversity Information Facility</i>), agregador '
        'internacional que reúne registros de coleções científicas, '
        'monitoramentos e ciência cidadã. A consulta foi feita direto na API '
        'pública:</p>'
        f'<p style="margin:0 0 6px 0;font-family:Courier New,monospace;'
        f'font-size:7.5pt;color:{TINTA_FRACA}">api.gbif.org/v1/occurrence/'
        'search?country=BR&amp;taxonKey=7705930<br>'
        '&amp;hasCoordinate=true&amp;hasGeospatialIssue=false</p>'
        '<p style="margin:0 0 6px 0">O <code>taxonKey</code> é o identificador '
        'de <i>Sus scrofa</i> no backbone taxonômico do GBIF; os dois últimos '
        'filtros exigem coordenada e descartam coordenadas que o próprio GBIF '
        'marca como suspeitas. A consulta devolveu <b>1.936 registros</b> de '
        '14 conjuntos de dados — os maiores são o SISBio/ICMBio (1.746, '
        'CC BY 4.0) e o iNaturalist (133, CC BY-NC 4.0).</p>'
        '<p style="margin:0"><b>Unidades espaciais de referência — IBGE.</b> '
        'Malha municipal e nomes vieram dos serviços de dados do IBGE '
        '(<i>malhas</i> v3, qualidade intermediária, e <i>localidades</i>): '
        '5.570 municípios em SIRGAS 2000. A malha generalizada tem cerca de '
        '1% do tamanho do recorte oficial e é suficiente para a escala de uma '
        'folha A3.</p>')

    col2 = (
        titulo_secao("2. Extração e preparação") +
        '<p style="margin:0 0 5px 0">Todo o processo está em scripts Python '
        'versionados, executados com o interpretador do próprio QGIS:</p>'
        '<p style="margin:0 0 4px 0"><b>Coleta.</b> Paginação da API do GBIF '
        '(300 registros por requisição) e das 27 malhas estaduais. Cada '
        'arquivo é registrado com URL, data, tamanho e SHA-256.</p>'
        '<p style="margin:0 0 4px 0"><b>Limpeza.</b> Dos 1.936 registros '
        'brutos, saíram 8 sem ano informado e 17 com incerteza posicional '
        'acima de 10 km — nessa escala a coordenada não garante o município. '
        f'Restaram {milhar(est["n_oco"] + 1)} pontos.</p>'
        '<p style="margin:0 0 4px 0"><b>Cruzamento espacial.</b> O campo de '
        'estado do GBIF é texto livre e chega sujo ("Sp", "São paulo", '
        'acentuação corrompida); por isso município e UF foram obtidos por '
        'junção espacial ponto-em-polígono (predicado <i>within</i>) com a '
        'malha do IBGE. Um ponto caiu no mar, na costa gaúcha, e foi '
        f'descartado: ficaram <b>{milhar(est["n_oco"])}</b> ocorrências.</p>'
        '<p style="margin:0 0 4px 0"><b>Derivação.</b> Por agregação '
        'espacial calcularam-se, por município, o total de registros e o ano '
        'do primeiro registro; por UF, o total e a densidade por 10 mil km², '
        'com área medida em projeção policônica (EPSG:5880). A camada de UFs '
        'foi obtida pela dissolução dos municípios, para que a hierarquia '
        'espacial fique consistente.</p>'
        '<p style="margin:0"><b>Carga e validação.</b> Tudo foi gravado num '
        'GeoPackage (4 camadas em EPSG:4674 e 2 tabelas de domínio) e '
        'submetido a uma validação automática: geometria válida, domínios, '
        'chaves, contenção espacial e coerência das agregações.</p>')

    linhas_decada = "".join(
        f'<li style="margin:0 0 2px 0">{ROTULO_DECADA[c]}: '
        f'<b>{est["por_decada"].get(c, 0)}</b> municípios</li>'
        for c in ("2000-2009", "2010-2019", "2020-2029"))
    topo = ", ".join(f"{s} ({n})" for s, n in est["topo"])
    col3 = (
        titulo_secao("3. O que o mapa mostra") +
        '<p style="margin:0 0 5px 0">O javali-europeu é espécie exótica '
        'invasora no Brasil e praga de significância econômica e ambiental '
        'declarada (IN Ibama/MAPA 03/2013). O mapa não mede quantos javalis '
        'existem: mostra <b>quando o animal foi registrado pela primeira vez '
        'em cada município</b> — isto é, por onde e em que ritmo a frente de '
        'invasão avançou.</p>'
        f'<ul style="margin:0 0 5px 16px;padding:0">{linhas_decada}</ul>'
        '<p style="margin:0 0 5px 0">O desenho é claro: um núcleo antigo no '
        'Sul e no Pantanal e, a partir de 2010, espalhamento pelo interior '
        'paulista, Triângulo Mineiro e Centro-Oeste, acompanhando rios e '
        'eixos de agricultura. UFs com mais registros: '
        f'{topo}. Em densidade, {est["densa"][0]} lidera, com '
        f'{est["densa"][1]:.1f} registros por 10 mil km².</p>' +
        titulo_secao("4. Como ler (e o que não concluir)") +
        '<p style="margin:0 0 5px 0">Dado de ocorrência tem <b>viés de '
        'esforço amostral</b>: onde ninguém procura, nada aparece. A '
        'presença é confiável; a ausência, não. O pico de 2009 vem de uma '
        'campanha concentrada de registro do ICMBio, não de uma explosão '
        'populacional naquele ano.</p>'
        '<p style="margin:0">Por isso a variável mapeada é o <i>ano do '
        'primeiro registro</i>, robusta ao volume de amostragem: basta um '
        'registro para marcar a chegada. Os pontos alaranjados mostram os '
        'registros individuais, e o mapa auxiliar normaliza o total pela '
        'área de cada UF.</p>')

    for i, corpo in enumerate((col1, col2, col3)):
        texto(layout, html_base(corpo, 9),
              MARGEM + i * 133, 76, 125, 95, 0)

    linhas_tabela = [
        ("ocorrencia", "Ponto", milhar(est["n_oco"]),
         "id_ocorrencia, ano, mes, <b>decada</b>*, "
         "<b>base_registro</b>*, incerteza_m, cod_municipio, sigla_uf"),
        ("municipio", "Multipolígono", milhar(est["n_mun_total"]),
         "cod_municipio (código IBGE), nome_municipio, sigla_uf, "
         "nome_regiao, area_km2"),
        ("municipio_javali", "Multipolígono", str(est["n_mun"]),
         "n_registros, ano_primeiro, ano_ultimo, "
         "<b>decada_primeiro</b>*, registros_por_mil_km2"),
        ("uf", "Multipolígono", "27",
         "n_registros, densidade_10mil_km2, ano_primeiro, "
         "n_municipios_com_registro, pct_municipios_com_registro"),
        ("dominio_decada", "— (tabela)", str(est["n_dom_decada"]),
         "codigo, inicio, descricao — domínio das classes do mapa"),
        ("dominio_base_registro", "— (tabela)", str(est["n_dom_base"]),
         "codigo, descricao — tradução de basisOfRecord (Darwin Core)"),
    ]
    corpo_tabela = "".join(
        f'<tr>'
        f'<td style="padding:2px 10px 2px 0;'
        f'font-family:Courier New,monospace">{nome}</td>'
        f'<td style="padding:2px 10px 2px 0">{geom} · {n} feições</td>'
        f'<td style="padding:2px 0">{attrs}</td></tr>'
        for nome, geom, n, attrs in linhas_tabela)
    texto(layout, html_base(
        titulo_secao("5. A base de dados produzida") +
        '<p style="margin:0 0 5px 0">Um GeoPackage (OGC GeoPackage 1.3), '
        'todas as camadas em SIRGAS 2000 (EPSG:4674), pronto para abrir no '
        'QGIS ou carregar no PostGIS. Fluxo: '
        '<b>API do GBIF e do IBGE → limpeza → junção espacial '
        'ponto-em-polígono → agregação espacial → GeoPackage → QGIS</b>.</p>'
        '<table cellspacing="0" cellpadding="0" width="100%" '
        'style="font-size:8pt">'
        '<tr style="font-weight:bold;border-bottom:1px solid #d8d8d8">'
        '<td style="padding:0 10px 3px 0">Camada</td>'
        '<td style="padding:0 10px 3px 0">Geometria e tamanho</td>'
        '<td style="padding:0 0 3px 0">Principais atributos</td></tr>'
        f'{corpo_tabela}</table>'
        f'<p style="margin:5px 0 0 0;font-size:7.5pt;color:{TINTA_FRACA}">'
        '* atributo com domínio controlado, definido em tabela própria. '
        'A validação automática da base (geometria válida, domínios, chaves, '
        'contenção espacial ponto-em-polígono e coerência das agregações) '
        'está registrada em <i>docs/validacao.txt</i> no repositório.</p>',
        9), MARGEM, 176, 390, 70, 0)

    texto(layout, html_base(
        titulo_secao("6. Como reproduzir") +
        '<p style="margin:0 0 4px 0">Os scripts rodam com o '
        'interpretador que acompanha o QGIS (traz PyQGIS, GDAL e GeoPandas), '
        'na ordem abaixo; o último exporta este PDF:</p>'
        f'<p style="margin:0;font-family:Courier New,monospace;font-size:8pt;'
        f'color:{TINTA_FRACA};line-height:1.5">'
        '01_coleta_gbif.py &nbsp;→&nbsp; 02_coleta_ibge.py &nbsp;→&nbsp; '
        '03_preparo.py<br>'
        '04_valida.py &nbsp;→&nbsp; 05_grafico_serie.py &nbsp;→&nbsp; '
        '06_monta_projeto_qgis.py &nbsp;→&nbsp; 07_exporta_pdf.py</p>',
        9), MARGEM, 250, 190, 30, 0)

    texto(layout, html_base(
        titulo_secao("7. Licenças e atribuição") +
        '<p style="margin:0">Os registros do GBIF vêm de 14 conjuntos de '
        'dados com licença própria — 6 em CC BY 4.0 (entre eles o '
        'SISBio/ICMBio, maior fonte) e 8 em CC BY-NC 4.0. Como há '
        'conjuntos não comerciais na mistura, a base derivada é '
        'redistribuída em <b>CC BY-NC 4.0</b>, com a atribuição conjunto a '
        'conjunto registrada no repositório; as malhas são dados abertos do '
        'IBGE e os scripts, MIT.</p>', 9),
        MARGEM + 200, 250, 190, 30, 0)

    texto(layout, html_base(
        f'<p style="margin:0;font-size:8pt;color:{TINTA_FRACA}">'
        f'{DISCIPLINA} &nbsp;·&nbsp; {AUTORES} &nbsp;·&nbsp; {hoje}<br>'
        'Produção: QGIS 3.44 e Python (GeoPandas); processo reprodutível '
        'por script, do download ao PDF.</p>'), MARGEM, 282, 390, 10, 0)


def fonte_legenda(leg, componente, tamanho: float, negrito: bool = False):
    """Define a fonte de um componente da legenda (API nao obsoleta)."""
    fmt = QgsTextFormat()
    fonte = QFont("Arial")
    fonte.setBold(negrito)
    fmt.setFont(fonte)
    fmt.setSize(tamanho)
    fmt.setColor(QColor(TINTA))
    leg.rstyle(componente).setTextFormat(fmt)


def legenda(layout, mapa, mj, oco) -> QgsLayoutItemLegend:
    leg = QgsLayoutItemLegend(layout)
    leg.setLinkedMap(mapa)
    leg.setAutoUpdateModel(False)
    leg.setTitle("")
    layout.addLayoutItem(leg)

    raiz = leg.model().rootGroup()
    manter = {mj.id(): "Primeiro registro de javali no município",
              oco.id(): "Registro de ocorrência"}
    for no in list(raiz.findLayers()):
        if no.layerId() in manter:
            no.setName(manter[no.layerId()])
        else:
            raiz.removeChildNode(no)
    leg.model().refreshLayerLegend(raiz.findLayers()[0])

    fonte_legenda(leg, QgsLegendStyle.Subgroup, 8.5, negrito=True)
    fonte_legenda(leg, QgsLegendStyle.SymbolLabel, 8)
    leg.setSymbolHeight(4.0)
    leg.setSymbolWidth(7.0)
    return leg


def legenda_auxiliar(layout, mapa_aux, uf_aux) -> QgsLayoutItemLegend:
    leg = QgsLayoutItemLegend(layout)
    leg.setLinkedMap(mapa_aux)
    leg.setAutoUpdateModel(False)
    leg.setTitle("")
    layout.addLayoutItem(leg)
    raiz = leg.model().rootGroup()
    for no in list(raiz.findLayers()):
        if no.layerId() == uf_aux.id():
            no.setName("Registros por 10 mil km²")
        else:
            raiz.removeChildNode(no)
    fonte_legenda(leg, QgsLegendStyle.Subgroup, 8, negrito=True)
    fonte_legenda(leg, QgsLegendStyle.SymbolLabel, 7.5)
    leg.setSymbolHeight(3.2)
    leg.setSymbolWidth(6.0)
    leg.setColumnCount(2)
    return leg


def seta_norte(layout, x: float, y: float, pagina: int) -> None:
    """Insere a rosa dos ventos padrao do QGIS; se nao achar o SVG, desenha
    um indicador tipografico equivalente."""
    candidatos = []
    for pasta in QgsApplication.svgPaths():
        candidatos += list(Path(pasta).glob("**/NorthArrow_02.svg"))
        candidatos += list(Path(pasta).glob("**/NorthArrow_0*.svg"))
    if candidatos:
        img = QgsLayoutItemPicture(layout)
        img.setPicturePath(str(candidatos[0]))
        img.setSvgFillColor(QColor(TINTA_FRACA))
        layout.addLayoutItem(img)
        img.attemptResize(QgsLayoutSize(11, 14, MM))
        img.attemptMove(QgsLayoutPoint(x, y, MM), page=pagina)
    else:
        texto(layout, html_base(
            f'<p style="margin:0;text-align:center;color:{TINTA_FRACA};'
            f'font-size:14pt">▲<br><span style="font-size:9pt">N</span></p>'),
            x, y, 12, 18, pagina)


def pagina_mapa(layout, projeto, camadas, est: dict, hoje: str) -> None:
    """Pagina 2: o mapa tematico."""
    mun, mj, oco, uf, uf_aux = camadas
    crs_mapa = QgsCoordinateReferenceSystem("EPSG:5880")  # policonica

    texto(layout, html_base(
        f'<p style="margin:0;font-size:19pt;font-weight:bold">'
        f'Até onde chegou o javali</p>'
        f'<p style="margin:2px 0 0 0;font-size:10pt;color:{TINTA_FRACA}">'
        f'Ano do primeiro registro de <i>Sus scrofa</i> por município e '
        f'ocorrências individuais, {est["ano_min"]}–{est["ano_max"]}</p>'),
        MARGEM, 12, 250, 20, 1)

    mapa = QgsLayoutItemMap(layout)
    mapa.setCrs(crs_mapa)
    layout.addLayoutItem(mapa)
    mapa.attemptResize(QgsLayoutSize(248, 250, MM))
    mapa.attemptMove(QgsLayoutPoint(MARGEM, 32, MM), page=1)
    mapa.setLayers([uf, oco, mj, mun])
    mapa.setBackgroundColor(QColor("#ffffff"))
    mapa.setFrameEnabled(False)
    mapa.zoomToExtent(extensao_brasil(uf, crs_mapa))

    seta_norte(layout, 246, 38, 1)

    escala = QgsLayoutItemScaleBar(layout)
    escala.setStyle("Single Box")
    escala.setLinkedMap(mapa)
    escala.setUnits(QgsUnitTypes.DistanceKilometers)
    escala.setUnitLabel("km")
    escala.setUnitsPerSegment(500)
    escala.setNumberOfSegments(2)
    escala.setNumberOfSegmentsLeft(0)
    escala.setHeight(1.6)
    formato_escala = QgsTextFormat()
    formato_escala.setFont(QFont("Arial"))
    formato_escala.setSize(7)
    formato_escala.setColor(QColor(TINTA_FRACA))
    escala.setTextFormat(formato_escala)
    layout.addLayoutItem(escala)
    escala.attemptMove(QgsLayoutPoint(22, 262, MM), page=1)

    # ------------------------------------------------ coluna da direita
    dir_x, dir_w = 272.0, 133.0
    texto(layout, html_base(
        f'<p style="margin:0;font-size:9.5pt;font-weight:bold">'
        f'Onde a pressão é maior</p>'
        f'<p style="margin:1px 0 0 0;font-size:8pt;color:{TINTA_FRACA}">'
        f'Registros por 10 mil km², por UF — corrige o tamanho do estado'
        f'</p>'), dir_x, 32, dir_w, 14, 1)

    mapa_aux = QgsLayoutItemMap(layout)
    mapa_aux.setCrs(crs_mapa)
    layout.addLayoutItem(mapa_aux)
    mapa_aux.attemptResize(QgsLayoutSize(dir_w, 86, MM))
    mapa_aux.attemptMove(QgsLayoutPoint(dir_x, 42, MM), page=1)
    mapa_aux.setLayers([uf_aux])
    mapa_aux.setBackgroundColor(QColor("#ffffff"))
    mapa_aux.setFrameEnabled(False)
    mapa_aux.zoomToExtent(extensao_brasil(uf, crs_mapa, folga=0.01))

    leg_aux = legenda_auxiliar(layout, mapa_aux, uf_aux)
    leg_aux.attemptResize(QgsLayoutSize(dir_w, 42, MM))
    leg_aux.attemptMove(QgsLayoutPoint(dir_x, 130, MM), page=1)

    texto(layout, html_base(
        f'<p style="margin:0;font-size:9.5pt;font-weight:bold">'
        f'Legenda do mapa principal</p>'),
        dir_x, 176, dir_w, 6, 1)
    leg = legenda(layout, mapa, mj, oco)
    leg.attemptResize(QgsLayoutSize(dir_w, 36, MM))
    leg.attemptMove(QgsLayoutPoint(dir_x, 183, MM), page=1)

    grafico = QgsLayoutItemPicture(layout)
    grafico.setPicturePath(str(GRAFICO))
    grafico.setResizeMode(QgsLayoutItemPicture.ResizeMode.ZoomResizeFrame)
    layout.addLayoutItem(grafico)
    grafico.attemptResize(QgsLayoutSize(dir_w, 40, MM))
    grafico.attemptMove(QgsLayoutPoint(dir_x, 221, MM), page=1)

    texto(layout, html_base(
        f'<p style="margin:0;font-size:7.5pt;color:{TINTA_FRACA};'
        f'line-height:1.35">'
        f'<b>Fontes:</b> ocorrências de <i>Sus scrofa</i> no GBIF '
        f'(14 conjuntos; SISBio/ICMBio e iNaturalist respondem por 97%), '
        f'consultadas em {hoje}; malha municipal e estadual do IBGE '
        f'(malhas v3, SIRGAS 2000).<br>'
        f'<b>Projeção:</b> Policônica do Brasil (EPSG:5880); dados em '
        f'SIRGAS 2000 (EPSG:4674).<br>'
        f'<b>Elaboração:</b> {AUTORES} — {DISCIPLINA}. '
        f'QGIS 3.44 e Python; processo reprodutível por script.</p>'),
        dir_x, 262, dir_w, 30, 1)


def main() -> int:
    if not GPKG.exists():
        sys.exit(f"{GPKG} nao existe; rode antes scripts/03_preparo.py")
    if not GRAFICO.exists():
        sys.exit(f"{GRAFICO} nao existe; rode antes "
                 f"scripts/05_grafico_serie.py")

    app = inicia()
    try:
        projeto = QgsProject.instance()
        projeto.clear()
        projeto.setTitle("Mapa temático — invasão do javali no Brasil")
        projeto.setCrs(QgsCoordinateReferenceSystem("EPSG:4674"))

        mun = camada("municipio", "Municípios (contexto)")
        mj = camada("municipio_javali", "Município com registro de javali")
        oco = camada("ocorrencia", "Ocorrências de javali")
        uf = camada("uf", "Unidades da federação")
        uf_aux = camada("uf", "Densidade de registros por UF")

        simboliza(mun, mj, oco, uf)
        simboliza_auxiliar(uf_aux)
        for lyr in (mun, uf_aux, mj, oco, uf):
            projeto.addMapLayer(lyr)

        est = estatisticas(oco, mj, uf, mun)
        hoje = datetime.now().strftime("%d/%m/%Y")

        layout = QgsPrintLayout(projeto)
        layout.initializeDefaults()
        layout.setName("Mapa tematico - javali")
        colecao = layout.pageCollection()
        colecao.page(0).setPageSize(
            "A3", QgsLayoutItemPage.Orientation.Landscape)
        segunda = QgsLayoutItemPage(layout)
        segunda.setPageSize("A3", QgsLayoutItemPage.Orientation.Landscape)
        colecao.addPage(segunda)

        pagina_texto(layout, est, hoje)
        pagina_mapa(layout, projeto, (mun, mj, oco, uf, uf_aux), est, hoje)
        projeto.layoutManager().addLayout(layout)

        PROJETO.parent.mkdir(parents=True, exist_ok=True)
        if not projeto.write(str(PROJETO)):
            sys.exit("falha ao gravar o projeto")
        print(f"gravado {PROJETO.relative_to(RAIZ)}")
        print(f"  {len(projeto.mapLayers())} camadas, layout "
              f"{colecao.pageCount()} paginas A3 paisagem")

        # previa em PNG, para conferencia visual rapida
        exportador = QgsLayoutExporter(layout)
        opcoes = QgsLayoutExporter.ImageExportSettings()
        opcoes.dpi = 110
        PREVIA.parent.mkdir(parents=True, exist_ok=True)
        # o driver PNG do GDAL nao sobrescreve arquivo aberto em modo update
        for antigo in PREVIA.parent.glob(PREVIA.name + "*.png"):
            antigo.unlink()
        # o GDAL reclama ("PNG driver does not support update access") ao
        # reabrir o PNG que acabou de escrever; a imagem sai correta, entao a
        # mensagem e silenciada para nao poluir o log do pipeline
        gdal.PushErrorHandler("CPLQuietErrorHandler")
        try:
            exportador.exportToImage(str(PREVIA) + ".png", opcoes)
        finally:
            gdal.PopErrorHandler()
        print(f"previa: docs/{PREVIA.name}*.png")
        return 0
    finally:
        encerra(app)


if __name__ == "__main__":
    sys.exit(main())
