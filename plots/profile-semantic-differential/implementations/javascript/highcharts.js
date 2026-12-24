// anyplot.ai
// profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the semantic differential scale runs from 1 to 7 with its neutral middle at 4
const SCALE_MIN = 1;
const SCALE_MAX = 7;
const NEUTRAL = (SCALE_MIN + SCALE_MAX) / 2;
const MARKER_SYMBOLS = ["circle", "square", "diamond", "triangle", "triangle-down"];
// diamonds and triangles cover less area than circles at one radius, so they get a larger one
const MARKER_RADII = [8, 7, 10, 9, 9];

// Columns: set these to your data's column names
const ITEM_ORDER = "Item order";  // role: item_order
const LEFT_POLE = "Left pole";  // role: left_pole
const RIGHT_POLE = "Right pole";  // role: right_pole
const VARIETY = "Apple variety";  // role: group
const MEAN_RATING = "Mean rating (1–7 scale)";  // role: mean_rating

// Data: replace this block with your own records, one object per row
// An invented consumer tasting panel rating three invented apple varieties on ten word pairs
const pairs = [
  ["sour", "sweet"],
  ["soft", "crisp"],
  ["dry", "juicy"],
  ["bland", "aromatic"],
  ["thin-skinned", "thick-skinned"],
  ["dull", "glossy"],
  ["plain", "complex"],
  ["mealy", "firm"],
  ["everyday", "special"],
  ["cheap", "premium"],
];
const ratings = {
  "Crimson Vale": [5.8, 6.1, 5.9, 4.6, 3.2, 6.0, 4.1, 5.7, 3.6, 3.9],
  "Harlow Gold": [6.3, 4.4, 5.2, 5.9, 2.7, 4.9, 5.0, 4.5, 4.4, 4.6],
  "Brightmoor Russet": [3.4, 5.1, 3.6, 6.2, 5.6, 2.3, 6.4, 5.8, 6.1, 5.9],
};
const data = Object.entries(ratings).flatMap(([variety, values]) =>
  values.map((v, i) => ({
    [ITEM_ORDER]: i + 1,
    [LEFT_POLE]: pairs[i][0],
    [RIGHT_POLE]: pairs[i][1],
    [VARIETY]: variety,
    [MEAN_RATING]: v,
  })),
);

// Plot: reads only data and the constants above
const items = [...new Map(
  [...data]
    .filter((d) => d[ITEM_ORDER] != null)
    .sort((a, b) => a[ITEM_ORDER] - b[ITEM_ORDER])
    .map((d) => [d[ITEM_ORDER], { left: d[LEFT_POLE], right: d[RIGHT_POLE] }]),
).entries()];
const rowIndex = new Map(items.map(([order], i) => [order, i]));
const groups = [...new Set(data.map((d) => d[VARIETY]))];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    inverted: true,
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [24, 32, 20, 24],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "profile-semantic-differential · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${VARIETY} profiles across ${items.length} word pairs`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: [
    {
      categories: items.map(([, p]) => p.left),
      lineWidth: 0,
      tickLength: 0,
      gridLineWidth: 1,
      gridLineColor: t.grid,
      gridLineDashStyle: "Dot",
      labels: { style: { color: t.ink, fontSize: "17px" }, x: -14 },
    },
    {
      linkedTo: 0,
      opposite: true,
      categories: items.map(([, p]) => p.right),
      lineWidth: 0,
      tickLength: 0,
      labels: { style: { color: t.ink, fontSize: "17px" }, x: 14, align: "left" },
    },
  ],
  yAxis: {
    min: SCALE_MIN,
    max: SCALE_MAX,
    tickInterval: 1,
    startOnTick: false,
    endOnTick: false,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    lineWidth: 1,
    lineColor: t.inkSoft,
    tickWidth: 1,
    tickLength: 8,
    tickColor: t.inkSoft,
    title: { text: MEAN_RATING, margin: 16, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "15px" } },
    plotLines: [
      {
        value: NEUTRAL,
        color: t.inkSoft,
        width: 1.5,
        dashStyle: "Dash",
        zIndex: 2,
        label: {
          text: "neutral",
          rotation: 0,
          align: "center",
          verticalAlign: "top",
          y: -8,
          x: 0,
          style: { color: t.inkSoft, fontSize: "14px", fontStyle: "italic" },
        },
      },
    ],
  },
  legend: {
    align: "center",
    verticalAlign: "top",
    layout: "horizontal",
    margin: 28,
    symbolWidth: 36,
    itemDistance: 40,
    itemStyle: { color: t.inkSoft, fontSize: "16px", fontWeight: "500" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink, fontSize: "14px" },
    headerFormat: "",
    // names both words of the row (left first), the variety and its mean rating
    pointFormatter() {
      const [, pair] = items[this.x];
      return `<b>${pair.left} – ${pair.right}</b><br/><span style="color:${this.color}">●</span> ${this.series.name}: <b>${this.y.toFixed(1)}</b>`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      lineWidth: 3,
      states: { inactive: { opacity: 0.35 } },
      marker: { enabled: true, radius: 8, lineWidth: 2, lineColor: t.pageBg },
    },
  },
  series: groups.map((group, g) => ({
    name: group,
    marker: { symbol: MARKER_SYMBOLS[g % MARKER_SYMBOLS.length], radius: MARKER_RADII[g % MARKER_RADII.length] },
    data: items.map(([order]) => {
      const row = data.find((d) => d[VARIETY] === group && d[ITEM_ORDER] === order);
      return row && row[MEAN_RATING] != null ? [rowIndex.get(order), row[MEAN_RATING]] : [rowIndex.get(order), null];
    }),
  })),
});
