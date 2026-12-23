// anyplot.ai
// line-lorenz: Lorenz Curve with Gini Coefficient
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TOUR = "Tour";  // role: group
const PLAYERS = "Cumulative share of players, lowest earners first";  // role: population_share
const PRIZE = "Cumulative share of season prize money";  // role: income_share

// Data: replace this block with your own records, one object per row
const makeLcg = (seed) => {
  let s = seed;
  return () => (s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296;
};
const normal = (rand) => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
const tours = [
  { name: "Nova Esports Circuit", players: 50, seed: 11, draw: (r) => 4 / Math.pow(1 - r(), 1 / 1.35) },
  { name: "Silverline Golf Tour", players: 40, seed: 23, draw: (r) => Math.exp(4 + 0.95 * normal(r)) },
  { name: "Ridgeway Marathon Series", players: 30, seed: 37, draw: (r) => Math.exp(3 + 0.5 * normal(r)) },
];
const data = tours.flatMap(({ name, players, seed, draw }) => {
  const rand = makeLcg(seed);
  const prizes = Array.from({ length: players }, () => draw(rand)).sort((a, b) => a - b);
  const total = prizes.reduce((sum, v) => sum + v, 0);
  let running = 0;
  const rows = prizes.map((v, i) => {
    running += v;
    return { [TOUR]: name, [PLAYERS]: +((i + 1) / players).toFixed(4), [PRIZE]: +(running / total).toFixed(4) };
  });
  return [{ [TOUR]: name, [PLAYERS]: 0, [PRIZE]: 0 }, ...rows];
});

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[TOUR]))];
const curves = groups.map((group) => {
  const rows = data
    .filter((d) => d[TOUR] === group && d[PLAYERS] != null && d[PRIZE] != null)
    .sort((a, b) => a[PLAYERS] - b[PLAYERS]);
  // shares may come as fractions or percent: scale each curve so it ends at (1, 1)
  const xTop = Math.max(...rows.map((d) => d[PLAYERS])) || 1;
  const yTop = Math.max(...rows.map((d) => d[PRIZE])) || 1;
  const points = rows.map((d) => [d[PLAYERS] / xTop, d[PRIZE] / yTop]);
  // Gini = 1 − 2 × area under the curve (trapezoidal rule)
  const area = points.slice(1).reduce((sum, [x, y], i) => sum + (x - points[i][0]) * (y + points[i][1]) / 2, 0);
  return { group, points, gini: 1 - 2 * area };
});

// opaque tint of a curve color over the page, so overlapping gaps never mix
const tint = (hex, a) => "#" + [1, 3, 5].map((k) => {
  const c = parseInt(hex.slice(k, k + 2), 16), b = parseInt(t.pageBg.slice(k, k + 2), 16);
  return Math.round(b + (c - b) * a).toString(16).padStart(2, "0");
}).join("");
// widest gap at the back, so the area above each curve shows that curve's own tint
const backToFront = [...curves].sort((a, b) => b.gini - a.gini).map((c) => c.group);

const axisStyle = {
  min: 0, max: 1, tickInterval: 0.1, startOnTick: false, endOnTick: false,
  lineColor: t.inkSoft, tickLength: 0, gridLineColor: t.grid, gridLineWidth: 1,
  labels: { formatter() { return `${Math.round(this.value * 100)}%`; },
            style: { color: t.inkSoft, fontSize: "15px" } },
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" },
           marginTop: 115, marginBottom: 115, marginLeft: 125, marginRight: 105 },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "line-lorenz · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "24px", fontWeight: "600" } },
  subtitle: { text: "How evenly season prize money is shared among the players of three pro tours",
              style: { color: t.inkSoft, fontSize: "16px" } },
  xAxis: { ...axisStyle, title: { text: PLAYERS, margin: 18, style: { color: t.ink, fontSize: "18px" } } },
  yAxis: { ...axisStyle, reversedStacks: false,
           title: { text: PRIZE, margin: 18, style: { color: t.ink, fontSize: "18px" } } },
  legend: {
    layout: "vertical", align: "left", verticalAlign: "top", floating: true, x: 150, y: 130,
    backgroundColor: t.elevatedBg, borderColor: t.grid, borderWidth: 1, borderRadius: 4, padding: 14,
    title: { text: `${TOUR} · Gini coefficient`, style: { color: t.ink, fontSize: "16px", fontWeight: "600" } },
    itemStyle: { color: t.inkSoft, fontSize: "16px", fontWeight: "normal" }, itemHoverStyle: { color: t.ink },
    itemMarginTop: 6, symbolWidth: 36,
  },
  tooltip: { valueDecimals: 3, headerFormat: "", pointFormat: "{series.name}<br>{point.x:.2f} → {point.y:.3f}" },
  plotOptions: {
    series: { animation: false, states: { inactive: { opacity: 1 } } },
    area: { stacking: "normal" },
  },
  series: [
    {
      type: "line", name: "Line of equality", data: [[0, 0], [1, 1]], zIndex: 3,
      color: t.ink, lineWidth: 2, dashStyle: "Dash", marker: { enabled: false }, enableMouseTracking: false,
    },
    ...curves.flatMap(({ group, points, gini }, i) => [
      {
        type: "area", name: `${group} · ${gini.toFixed(2)}`, stack: group, data: points, zIndex: 2,
        color: t.palette[i], fillColor: "transparent", lineWidth: 3, legendSymbol: "lineMarker",
        marker: { enabled: true, radius: 3.5, symbol: "circle", lineWidth: 1, lineColor: t.pageBg },
      },
      {
        type: "area", name: `${group} gap to equality`, stack: group, linkedTo: ":previous", zIndex: 0.1 + backToFront.indexOf(group) * 0.1,
        data: points.map(([x, y]) => [x, x - y]),
        color: t.palette[i], fillColor: tint(t.palette[i], 0.2), fillOpacity: 1, lineWidth: 0, marker: { enabled: false }, enableMouseTracking: false,
      },
    ]),
  ],
});
