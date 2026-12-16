// anyplot.ai
// polar-bar: Polar Bar Chart (Wind Rose)
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: square

// Only the core `highcharts` bundle is loaded (no highcharts-more), so there is
// no polar column series. Each stacked wedge is a core `pie` series with a single
// point: `startAngle`/`endAngle` cut the annular sector, `size` is its outer
// radius and `innerSize` its inner radius, so Highcharts draws and tracks the data.
// The ordered speed colors are steps of the Imprint sequential ramp, sampled with
// Highcharts.color().tweenTo().
const t = window.ANYPLOT_TOKENS;

const TITLE = "polar-bar · javascript · highcharts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length))) + "px";

// Columns: set these to your data's column names
const DIRECTION = "Direction"; // role: direction
const SPEED_BIN = "Wind speed"; // role: group
const FREQUENCY = "Frequency (% of hours)"; // role: frequency

// Data: wind rose, % of hourly observations by direction x speed bin
const DIRECTIONS = [
  "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
];
const SPEED_BINS = ["0–5 kt", "5–10 kt", "10–15 kt", "15+ kt"];
// Rows follow DIRECTIONS, columns follow SPEED_BINS. Bimodal regime: a dominant
// onshore southwesterly with the strongest gusts, a lighter northeasterly land breeze.
const MATRIX = [
  [1.3, 1.0, 0.7, 0.4], // N
  [1.5, 1.4, 1.0, 0.7], // NNE
  [1.9, 2.2, 1.8, 1.1], // NE
  [1.6, 1.6, 1.3, 0.9], // ENE
  [1.3, 1.0, 0.8, 0.5], // E
  [1.0, 0.8, 0.6, 0.4], // ESE
  [0.9, 0.7, 0.5, 0.4], // SE
  [1.1, 0.9, 0.7, 0.4], // SSE
  [1.5, 1.4, 1.1, 0.8], // S
  [2.2, 2.8, 2.7, 1.9], // SSW
  [2.8, 3.8, 3.7, 3.2], // SW
  [2.6, 3.4, 3.3, 2.8], // WSW
  [2.3, 2.9, 2.8, 2.5], // W
  [1.9, 2.1, 2.0, 1.8], // WNW
  [1.6, 1.5, 1.2, 0.9], // NW
  [1.4, 1.1, 0.9, 0.6], // NNW
];
const data = DIRECTIONS.flatMap((direction, i) =>
  SPEED_BINS.map((bin, j) => ({ [DIRECTION]: direction, [SPEED_BIN]: bin, [FREQUENCY]: MATRIX[i][j] }))
);

// Plot: reads only data and the constants above
const directions = [...new Set(data.map((d) => d[DIRECTION]))];
const bins = [...new Set(data.map((d) => d[SPEED_BIN]))];
const dirCount = directions.length;
const valueOf = (direction, bin) =>
  data.find((d) => d[DIRECTION] === direction && d[SPEED_BIN] === bin)?.[FREQUENCY] ?? 0;
const totals = directions.map((dir) => bins.reduce((sum, bin) => sum + valueOf(dir, bin), 0));
const maxTotal = Math.max(...totals);
const scaleMax = maxTotal * 1.04;
const ringStep = Math.max(1, Math.round(maxTotal / 4));
const rings = Array.from({ length: Math.floor(maxTotal / ringStep) }, (_, k) => (k + 1) * ringStep);

// Ordered speed colors: evenly spaced steps along the Imprint marks ramp, low to high.
const binColors = bins.map((_, j) => {
  const pos = j / (bins.length - 1);
  const k = Math.min(t.seqMarks.findIndex(([stop]) => stop >= pos), t.seqMarks.length - 1) || 1;
  const [from, fromHex] = t.seqMarks[k - 1];
  const [to, toHex] = t.seqMarks[k];
  return Highcharts.color(fromHex).tweenTo(Highcharts.color(toHex), (pos - from) / (to - from));
});

// Polar geometry in the plot area (margins are fixed, so its size is known up front)
const margin = [100, 80, 150, 80];
const plotWidth = window.ANYPLOT_SIZE.width - margin[1] - margin[3];
const plotHeight = window.ANYPLOT_SIZE.height - margin[0] - margin[2];
const radiusMax = Math.min(plotWidth, plotHeight) / 2 - 62;
const sectorAngle = 360 / dirCount;
const halfBarWidth = sectorAngle * 0.42;
const radiusFor = (value) => (radiusMax * value) / scaleMax;

// One single-point pie per stacked segment; bearing 0 (N) is straight up, clockwise
const wedgeSeries = directions.flatMap((direction, i) => {
  let cumulative = 0;
  return bins.map((bin, j) => {
    const value = valueOf(direction, bin);
    const innerR = radiusFor(cumulative);
    const outerR = radiusFor(cumulative + value);
    cumulative += value;
    return {
      type: "pie",
      name: direction,
      center: ["50%", "50%"],
      size: 2 * outerR,
      innerSize: 2 * innerR,
      startAngle: i * sectorAngle - halfBarWidth,
      endAngle: i * sectorAngle + halfBarWidth,
      borderWidth: 1.5,
      borderColor: t.pageBg,
      dataLabels: { enabled: false },
      showInLegend: false,
      animation: false,
      enableMouseTracking: true,
      states: { inactive: { opacity: 1 }, hover: { brightness: 0 } },
      data: [{ name: bin, y: value, color: binColors[j] }],
    };
  });
});

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin,
  },
  credits: { enabled: false },
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: titleFontSize, fontWeight: "600" },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink },
    formatter() {
      return `<b>${this.series.name}</b><br/>${this.point.name}: ${this.y.toFixed(1)}%`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: wedgeSeries,
});

// Polar to Cartesian projection for the chrome drawn with the renderer
const centerX = chart.plotLeft + chart.plotWidth / 2;
const centerY = chart.plotTop + chart.plotHeight / 2;
const angleFor = (dirIndex) => -Math.PI / 2 + (dirIndex * sectorAngle * Math.PI) / 180;
const project = (angle, radius) => [centerX + radius * Math.cos(angle), centerY + radius * Math.sin(angle)];

// Concentric grid rings
rings.forEach((level, i) => {
  chart.renderer
    .circle(centerX, centerY, radiusFor(level))
    .attr({ fill: "none", stroke: t.grid, "stroke-width": i === rings.length - 1 ? 1.5 : 1, zIndex: 1 })
    .add();
});

// Ring labels sit in the gap between the two neighbouring bars that stay
// shortest, and just outside each ring, so no wedge reaches them.
const gapIndex = totals.reduce(
  (best, _, i) => (Math.max(totals[i], totals[(i + 1) % dirCount]) < Math.max(totals[best], totals[(best + 1) % dirCount]) ? i : best),
  0
);
const ringLabelAngle = angleFor(gapIndex) + (sectorAngle * Math.PI) / 360;
rings.forEach((level) => {
  const [lx, ly] = project(ringLabelAngle, radiusFor(level) + 12);
  chart.renderer
    .text(`${level}%`, lx, ly + 5)
    .attr({ align: "center", zIndex: 4 })
    .css({ fontSize: "13px", fontWeight: "500", color: t.inkSoft, fontFamily: "inherit" })
    .add();
});

// Direction labels around the rim
directions.forEach((label, i) => {
  const angle = angleFor(i);
  const [lx, ly] = project(angle, radiusMax + 30);
  const cos = Math.cos(angle);
  const align = cos > 0.3 ? "left" : cos < -0.3 ? "right" : "center";
  chart.renderer
    .text(label, lx, ly + Math.sin(angle) * 6 + 5)
    .attr({ align, zIndex: 4 })
    .css({ fontSize: "14px", fontWeight: "600", color: t.ink, fontFamily: "inherit" })
    .add();
});

// Legend: speed bins with a small title
const swatchSize = 14;
const itemGap = 34;
const labelWidths = bins.map((label) => label.length * 8.2);
const legendTitleWidth = SPEED_BIN.length * 8.4 + 22;
const legendTotalWidth =
  legendTitleWidth +
  bins.reduce((sum, _label, i) => sum + swatchSize + 10 + labelWidths[i] + (i < bins.length - 1 ? itemGap : 0), 0);
let cursorX = centerX - legendTotalWidth / 2;
const legendY = chart.plotTop + chart.plotHeight + 62;

chart.renderer
  .text(SPEED_BIN, cursorX, legendY + swatchSize / 2 - 2)
  .attr({ align: "left", zIndex: 5 })
  .css({ fontSize: "15px", fontWeight: "600", color: t.ink, fontFamily: "inherit" })
  .add();
cursorX += legendTitleWidth;

bins.forEach((label, i) => {
  chart.renderer
    .rect(cursorX, legendY - swatchSize / 2, swatchSize, swatchSize, swatchSize / 3)
    .attr({ fill: binColors[i], stroke: t.pageBg, "stroke-width": 1.5, zIndex: 5 })
    .add();
  chart.renderer
    .text(label, cursorX + swatchSize + 10, legendY + swatchSize / 2 - 2)
    .attr({ align: "left", zIndex: 5 })
    .css({ fontSize: "15px", fontWeight: "500", color: t.ink, fontFamily: "inherit" })
    .add();
  cursorX += swatchSize + 10 + labelWidths[i] + itemGap;
});
