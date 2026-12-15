// anyplot.ai
// radar-multi: Multi-Series Radar Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

// Only the core `highcharts` bundle is loaded (no highcharts-more), so there is
// no polar mode. Each polar coordinate is projected to Cartesian by hand and
// every visible mark (rings, spokes, closed data outlines with their fills,
// vertex markers, labels, legend) is drawn by Highcharts series on hidden
// square axes.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CRITERION = "Criterion"; // role: category
const MODEL = "Model"; // role: series
const SCORE = "Score (0-100)"; // role: value

// Data: three smartphone models scored across launch-review criteria
const scoreTable = {
  "Aurora X1": [88, 72, 90, 85, 60, 78],
  "Nova S": [65, 90, 75, 70, 85, 60],
  "Zenith Pro": [75, 65, 82, 95, 55, 90],
};
const criteria = ["Battery Life", "Camera Quality", "Performance", "Display", "Value", "Durability"];
const data = Object.entries(scoreTable).flatMap(([model, scores]) =>
  criteria.map((criterion, i) => ({ [CRITERION]: criterion, [MODEL]: model, [SCORE]: scores[i] }))
);

// Plot: reads only data and the constants above
const axes = [...new Set(data.map((d) => d[CRITERION]))];
const models = [...new Set(data.map((d) => d[MODEL]))].map((name, i) => ({
  name,
  color: t.palette[i % t.palette.length],
  scores: axes.map((axis) => data.find((d) => d[MODEL] === name && d[CRITERION] === axis)?.[SCORE] ?? 0),
}));
const RING_COUNT = 5;
const SCALE_MAX = Math.ceil(Math.max(...data.map((d) => d[SCORE]).filter((v) => v != null)) / RING_COUNT / 10) * RING_COUNT * 10;
const RINGS = Array.from({ length: RING_COUNT }, (_, i) => ((i + 1) * SCALE_MAX) / RING_COUNT);
const axisCount = axes.length;
const EXTENT = 1.1; // half-width of the hidden square axes, in units of the outer ring

const TITLE = "radar-multi · javascript · highcharts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length))) + "px";

// axis 0 points straight up, remaining axes proceed clockwise
function project(axisIndex, fraction) {
  const angle = -Math.PI / 2 + axisIndex * ((2 * Math.PI) / axisCount);
  return { x: fraction * Math.cos(angle), y: -fraction * Math.sin(angle), cos: Math.cos(angle), sin: Math.sin(angle) };
}
// a closed outline: the first vertex is repeated at the end
function closedRing(fractionAt) {
  return [...Array(axisCount + 1).keys()].map((i) => project(i % axisCount, fractionAt(i % axisCount)));
}
const chrome = { enableMouseTracking: false, showInLegend: false, marker: { enabled: false }, states: { hover: { enabled: false } } };

const gridSeries = RINGS.map((level, r) => ({
  ...chrome,
  type: "line",
  name: `Ring ${level}`,
  color: t.grid,
  lineWidth: r === RINGS.length - 1 ? 1.5 : 1,
  zIndex: 1,
  // the value label sits beside the top spoke
  data: closedRing(() => level / SCALE_MAX).map(({ x, y }, i) => ({
    x,
    y,
    dataLabels:
      i === 0
        ? { enabled: true, format: String(level), align: "left", verticalAlign: "middle", x: 8, y: 0,
            style: { color: t.inkSoft, fontSize: "14px", fontWeight: "500", textOutline: "none" } }
        : { enabled: false },
  })),
}));

const spokeSeries = {
  ...chrome,
  type: "line",
  name: "Axes",
  color: t.inkSoft,
  lineWidth: 1,
  zIndex: 2,
  // one segment per spoke, separated by null gaps; the label sits at each outer end
  data: axes.flatMap((label, i) => {
    const tip = project(i, 1);
    const align = tip.cos > 0.3 ? "left" : tip.cos < -0.3 ? "right" : "center";
    const vertical = tip.sin < -0.3 ? "bottom" : tip.sin > 0.3 ? "top" : "middle";
    return [
      { x: 0, y: 0 },
      { x: tip.x, y: tip.y,
        dataLabels: { enabled: true, format: label, align, verticalAlign: vertical, x: tip.cos * 10, y: tip.sin * 12,
          style: { color: t.ink, fontSize: "15px", fontWeight: "600", textOutline: "none" } } },
      null,
    ];
  }),
};

const modelSeries = models.map((model) => ({
  type: "line",
  name: model.name,
  color: model.color,
  lineWidth: 2.75,
  zIndex: 3,
  legendSymbol: "rectangle",
  marker: { enabled: true, radius: 7, symbol: "circle", fillColor: model.color, lineWidth: 2, lineColor: t.pageBg },
  data: closedRing((i) => model.scores[i] / SCALE_MAX).map(({ x, y }, i) => ({
    x,
    y,
    name: axes[i % axisCount],
    custom: { score: model.scores[i % axisCount] },
    marker: { enabled: i < axisCount },
  })),
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  colors: t.palette,
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [110, 130, 150, 130], // a 940 x 940 plot area: equal scale on both axes
    events: {
      // a closed line series is a polygon: fill its own path with the series color
      render() {
        this.series.forEach((s) => {
          const model = models.find((m) => m.name === s.name);
          if (model && s.graph) s.graph.attr({ fill: model.color, "fill-opacity": 0.22, "stroke-linejoin": "round" });
        });
      },
    },
  },
  credits: { enabled: false },
  title: { text: TITLE, style: { color: t.ink, fontSize: titleFontSize, fontWeight: "600" } },
  xAxis: { visible: false, min: -EXTENT, max: EXTENT, gridLineWidth: 0 },
  yAxis: { visible: false, min: -EXTENT, max: EXTENT, gridLineWidth: 0 },
  legend: {
    enabled: true,
    align: "center",
    verticalAlign: "bottom",
    y: -40,
    symbolWidth: 14,
    symbolHeight: 14,
    symbolRadius: 4,
    itemDistance: 30,
    itemStyle: { color: t.ink, fontSize: "15px", fontWeight: "500" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink },
    formatter() {
      return `<b>${this.series.name}</b><br/>${this.point.name}: ${this.point.custom.score}`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      stickyTracking: false,
      lineJoin: "round",
      dataLabels: { allowOverlap: true, crop: false, overflow: "allow" },
      states: { inactive: { enabled: false } },
    },
  },
  series: [...gridSeries, spokeSeries, ...modelSeries],
});
