// anyplot.ai
// heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const RISK = "Risk";  // role: risk_name
const LIKELIHOOD = "Likelihood";  // role: likelihood
const IMPACT = "Impact";  // role: impact

// Constants: rating scales and risk zones (score = likelihood x impact)
const LIKELIHOOD_LEVELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost Certain"];
const IMPACT_LEVELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"];
// Imprint semantic colors: green = safe, amber = caution, ochre = warning, red = critical
const ZONES = [
  { name: "Low", max: 4, color: "#009E73", text: "#1A1A17" },
  { name: "Medium", max: 9, color: "#DDCC77", text: "#1A1A17" },
  { name: "High", max: 16, color: "#BD8233", text: "#FAF8F1" },
  { name: "Critical", max: 25, color: "#AE3030", text: "#FAF8F1" },
];

// Data: replace this block with your own records, one object per row
const data = [
  { [RISK]: "Data Breach", [LIKELIHOOD]: 3, [IMPACT]: 5 },
  { [RISK]: "Cyber Attack", [LIKELIHOOD]: 3, [IMPACT]: 5 },
  { [RISK]: "Server Outage", [LIKELIHOOD]: 4, [IMPACT]: 4 },
  { [RISK]: "Compliance Gap", [LIKELIHOOD]: 2, [IMPACT]: 5 },
  { [RISK]: "Key Staff Loss", [LIKELIHOOD]: 2, [IMPACT]: 4 },
  { [RISK]: "Budget Overrun", [LIKELIHOOD]: 4, [IMPACT]: 3 },
  { [RISK]: "Tech Debt", [LIKELIHOOD]: 5, [IMPACT]: 3 },
  { [RISK]: "Vendor Default", [LIKELIHOOD]: 2, [IMPACT]: 3 },
  { [RISK]: "API Failure", [LIKELIHOOD]: 3, [IMPACT]: 3 },
  { [RISK]: "Scope Creep", [LIKELIHOOD]: 5, [IMPACT]: 2 },
  { [RISK]: "Supply Delay", [LIKELIHOOD]: 4, [IMPACT]: 2 },
  { [RISK]: "Talent Gap", [LIKELIHOOD]: 3, [IMPACT]: 2 },
];

// Plot: reads only data and the constants above
const zoneOf = (score) => ZONES.find((z) => score <= z.max) || ZONES[ZONES.length - 1];
const nL = LIKELIHOOD_LEVELS.length;
const nI = IMPACT_LEVELS.length;

// Markers sharing a cell take fixed offsets inside it (deterministic jitter, never leaving the cell)
const OFFSETS = [[0, 0], [0.2, 0.17], [-0.2, -0.17], [0.2, -0.17], [-0.2, 0.17]];
const seen = {};
const markers = data.map((d) => {
  const key = d[LIKELIHOOD] + "," + d[IMPACT];
  const i = (seen[key] = (seen[key] ?? -1) + 1);
  const [dx, dy] = OFFSETS[i % OFFSETS.length];
  return { x: d[LIKELIHOOD] - 1 + dx, y: d[IMPACT] - 0.5 + dy, name: d[RISK], score: d[LIKELIHOOD] * d[IMPACT] };
});
// A tight cell (two or more markers) puts its labels on opposite sides of the markers
const labelBelow = (p) => p.y < Math.floor(p.y) + 0.5;

// One stacked column series per impact level; each segment is one cell of the grid
const cellSeries = IMPACT_LEVELS.map((level, iy) => ({
  type: "column",
  name: level,
  enableMouseTracking: false,
  data: LIKELIHOOD_LEVELS.map((_, ix) => {
    const score = (ix + 1) * (iy + 1);
    const zone = zoneOf(score);
    return { y: 1, color: zone.color, custom: { score }, dataLabels: { style: { color: zone.text } } };
  }),
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 85,
    marginBottom: 95,
    marginLeft: 140,
    marginRight: 40,
  },
  credits: { enabled: false },
  colors: t.palette,

  title: {
    text: "heatmap-risk-matrix · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    useHTML: true,
    text: ZONES.map((z, i) => {
      const range = (i === 0 ? 1 : ZONES[i - 1].max + 1) + "–" + z.max;
      return `<span style="color:${t.ink};font-weight:600"><span style="color:${z.color}">■</span> ${z.name} (${range})</span>`;
    }).join("&ensp;&ensp;&ensp;"),
    style: { fontSize: "15px" },
  },

  xAxis: {
    categories: LIKELIHOOD_LEVELS,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: LIKELIHOOD, style: { color: t.ink, fontSize: "17px", fontWeight: "600" }, margin: 14 },
  },

  yAxis: {
    min: 0,
    max: nI,
    tickPositions: IMPACT_LEVELS.map((_, i) => i + 0.5),
    startOnTick: false,
    endOnTick: false,
    reversedStacks: false,
    gridLineWidth: 0,
    lineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () { return IMPACT_LEVELS[Math.floor(this.value)]; },
    },
    title: { text: IMPACT, style: { color: t.ink, fontSize: "17px", fontWeight: "600" }, margin: 14 },
  },

  legend: { enabled: false },

  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    pointFormatter: function () { return "<b>" + this.name + "</b><br/>Score: " + this.score; },
    headerFormat: "",
  },

  plotOptions: {
    series: { animation: false },
    column: {
      stacking: "normal",
      pointPadding: 0,
      groupPadding: 0,
      borderWidth: 2,
      borderColor: t.pageBg,
      dataLabels: {
        enabled: true,
        inside: true,
        align: "right",
        verticalAlign: "bottom",
        x: -8,
        y: -6,
        allowOverlap: true,
        formatter: function () { return this.point.custom.score; },
        style: { fontSize: "13px", fontWeight: "500", textOutline: "none" },
      },
    },
    scatter: {
      marker: { symbol: "circle", radius: 9, fillColor: t.ink, lineColor: t.pageBg, lineWidth: 2 },
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        align: "center",
        distance: 8,
        formatter: function () { return this.point.name; },
        style: { color: t.ink, fontSize: "12px", fontWeight: "600", textOutline: "2.5px " + t.pageBg },
      },
    },
  },

  series: [
    ...cellSeries,
    {
      type: "scatter",
      name: "Risks",
      data: markers.map((p) => ({
        x: p.x,
        y: p.y,
        name: p.name,
        score: p.score,
        dataLabels: { verticalAlign: labelBelow(p) ? "top" : "bottom" },
      })),
      zIndex: 5,
    },
  ],
});
