// anyplot.ai
// ice-basic: Individual Conditional Expectation (ICE) Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-17

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUSE = "House";  // role: observation_id
const SQFT = "Square Footage";  // role: feature_value
const PRICE = "Predicted House Price";  // role: prediction

// Data: replace this block with your own records, one object per row
const N_HOUSES = 90;
const N_GRID = 60;
const SQFT_MIN = 800;
const SQFT_MAX = 3200;
const RANGE = SQFT_MAX - SQFT_MIN;

let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};

// Each house gets its own base price, slope and curvature, a stand-in for a
// GradientBoostingRegressor's ICE curve. A minority of houses plateau or dip
// instead of climbing monotonically, so the fan shows heterogeneous effects.
const rows = [];
for (let h = 0; h < N_HOUSES; h++) {
  const basePrice = 140000 + rand() * 90000;
  const pricePerSqft = 90 + rand() * 60;
  const curvature = -6 + rand() * 12;
  const noise = (rand() - 0.5) * 12000;
  const isPlateau = h % 12 === 4;
  const isDip = h % 15 === 9;
  for (let g = 0; g < N_GRID; g++) {
    const sqft = SQFT_MIN + (g / (N_GRID - 1)) * RANGE;
    const dx = isPlateau ? Math.min(sqft - SQFT_MIN, RANGE * 0.55) : sqft - SQFT_MIN;
    let price = basePrice + pricePerSqft * dx + curvature * 0.001 * dx * dx + noise;
    if (isDip) {
      const dipCenter = RANGE * 0.68;
      const dipWidth = RANGE * 0.22;
      const dipDepth = pricePerSqft * RANGE * 0.4;
      price -= dipDepth * Math.exp(-((dx - dipCenter) ** 2) / (2 * dipWidth * dipWidth));
    }
    rows.push({
      [HOUSE]: h + 1,
      [SQFT]: sqft,
      [PRICE]: Math.round(price),
    });
  }
}
const data = rows;

// Plot: reads only data and the constants above
const houses = [...new Set(data.map((d) => d[HOUSE]))];
const iceCurves = houses.map((h) =>
  data
    .filter((d) => d[HOUSE] === h)
    .map((d) => [d[SQFT], d[PRICE]])
    .sort((a, b) => a[0] - b[0])
);

// Partial dependence: the average prediction at each grid value.
const sums = new Map();
data.forEach((d) => {
  const s = sums.get(d[SQFT]) || { total: 0, n: 0 };
  s.total += d[PRICE];
  s.n += 1;
  sums.set(d[SQFT], s);
});
const pdp = [...sums.entries()]
  .map(([x, s]) => [x, Math.round(s.total / s.n)])
  .sort((a, b) => a[0] - b[0]);

const prices = data.map((d) => d[PRICE]);
const sqfts = data.map((d) => d[SQFT]);
const priceMin = Math.min(...prices);
const priceRange = Math.max(...prices) - priceMin;
// Keep the rug band clear of the axis line and tick labels below it.
const rugY = priceMin - priceRange * 0.05;
// Observed feature values, one per house, taken from the houses' own grids.
// A fixed scramble of the house number places each tick irregularly in the range.
const xLo = Math.min(...sqfts);
const xHi = Math.max(...sqfts);
const rug = iceCurves.map((_, i) => {
  const u = ((((i + 1) * (i + 1) * 2654435761 + 40503 * i) % 4294967296) / 4294967296) ** 1.3;
  return [xLo + u * (xHi - xLo), rugY];
});

// Custom marker: a short vertical tick for the rug plot
Highcharts.SVGRenderer.prototype.symbols.rugtick = (x, y, w, h) => [
  "M", x + w / 2, y,
  "L", x + w / 2, y + h,
];

const fanColor = Highcharts.color(t.palette[0]).setOpacity(0.18).get("rgba");

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "House Price by Square Footage · ice-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Predicted price vs. square footage — one curve per house, average in bold",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: SQFT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: Math.min(...sqfts),
    max: Math.max(...sqfts),
  },
  yAxis: {
    title: { text: PRICE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return "$" + Math.round(this.value / 1000) + "k";
      },
    },
    min: priceMin - priceRange * 0.14,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink },
    formatter() {
      return `${Math.round(this.x)} sq ft<br/><b>$${Math.round(this.y).toLocaleString()}</b>`;
    },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
    line: { enableMouseTracking: false },
  },
  series: [
    ...iceCurves.map((curve, i) => ({
      type: "line",
      name: "Individual houses (ICE)",
      showInLegend: i === 0,
      data: curve,
      color: fanColor,
      lineWidth: 1.25,
    })),
    {
      type: "line",
      name: "Average effect (PDP)",
      data: pdp,
      color: t.ink,
      lineWidth: 4,
      enableMouseTracking: true,
      zIndex: 5,
    },
    {
      type: "scatter",
      name: "Observed sq ft (rug)",
      data: rug,
      color: t.inkSoft,
      marker: {
        enabled: true,
        symbol: "rugtick",
        radius: 7,
        fillColor: "none",
        lineColor: t.inkSoft,
        lineWidth: 2,
      },
      enableMouseTracking: false,
    },
  ],
});
