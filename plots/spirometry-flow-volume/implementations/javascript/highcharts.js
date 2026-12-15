// anyplot.ai
// spirometry-flow-volume: Spirometry Flow-Volume Loop
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const dark = window.ANYPLOT_THEME === "dark";

// Theme-adaptive chrome (Imprint palette + tokens)
const BRAND = t.palette[0]; // #009E73 — measured loop, ALWAYS first series
const INK = t.ink;
const INK_SOFT = t.inkSoft;
const RULE = t.grid;
const ELEVATED_BG = t.elevatedBg;
const MUTED = dark ? "#A8A79F" : "#6B6A63"; // predicted-normal reference overlay

// Constants
const FEV1_SHARE = 0.8125; // FEV1 as a share of FVC; the loop has no time axis to read it from

// Columns: set these to your data's column names
const VOLUME = "Volume (L)"; // role: volume
const FLOW_EXP = "Expiratory flow (L/s)"; // role: flow_expiratory
const FLOW_INSP = "Inspiratory flow (L/s)"; // role: flow_inspiratory
const VOLUME_PRED = "Predicted volume (L)"; // role: volume_predicted
const FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"; // role: flow_predicted_expiratory
const FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"; // role: flow_predicted_inspiratory

// Data: a healthy adult forced manoeuvre and its predicted normal, one row per
// volume step. Both limbs are ascending in volume and share their endpoints
// (0,0) and (FVC,0), which closes the loop.
const data = (() => {
  const round = (v, d) => Math.round(v * 10 ** d) / 10 ** d;
  const expiratory = (fvc, pef, vpef, v) => {
    if (v <= vpef) {
      const r = v / vpef; // steep ease-out rise to Peak Expiratory Flow
      return pef * (1 - (1 - r) * (1 - r));
    }
    const r = Math.max((fvc - v) / (fvc - vpef), 0); // slightly convex decline
    return pef * Math.pow(r, 0.85);
  };
  const inspiratory = (fvc, pif, v) => {
    const x = (v - fvc / 2) / (fvc / 2); // -1..1 -> symmetric semicircle
    return -pif * Math.sqrt(Math.max(0, 1 - x * x));
  };
  const meas = { fvc: 4.8, pef: 9.4, vpef: 0.45, pif: 7.5 };
  const pred = { fvc: 5.1, pef: 10.2, vpef: 0.5, pif: 8.0 };
  const n = 120;
  const rows = [];
  for (let i = 0; i <= n; i++) {
    const v = (meas.fvc * i) / n;
    const vp = (pred.fvc * i) / n;
    rows.push({
      [VOLUME]: round(v, 3),
      [FLOW_EXP]: round(expiratory(meas.fvc, meas.pef, meas.vpef, v), 3),
      [FLOW_INSP]: round(inspiratory(meas.fvc, meas.pif, v), 3),
      [VOLUME_PRED]: round(vp, 3),
      [FLOW_PRED_EXP]: round(expiratory(pred.fvc, pred.pef, pred.vpef, vp), 3),
      [FLOW_PRED_INSP]: round(inspiratory(pred.fvc, pred.pif, vp), 3),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const pairs = (x, y) => data.filter((d) => d[x] != null && d[y] != null).map((d) => [d[x], d[y]]);
const col = (c) => data.map((d) => d[c]).filter((v) => v != null);
const measExp = pairs(VOLUME, FLOW_EXP);
const measInsp = pairs(VOLUME, FLOW_INSP);
const predExp = pairs(VOLUME_PRED, FLOW_PRED_EXP);
const predInsp = pairs(VOLUME_PRED, FLOW_PRED_INSP);

const fvc = Math.max(...col(VOLUME));
const pefPoint = measExp.reduce((best, p) => (p[1] > best[1] ? p : best), measExp[0]);
const fev1 = fvc * FEV1_SHARE;
const ratio = Math.round((fev1 / fvc) * 100);
const xMax = Math.max(...col(VOLUME_PRED)) * 1.06;
const yMax = Math.ceil(Math.max(...col(FLOW_PRED_EXP)));
const yMin = Math.floor(Math.min(...col(FLOW_PRED_INSP))) - 1;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacingRight: 28,
    events: {
      // Clinical-values callout box (core SVGRenderer — no annotations module).
      load: function () {
        const chart = this;
        const lines = [
          `FEV₁  =  ${fev1.toFixed(1)} L`,
          `FVC   =  ${fvc.toFixed(1)} L`,
          `PEF   =  ${pefPoint[1].toFixed(1)} L/s`,
          `FEV₁/FVC  =  ${ratio} %`,
        ];
        const box = chart.renderer
          .label(lines.join("<br/>"), 0, 0, "rect")
          .css({ color: INK, fontSize: "15px", lineHeight: "20px" })
          .attr({
            fill: ELEVATED_BG,
            stroke: INK_SOFT,
            "stroke-width": 1,
            padding: 14,
            r: 6,
            zIndex: 7,
          })
          .add();
        const bb = box.getBBox();
        box.attr({
          x: chart.plotLeft + chart.plotWidth - bb.width - 22,
          y: chart.plotTop + 18,
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "spirometry-flow-volume · javascript · highcharts · anyplot.ai",
    style: { color: INK, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Forced expiratory & inspiratory flow versus lung volume — measured vs predicted normal",
    style: { color: INK_SOFT, fontSize: "14px" },
  },
  xAxis: {
    title: { text: VOLUME, style: { color: INK_SOFT, fontSize: "16px" } },
    min: 0,
    max: xMax,
    tickInterval: 1,
    startOnTick: false,
    endOnTick: false,
    lineColor: INK_SOFT,
    tickColor: INK_SOFT,
    gridLineColor: RULE,
    gridLineWidth: 1,
    labels: { style: { color: INK_SOFT, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Flow (L/s)", style: { color: INK_SOFT, fontSize: "16px" } },
    min: yMin,
    max: yMax,
    tickInterval: 2,
    startOnTick: false,
    endOnTick: false,
    lineColor: INK_SOFT,
    gridLineColor: RULE,
    gridLineWidth: 1,
    labels: { style: { color: INK_SOFT, fontSize: "14px" } },
    plotLines: [
      {
        value: 0,
        color: INK_SOFT,
        width: 1.5,
        zIndex: 3,
        label: {
          text: "Expiration ▲   ·   Inspiration ▼",
          align: "left",
          x: 8,
          y: -8,
          style: { color: INK_SOFT, fontSize: "13px" },
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: INK_SOFT, fontSize: "14px" },
    itemHoverStyle: { color: INK },
    symbolWidth: 34,
  },
  tooltip: {
    backgroundColor: ELEVATED_BG,
    borderColor: INK_SOFT,
    style: { color: INK, fontSize: "13px" },
    headerFormat: "",
    pointFormat: "Vol {point.x:.2f} L · Flow {point.y:.2f} L/s",
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false },
      states: { hover: { lineWidthPlus: 0 }, inactive: { opacity: 1 } },
    },
  },
  series: [
    {
      name: "Measured",
      color: BRAND,
      lineWidth: 3.5,
      zIndex: 4,
      data: measExp,
    },
    {
      name: "Measured (inspiratory)",
      color: BRAND,
      lineWidth: 3.5,
      zIndex: 4,
      linkedTo: ":previous",
      data: measInsp,
    },
    {
      name: "Predicted normal",
      color: MUTED,
      dashStyle: "Dash",
      lineWidth: 2.5,
      zIndex: 2,
      data: predExp,
    },
    {
      name: "Predicted normal (inspiratory)",
      color: MUTED,
      dashStyle: "Dash",
      lineWidth: 2.5,
      zIndex: 2,
      linkedTo: ":previous",
      data: predInsp,
    },
    {
      name: "PEF",
      type: "scatter",
      color: BRAND,
      zIndex: 6,
      showInLegend: false,
      enableMouseTracking: false,
      marker: {
        enabled: true,
        radius: 7,
        symbol: "circle",
        fillColor: BRAND,
        lineColor: INK,
        lineWidth: 2,
      },
      dataLabels: {
        enabled: true,
        align: "left",
        x: 22,
        y: 58,
        format: "PEF · {point.y:.1f} L/s",
        style: {
          color: INK,
          fontSize: "14px",
          fontWeight: "600",
          textOutline: "none",
        },
      },
      data: [pefPoint],
    },
  ],
});
