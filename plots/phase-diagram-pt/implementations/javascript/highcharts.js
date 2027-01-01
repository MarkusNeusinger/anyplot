// anyplot.ai
// phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (K)"; // role: temperature
const PRESSURE = "Pressure (Pa)"; // role: pressure
const BOUNDARY = "Phase boundary"; // role: phase_boundary

// Data: water's P-T phase boundaries, replace this block with your own records
// (one object per point along a boundary curve). The triple point is the point
// every curve shares; the critical point is the hottest point of the liquid-gas curve.
const R = 8.314; // gas constant, J/(mol*K)
const TRIPLE_T = 273.16; // K
const TRIPLE_P = 611.73; // Pa
const CRITICAL_T = 647.1; // K
const CRITICAL_P = 22.064e6; // Pa
const ICE_III_T = 251.165; // K, ice Ih/III/liquid triple point (end of the fusion curve)
const ICE_III_P = 209.9e6; // Pa
const L_SUB = 51100; // J/mol, latent heat of sublimation for ice
const SUB_T_MIN = 210; // K
// Liquid-gas: Clausius-Clapeyron, latent heat calibrated so the curve passes
// through the triple point and the critical point.
const L_VAP = (-R * Math.log(CRITICAL_P / TRIPLE_P)) / (1 / CRITICAL_T - 1 / TRIPLE_T);
const FUSION_POINTS = 60;
const VAPORIZATION_POINTS = 80;
const SUBLIMATION_POINTS = 70;
// Solid-liquid: water's anomalous negative slope (melting point drops as pressure rises),
// linear in temperature between the triple point and the ice Ih/III/liquid point.
const FUSION_SLOPE = (ICE_III_P - TRIPLE_P) / (ICE_III_T / TRIPLE_T - 1);
const fusion = Array.from({ length: FUSION_POINTS + 1 }, (_, i) => {
  const temperature = TRIPLE_T + (i / FUSION_POINTS) * (ICE_III_T - TRIPLE_T);
  return {
    [BOUNDARY]: "Solid-Liquid boundary",
    [TEMPERATURE]: temperature,
    [PRESSURE]: TRIPLE_P + FUSION_SLOPE * (temperature / TRIPLE_T - 1),
  };
});
const vaporization = Array.from({ length: VAPORIZATION_POINTS + 1 }, (_, i) => {
  const temperature = TRIPLE_T + (i / VAPORIZATION_POINTS) * (CRITICAL_T - TRIPLE_T);
  return {
    [BOUNDARY]: "Liquid-Gas boundary",
    [TEMPERATURE]: temperature,
    [PRESSURE]: TRIPLE_P * Math.exp((-L_VAP / R) * (1 / temperature - 1 / TRIPLE_T)),
  };
});
// Solid-gas: Clausius-Clapeyron anchored at the triple point.
const sublimation = Array.from({ length: SUBLIMATION_POINTS + 1 }, (_, i) => {
  const temperature = i === SUBLIMATION_POINTS ? TRIPLE_T : SUB_T_MIN + (i / SUBLIMATION_POINTS) * (TRIPLE_T - SUB_T_MIN);
  return {
    [BOUNDARY]: "Solid-Gas boundary",
    [TEMPERATURE]: temperature,
    [PRESSURE]: TRIPLE_P * Math.exp((-L_SUB / R) * (1 / temperature - 1 / TRIPLE_T)),
  };
});
const data = [...fusion, ...vaporization, ...sublimation];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[TEMPERATURE] != null && d[PRESSURE] != null);
const boundaries = [...new Set(rows.map((d) => d[BOUNDARY]))];
const temperatures = rows.map((d) => d[TEMPERATURE]);
const pressures = rows.map((d) => d[PRESSURE]);
const minT = Math.min(...temperatures);
const minP = Math.min(...pressures);
const maxP = Math.max(...pressures);

// Critical point: the hottest point of all curves. Triple point: the point every curve shares.
const critical = rows.reduce((a, b) => (b[TEMPERATURE] > a[TEMPERATURE] ? b : a));
const pointKey = (d) => `${d[TEMPERATURE].toFixed(3)}|${d[PRESSURE].toFixed(3)}`;
const shared = boundaries
  .map((b) => new Set(rows.filter((d) => d[BOUNDARY] === b).map(pointKey)))
  .reduce((a, b) => new Set([...a].filter((k) => b.has(k))));
const triple = rows.find((d) => shared.has(pointKey(d)));
const tempSpan = critical[TEMPERATURE] - minT;

const referencePoints = [
  triple && { x: triple[TEMPERATURE], y: triple[PRESSURE], name: "Triple Point", dataLabels: { align: "left", x: 12, y: 16 } },
  { x: critical[TEMPERATURE], y: critical[PRESSURE], name: "Critical Point", dataLabels: { align: "right", x: -12, y: -10 } },
].filter(Boolean);

// Phase region labels: literal chart text, placed from the reference points
const regionLabels = triple
  ? [
      { x: minT + 0.25 * (triple[TEMPERATURE] - minT), y: Math.sqrt(triple[PRESSURE] * maxP) / 2, text: "Solid" },
      { x: triple[TEMPERATURE] + 0.12 * (critical[TEMPERATURE] - triple[TEMPERATURE]), y: critical[PRESSURE] / 20, text: "Liquid" },
      { x: triple[TEMPERATURE] + 0.39 * (critical[TEMPERATURE] - triple[TEMPERATURE]), y: triple[PRESSURE] * 1.6, text: "Gas" },
      { x: critical[TEMPERATURE] * 1.074, y: critical[PRESSURE] * 1.36, text: "Supercritical Fluid" },
    ]
  : [];

const subtitle =
  triple &&
  `Triple point ${triple[TEMPERATURE].toFixed(2)} K / ${triple[PRESSURE].toFixed(2)} Pa · ` +
    `Critical point ${critical[TEMPERATURE].toFixed(1)} K / ${(critical[PRESSURE] / 1e6).toFixed(3)} MPa`;

// Title: fontsize scales down when the string runs past the 67-char baseline
const TITLE = "Water Phase Diagram · phase-diagram-pt · javascript · highcharts · anyplot.ai";
const TITLE_DEFAULT_PX = 22;
const titleFontSize = Math.max(14, Math.round(TITLE_DEFAULT_PX * Math.min(1, 67 / TITLE.length)));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      // Soft background tint for the Supercritical Fluid corner (T > critical T
      // AND P > critical P): the one region whose boundary is a straight
      // rectangle rather than a curve, so a flat shade stays physically honest.
      render() {
        if (this.supercriticalShade) return;
        const left = this.xAxis[0].toPixels(critical[TEMPERATURE], false);
        const right = this.plotLeft + this.plotWidth;
        const plotAreaTop = this.plotTop;
        const criticalPTop = this.yAxis[0].toPixels(critical[PRESSURE], false);
        if (right > left && criticalPTop > plotAreaTop) {
          this.supercriticalShade = this.renderer
            .rect(left, plotAreaTop, right - left, criticalPTop - plotAreaTop)
            .attr({ fill: Highcharts.color(t.ink).setOpacity(0.08).get(), zIndex: -1 })
            .add();
        }
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: `${titleFontSize}px`, fontWeight: "600" },
  },
  subtitle: {
    text: subtitle,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: TEMPERATURE, style: { color: t.inkSoft, fontSize: "16px" } },
    min: minT - 0.05 * tempSpan,
    max: critical[TEMPERATURE] + 0.17 * tempSpan,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    type: "logarithmic",
    title: { text: PRESSURE, style: { color: t.inkSoft, fontSize: "16px" } },
    min: minP / 7,
    max: maxP * 2.4,
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: '<span style="font-size: 12px">{series.name}</span><br/>',
    pointFormat: `${TEMPERATURE}: <b>{point.x:,.2f}</b><br/>${PRESSURE}: <b>{point.y:,.2f}</b>`,
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [
    ...boundaries.map((b, i) => ({
      name: b,
      type: "line",
      data: rows.filter((d) => d[BOUNDARY] === b).map((d) => [d[TEMPERATURE], d[PRESSURE]]),
      color: t.palette[i],
      lineWidth: 3,
      cropThreshold: Infinity,
      marker: { enabled: false },
      zIndex: 3,
    })),
    {
      name: "Phase regions",
      type: "scatter",
      data: regionLabels.map((r) => ({ x: r.x, y: r.y, name: r.text })),
      color: t.inkSoft,
      showInLegend: false,
      marker: { enabled: false },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        style: { color: t.inkSoft, fontSize: "18px", fontStyle: "italic", textOutline: "none" },
      },
      tooltip: { headerFormat: "", pointFormat: "<b>{point.name}</b> region" },
      zIndex: 1,
    },
    {
      name: "Reference points",
      type: "scatter",
      data: referencePoints,
      color: t.ink,
      showInLegend: false,
      marker: { enabled: true, symbol: "diamond", radius: 7, lineWidth: 1.5, lineColor: t.pageBg },
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        format: "{point.name}",
        style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
      },
      tooltip: {
        headerFormat: "",
        pointFormat: `<b>{point.name}</b><br/>${TEMPERATURE}: <b>{point.x:,.2f}</b><br/>${PRESSURE}: <b>{point.y:,.2f}</b>`,
      },
      zIndex: 4,
    },
  ],
});
