/* CSI803 - Banco de Dados Geograficos (UFOP/DECSI)
   Mapa tematico interativo da invasao do javali.

   Le META, MUNICIPIOS, UFS e OCORRENCIAS de dados/dados.js (gerado por
   scripts/08_exporta_web.py). As cores e as classes vem de META, de modo que
   a legenda daqui e a do PDF nao possam divergir.

   Funciona sem servidor: basta abrir index.html no navegador. O mapa de fundo
   e a propria malha de UFs, desenhada em cinza; nao ha dependencia de
   servidor de tiles, entao o visualizador tambem funciona offline. */
"use strict";

const CORES = {};
META.decadas.forEach((d) => { CORES[d.codigo] = d.cor; });

const estado = {
  decadas: new Set(META.decadas.map((d) => d.codigo)),
  ano: META.ano_max,
};

/* ---------------------------------------------------------- utilidades */
function linha(rotulo, valor) {
  return (
    '<tr><td class="rotulo">' + rotulo + "</td><td>" + valor + "</td></tr>"
  );
}

function formata(n) {
  return Number(n).toLocaleString("pt-BR", { maximumFractionDigits: 0 });
}

/* numero com casas decimais fixas, em formato brasileiro (virgula decimal) */
function decimal(n, casas) {
  return Number(n).toLocaleString("pt-BR", {
    minimumFractionDigits: casas,
    maximumFractionDigits: casas,
  });
}

const TRADUCAO = {
  HUMAN_OBSERVATION: "observação humana",
  MACHINE_OBSERVATION: "observação automática",
  PRESERVED_SPECIMEN: "espécime em coleção",
  LIVING_SPECIMEN: "espécime vivo",
  MATERIAL_SAMPLE: "amostra de material",
  OCCURRENCE: "ocorrência",
};
function traduz(codigo) {
  return TRADUCAO[codigo] || codigo;
}

/* ------------------------------------------------------------------ mapa */
const mapa = L.map("mapa", {
  center: [-15.0, -54.0],
  zoom: 4,
  minZoom: 3,
  maxZoom: 11,
  zoomControl: true,
  attributionControl: false,
});

L.control
  .attribution({ prefix: false })
  .addAttribution(
    'Dados: <a href="https://www.gbif.org/">GBIF</a> e ' +
      '<a href="https://www.ibge.gov.br/">IBGE</a> · CSI803/UFOP'
  )
  .addTo(mapa);

/* fundo: UFs em cinza, so contorno e preenchimento neutro */
const fundo = L.geoJSON(UFS, {
  style: () => ({
    color: "#b9b9b9",
    weight: 0.8,
    fillColor: "#f4f4f4",
    fillOpacity: 1,
  }),
  interactive: false,
}).addTo(mapa);

/* --------------------------------------------------- municipios (coropletico) */
function estiloMunicipio(feicao) {
  const p = feicao.properties;
  const visivel = estado.decadas.has(p.decada_primeiro)
    && p.ano_primeiro <= estado.ano;
  return {
    color: "#ffffff",
    weight: 0.4,
    fillColor: CORES[p.decada_primeiro] || "#cccccc",
    fillOpacity: visivel ? 0.95 : 0,
    opacity: visivel ? 1 : 0,
  };
}

function popupMunicipio(p) {
  return (
    '<div class="popup"><h3>' +
    p.nome_municipio +
    " — " +
    p.sigla_uf +
    "</h3><table>" +
    linha("primeiro registro", p.ano_primeiro) +
    linha("último registro", p.ano_ultimo) +
    linha("registros", p.n_registros) +
    linha("área", formata(p.area_km2) + " km²") +
    linha("registros/mil km²", decimal(p.registros_por_mil_km2, 2)) +
    "</table></div>"
  );
}

const municipios = L.geoJSON(MUNICIPIOS, {
  style: estiloMunicipio,
  onEachFeature: (f, camada) => {
    camada.bindPopup(popupMunicipio(f.properties));
    camada.on("mouseover", () => camada.setStyle({ weight: 1.6, color: "#191919" }));
    camada.on("mouseout", () => municipios.resetStyle(camada));
  },
}).addTo(mapa);

/* ------------------------------------------------------ densidade por UF */
function corDensidade(valor) {
  for (const classe of META.classes_densidade) {
    if (valor <= classe.ate) return classe.cor;
  }
  return META.classes_densidade[META.classes_densidade.length - 1].cor;
}

const densidade = L.geoJSON(UFS, {
  style: (f) => ({
    color: "#ffffff",
    weight: 1,
    fillColor: corDensidade(f.properties.densidade_10mil_km2),
    fillOpacity: 0.95,
  }),
  onEachFeature: (f, camada) => {
    const p = f.properties;
    camada.bindPopup(
      '<div class="popup"><h3>' +
        p.nome_uf +
        "</h3><table>" +
        linha("registros", p.n_registros) +
        linha("por 10 mil km²", decimal(p.densidade_10mil_km2, 1)) +
        linha("primeiro registro", p.ano_primeiro || "—") +
        linha(
          "municípios com registro",
          p.n_municipios_com_registro +
            " de " +
            p.n_municipios +
            " (" +
            decimal(p.pct_municipios_com_registro, 1) +
            "%)"
        ) +
        "</table></div>"
    );
  },
});

/* ------------------------------------------------------------- pontos */
const pontos = L.geoJSON(OCORRENCIAS, {
  pointToLayer: (f, latlng) =>
    L.circleMarker(latlng, {
      radius: 3.2,
      color: "#ffffff",
      weight: 0.8,
      fillColor: META.cor_ponto,
      fillOpacity: 0.85,
    }),
  filter: (f) => f.properties.ano <= estado.ano,
  onEachFeature: (f, camada) => {
    const p = f.properties;
    camada.bindPopup(
      '<div class="popup"><h3>' +
        p.nome_municipio +
        " — " +
        p.sigla_uf +
        "</h3><table>" +
        linha("ano", p.ano) +
        linha("tipo de registro", traduz(p.base_registro)) +
        linha("instituição", p.instituicao || "—") +
        linha("id GBIF", p.id_ocorrencia) +
        "</table></div>"
    );
  },
}).addTo(mapa);

/* ------------------------------------------------------------ interface */
function montaCabecalho() {
  document.getElementById("subtitulo").textContent = META.subtitulo;
  document.getElementById("fonte").textContent = META.fonte;
  const itens = [
    [formata(META.n_ocorrencias), "registros"],
    [formata(META.n_municipios), "municípios"],
    [META.n_ufs_com_registro, "UFs"],
  ];
  document.getElementById("numeros").innerHTML = itens
    .map(
      ([v, r]) =>
        '<div><div class="valor">' +
        v +
        '</div><div class="rotulo">' +
        r +
        "</div></div>"
    )
    .join("");
}

function montaLegendas() {
  const lista = document.getElementById("legenda-decadas");
  lista.innerHTML =
    META.decadas
      .map(
        (d) =>
          '<li class="clicavel" data-decada="' +
          d.codigo +
          '"><span class="amostra" style="background:' +
          d.cor +
          '"></span>' +
          d.rotulo +
          '<span class="quantos">' +
          d.n_municipios +
          "</span></li>"
      )
      .join("") +
    '<li><span class="amostra ponto" style="background:' +
    META.cor_ponto +
    '"></span>registro de ocorrência</li>';

  lista.querySelectorAll("[data-decada]").forEach((item) => {
    item.addEventListener("click", () => {
      const codigo = item.dataset.decada;
      if (estado.decadas.has(codigo)) estado.decadas.delete(codigo);
      else estado.decadas.add(codigo);
      item.classList.toggle("apagada", !estado.decadas.has(codigo));
      atualiza();
    });
  });

  document.getElementById("legenda-densidade").innerHTML =
    META.classes_densidade
      .map(
        (c) =>
          '<li><span class="amostra" style="background:' +
          c.cor +
          '"></span>' +
          c.rotulo +
          "</li>"
      )
      .join("");
}

function montaControles() {
  const faixa = document.getElementById("ano");
  faixa.min = META.ano_min;
  faixa.max = META.ano_max;
  faixa.value = META.ano_max;
  document.getElementById("ano-min").textContent = META.ano_min;
  document.getElementById("ano-max").textContent = META.ano_max;
  faixa.addEventListener("input", () => {
    estado.ano = Number(faixa.value);
    atualiza();
  });

  liga("cb-municipios", municipios);
  liga("cb-pontos", pontos);
  const cbDensidade = document.getElementById("cb-densidade");
  cbDensidade.addEventListener("change", () => {
    document.getElementById("bloco-densidade").hidden = !cbDensidade.checked;
    if (cbDensidade.checked) {
      densidade.addTo(mapa);
      densidade.bringToBack();
      fundo.bringToBack();
    } else {
      mapa.removeLayer(densidade);
    }
  });
}

function liga(idCaixa, camada) {
  document.getElementById(idCaixa).addEventListener("change", (e) => {
    if (e.target.checked) camada.addTo(mapa);
    else mapa.removeLayer(camada);
  });
}

function atualiza() {
  document.getElementById("rotulo-ano").textContent = estado.ano;
  municipios.setStyle(estiloMunicipio);

  let visiveis = 0;
  pontos.eachLayer((camada) => {
    const p = camada.feature.properties;
    const mostrar = p.ano <= estado.ano;
    camada.setStyle({
      opacity: mostrar ? 1 : 0,
      fillOpacity: mostrar ? 0.85 : 0,
    });
    if (mostrar) visiveis += 1;
  });

  const municipiosVisiveis = MUNICIPIOS.features.filter(
    (f) =>
      estado.decadas.has(f.properties.decada_primeiro) &&
      f.properties.ano_primeiro <= estado.ano
  ).length;

  // as duas contagens sao independentes: os pontos respondem a linha do
  // tempo; os municipios, a linha do tempo e as classes de decada ligadas
  document.getElementById("contagem").innerHTML =
    "<strong>" +
    formata(visiveis) +
    "</strong> ocorrências até " +
    estado.ano +
    " · <strong>" +
    formata(municipiosVisiveis) +
    "</strong> municípios visíveis.";
}

montaCabecalho();
montaLegendas();
montaControles();
atualiza();
mapa.fitBounds(fundo.getBounds(), { padding: [10, 10] });
