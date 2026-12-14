// anyplot.ai
// chord-basic: Basic Chord Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

// The core Highcharts bundle has no chord series (dependency-wheel is an
// add-on module), so the diagram is built from core `line` series on a
// unit-circle plane: each entity's arc is one thick line along the circle and
// each flow is one curved line whose stroke width equals its sub-arc width.
// Highcharts draws, hovers and themes every mark.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Origin"; // role: source
const TARGET = "Destination"; // role: target
const VALUE = "Migrants (thousands/year)"; // role: value

// Data: annual migration flows between 6 continents, one record per directed
// flow. Replace this block with your own records.
const data = [
  { [SOURCE]: "Africa", [TARGET]: "Asia", [VALUE]: 120 },
  { [SOURCE]: "Africa", [TARGET]: "Europe", [VALUE]: 380 },
  { [SOURCE]: "Africa", [TARGET]: "N. America", [VALUE]: 90 },
  { [SOURCE]: "Africa", [TARGET]: "S. America", [VALUE]: 20 },
  { [SOURCE]: "Africa", [TARGET]: "Oceania", [VALUE]: 15 },
  { [SOURCE]: "Asia", [TARGET]: "Africa", [VALUE]: 60 },
  { [SOURCE]: "Asia", [TARGET]: "Europe", [VALUE]: 450 },
  { [SOURCE]: "Asia", [TARGET]: "N. America", [VALUE]: 520 },
  { [SOURCE]: "Asia", [TARGET]: "S. America", [VALUE]: 40 },
  { [SOURCE]: "Asia", [TARGET]: "Oceania", [VALUE]: 180 },
  { [SOURCE]: "Europe", [TARGET]: "Africa", [VALUE]: 110 },
  { [SOURCE]: "Europe", [TARGET]: "Asia", [VALUE]: 90 },
  { [SOURCE]: "Europe", [TARGET]: "N. America", [VALUE]: 320 },
  { [SOURCE]: "Europe", [TARGET]: "S. America", [VALUE]: 70 },
  { [SOURCE]: "Europe", [TARGET]: "Oceania", [VALUE]: 95 },
  { [SOURCE]: "N. America", [TARGET]: "Africa", [VALUE]: 40 },
  { [SOURCE]: "N. America", [TARGET]: "Asia", [VALUE]: 70 },
  { [SOURCE]: "N. America", [TARGET]: "Europe", [VALUE]: 150 },
  { [SOURCE]: "N. America", [TARGET]: "S. America", [VALUE]: 110 },
  { [SOURCE]: "N. America", [TARGET]: "Oceania", [VALUE]: 30 },
  { [SOURCE]: "S. America", [TARGET]: "Africa", [VALUE]: 15 },
  { [SOURCE]: "S. America", [TARGET]: "Asia", [VALUE]: 25 },
  { [SOURCE]: "S. America", [TARGET]: "Europe", [VALUE]: 90 },
  { [SOURCE]: "S. America", [TARGET]: "N. America", [VALUE]: 280 },
  { [SOURCE]: "S. America", [TARGET]: "Oceania", [VALUE]: 10 },
  { [SOURCE]: "Oceania", [TARGET]: "Africa", [VALUE]: 10 },
  { [SOURCE]: "Oceania", [TARGET]: "Asia", [VALUE]: 60 },
  { [SOURCE]: "Oceania", [TARGET]: "Europe", [VALUE]: 70 },
  { [SOURCE]: "Oceania", [TARGET]: "N. America", [VALUE]: 50 },
  { [SOURCE]: "Oceania", [TARGET]: "S. America", [VALUE]: 15 },
];

// Plot: reads only data and the constants above
const labels = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const n = labels.length;
// matrix[i][j] = flow FROM labels[i] TO labels[j]; absent pairs are 0.
const matrix = labels.map((a) =>
  labels.map((b) =>
    data
      .filter((d) => d[SOURCE] === a && d[TARGET] === b && d[VALUE] != null)
      .reduce((sum, d) => sum + d[VALUE], 0),
  ),
);

// Each continent is an abstract category: Imprint palette in canonical order.
const groupColor = (i) => t.palette[i % t.palette.length];

// Angular layout (d3-chord convention): arc i spans its outgoing flow, split
// into one sub-arc per target; the flow i→j is anchored at the centre of
// sub[i][j] on arc i and at the centre of sub[j][i] on arc j.
const GAP = 0.045; // radians between adjacent arcs
const rowSum = matrix.map((row) => row.reduce((a, b) => a + b, 0));
const totalFlow = rowSum.reduce((a, b) => a + b, 0);
const scale = (2 * Math.PI - n * GAP) / totalFlow; // radians per unit of flow

const groups = []; // [startAngle, endAngle] per continent
const mids = []; // mids[i][j] = centre angle of the i→j sub-arc on arc i
let angle = -Math.PI / 2; // start at the top, sweep clockwise
for (let i = 0; i < n; i++) {
  mids[i] = [];
  const gStart = angle;
  for (let j = 0; j < n; j++) {
    mids[i][j] = angle + (matrix[i][j] * scale) / 2;
    angle += matrix[i][j] * scale;
  }
  groups.push([gStart, angle]);
  angle += GAP;
}

// Geometry: a square plot area holds the plane [-LIM, LIM]²; pxPerUnit turns
// radians-at-ring-radius into stroke widths so ribbon ends match their sub-arcs.
const MARGIN = 60;
const TOP = 96;
const side = window.ANYPLOT_SIZE.width - 2 * MARGIN;
const LIM = 1.2;
const pxPerUnit = side / (2 * LIM);
const R_OUT = 1.0;
const BAND = 0.1; // arc band thickness in plane units
const R_RIB = R_OUT - BAND; // ribbons start at the inner edge of the band
const R_MID = R_OUT - BAND / 2;

const at = (a, r) => ({ x: r * Math.cos(a), y: -r * Math.sin(a) });
const sample = (steps, fn) =>
  Array.from({ length: steps + 1 }, (_, k) => fn(k / steps));

// One arc band per continent: a thick butt-capped line along the circle.
const arcSeries = labels.map((name, i) => {
  const [a0, a1] = groups[i];
  return {
    type: "line",
    name,
    color: groupColor(i),
    lineWidth: BAND * pxPerUnit,
    linecap: "butt",
    zIndex: 3,
    data: sample(Math.max(8, Math.ceil((a1 - a0) / 0.03)), (u) =>
      at(a0 + u * (a1 - a0), R_MID),
    ),
    tooltip: {
      headerFormat: "",
      pointFormat: `<b>${name}</b>: ${rowSum[i]}k outgoing`,
    },
  };
});

// One curved line per directed flow, coloured by its origin; the stroke width
// is the flow's sub-arc width at the ring, so width ∝ flow at both ends.
const flowSeries = [];
for (let i = 0; i < n; i++) {
  for (let j = 0; j < n; j++) {
    if (i === j || matrix[i][j] === 0) continue;
    const p0 = at(mids[i][j], R_RIB);
    const p2 = at(mids[j][i], R_RIB);
    flowSeries.push({
      type: "line",
      name: `${labels[i]} → ${labels[j]}`,
      color: groupColor(i),
      opacity: 0.6,
      lineWidth: matrix[i][j] * scale * R_RIB * pxPerUnit,
      linecap: "butt",
      zIndex: 1,
      data: sample(40, (u) => ({
        x: (1 - u) * (1 - u) * p0.x + u * u * p2.x,
        y: (1 - u) * (1 - u) * p0.y + u * u * p2.y,
      })),
      tooltip: {
        headerFormat: "",
        pointFormat: `<b>${labels[i]} → ${labels[j]}</b>: ${matrix[i][j]}k`,
      },
    });
  }
}
// Draw the widest flows first so thin ones stay visible on top.
flowSeries.sort((a, b) => b.lineWidth - a.lineWidth);

// Entity labels: one invisible point per arc, label aligned by quadrant.
const labelSeries = {
  type: "scatter",
  name: "Entities",
  marker: { enabled: false, states: { hover: { enabled: false } } },
  enableMouseTracking: false,
  zIndex: 4,
  data: labels.map((name, i) => {
    const mid = (groups[i][0] + groups[i][1]) / 2;
    const cosM = Math.cos(mid);
    const align = Math.abs(cosM) < 0.25 ? "center" : cosM > 0 ? "left" : "right";
    return {
      ...at(mid, R_OUT + 0.04),
      name,
      dataLabels: {
        enabled: true,
        format: name,
        align,
        verticalAlign: Math.sin(mid) < -0.5 ? "bottom" : Math.sin(mid) > 0.5 ? "top" : "middle",
        crop: false,
        overflow: "allow",
        allowOverlap: true,
        style: { color: t.ink, fontSize: "16px", fontWeight: "600", textOutline: "none" },
      },
    };
  }),
};

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: TOP,
    marginLeft: MARGIN,
    marginRight: MARGIN,
    marginBottom: window.ANYPLOT_SIZE.height - TOP - side,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "chord-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Annual migration flows between continents — ribbon width ∝ ${VALUE.toLowerCase()}, coloured by origin`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: -LIM, max: LIM, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: -LIM, max: LIM, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: { backgroundColor: t.elevatedBg, style: { color: t.ink } },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false, states: { hover: { enabled: false } } },
      states: { inactive: { opacity: 1 }, hover: { lineWidthPlus: 0 } },
      clip: false,
      stickyTracking: false,
    },
  },
  series: [...flowSeries, ...arcSeries, labelSeries],
});

// The stylesheet gives every graph round caps; ribbons and arcs need flat ends
// so each stroke ends exactly on its sub-arc.
chart.series.forEach((s) => {
  if (s.graph) s.graph.element.style.strokeLinecap = "butt";
});

// Static-frame timing signal for the harness.
window.__anyplotReady = true;
