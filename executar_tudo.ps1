# CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
# Exercicio de mapa tematico - executa o pipeline inteiro, do download ao PDF.
#
# Uso:
#   powershell -ExecutionPolicy Bypass -File executar_tudo.ps1
#   powershell -ExecutionPolicy Bypass -File executar_tudo.ps1 -Refazer
#
# -Refazer rebaixa os dados brutos (por padrao, o que ja esta em disco e
# reaproveitado; o GBIF e sempre consultado de novo, porque e a fonte que muda).
#
# Pre-requisito: QGIS 3.x LTR instalado. O interpretador do QGIS ja traz
# PyQGIS, GDAL, GeoPandas, pandas e matplotlib - nao e preciso instalar nada.

param(
    [switch]$Refazer
)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

# Procura o python-qgis-ltr.bat de qualquer versao instalada
$candidatos = @(
    "C:\Program Files\QGIS 3.44.15\bin\python-qgis-ltr.bat"
) + (Get-ChildItem "C:\Program Files" -Filter "QGIS 3.*" -Directory -ErrorAction SilentlyContinue |
     ForEach-Object {
         @("$($_.FullName)\bin\python-qgis-ltr.bat",
           "$($_.FullName)\bin\python-qgis.bat")
     })

$py = $candidatos | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $py) {
    throw "python-qgis-ltr.bat nao encontrado. Instale o QGIS 3.x ou ajuste o caminho neste script."
}
Write-Host "Interpretador: $py" -ForegroundColor Cyan

function Invoke-Etapa {
    param([string]$Script, [string]$Descricao, [string[]]$Argumentos = @())
    Write-Host ""
    Write-Host ("=" * 72)
    Write-Host "  $Script - $Descricao" -ForegroundColor Cyan
    Write-Host ("=" * 72)
    & $py "scripts\$Script" @Argumentos
    if ($LASTEXITCODE -ne 0) {
        throw "$Script terminou com codigo $LASTEXITCODE"
    }
}

$inicio = Get-Date

Invoke-Etapa "01_coleta_gbif.py"        "ocorrencias de Sus scrofa no GBIF"
if ($Refazer) {
    Invoke-Etapa "02_coleta_ibge.py"    "malhas e nomes do IBGE" @("--refaz")
} else {
    Invoke-Etapa "02_coleta_ibge.py"    "malhas e nomes do IBGE"
}
Invoke-Etapa "03_preparo.py"            "limpeza, cruzamento espacial e GeoPackage"
Invoke-Etapa "04_valida.py"             "validacao da base"
Invoke-Etapa "05_grafico_serie.py"      "grafico de apoio"
Invoke-Etapa "06_monta_projeto_qgis.py" "projeto e layout do QGIS"
Invoke-Etapa "07_exporta_pdf.py"        "PDF de entrega"
Invoke-Etapa "08_exporta_web.py"        "dados do mapa interativo"
Invoke-Etapa "09_gera_diagramas.py"     "diagramas OMT-G"

$duracao = (Get-Date) - $inicio
Write-Host ""
Write-Host ("=" * 72) -ForegroundColor Green
Write-Host ("  Pipeline concluido em {0:mm}min{0:ss}s" -f $duracao) -ForegroundColor Green
Write-Host "  Entrega:   entrega\mapa-tematico-javali.pdf"
Write-Host "  Projeto:   qgis\mapa_javali.qgz"
Write-Host "  Mapa web:  web\index.html"
Write-Host ("=" * 72) -ForegroundColor Green
