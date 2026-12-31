// anyplot.ai
// bullet-basic: Basic Bullet Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LABEL = "Region";  // role: label
const ACTUAL = "Attainment (% of quota)";  // role: actual
const TARGET = "Target (% of quota)";  // role: target
const RANGES = ["Poor", "Satisfactory", "Good"];  // role: range_

// Data: replace this block with your own records, one object per row. Each
// region carries its own target and the ascending upper limits of its bands.
const data = [
  { [LABEL]: "North America", [ACTUAL]: 92, [TARGET]: 100, [RANGES[0]]: 60, [RANGES[1]]: 85, [RANGES[2]]: 140 },
  { [LABEL]: "EMEA", [ACTUAL]: 68, [TARGET]: 90, [RANGES[0]]: 50, [RANGES[1]]: 75, [RANGES[2]]: 140 },
  { [LABEL]: "APAC", [ACTUAL]: 118, [TARGET]: 105, [RANGES[0]]: 65, [RANGES[1]]: 90, [RANGES[2]]: 140 },
  { [LABEL]: "LATAM", [ACTUAL]: 54, [TARGET]: 80, [RANGES[0]]: 45, [RANGES[1]]: 70, [RANGES[2]]: 140 },
  { [LABEL]: "Global Digital", [ACTUAL]: 101, [TARGET]: 95, [RANGES[0]]: 55, [RANGES[1]]: 85, [RANGES[2]]: 140 },
];

// Plot: reads only data and the constants above
// Grayscale range-band shading (Stephen Few convention): darkest for the
// first (lowest) band, lightening outward so the actual bar and target marker
// stay the visual focus.
const bandOpacity = (i) => 0.3 - (0.22 * i) / Math.max(RANGES.length - 1, 1);
const bandSeries = RANGES.map((name, i) => ({
  name,
  // Stacked segment width: this limit minus the previous one.
  data: data.map((d) => (d[name] == null ? null : d[name] - (i === 0 ? 0 : d[RANGES[i - 1]] ?? 0))),
  color: Highcharts.color(t.ink).setOpacity(bandOpacity(i)).get("rgba"),
  stacking: "normal",
}));
const axisMax = Math.max(
  ...data.flatMap((d) => [d[ACTUAL], d[TARGET], ...RANGES.map((name) => d[name])]).filter((v) => v != null),
);

// Custom symbol: a thin vertical tick, perpendicular to the horizontal bars,
// marking the target — built from core Highcharts primitives (no add-on
// module needed for a bullet-chart target marker).
Highcharts.SVGRenderer.prototype.symbols.targettick = function (x, y, w, h) {
  const cx = x + w / 2;
  return ["M", cx, y, "L", cx, y + h, "Z"];
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bullet-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Quarterly quota attainment by sales region",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: data.map((d) => d[LABEL]),
    reversed: true,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: 0,
    max: axisMax,
    tickInterval: 20,
    reversedStacks: false,
    title: {
      text: "% of Quarterly Quota",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value}%",
    },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      const row = data[this.point.index];
      const name = this.series.name;
      const band = RANGES.indexOf(name);
      let detail = `${name}: ${row[ACTUAL]}%`;
      if (name === "Target") detail = `Target: ${row[TARGET]}%`;
      else if (band >= 0) detail = `${name}: ${band === 0 ? 0 : row[RANGES[band - 1]]} to ${row[name]}%`;
      return `<b>${row[LABEL]}</b><br/>${detail}`;
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false, pointPadding: 0.08, groupPadding: 0.12 },
    bar: { borderWidth: 0 },
  },
  series: [
    ...bandSeries,
    {
      name: "Actual",
      type: "bar",
      data: data.map((d) => d[ACTUAL]),
      color: t.palette[0],
      pointWidth: 22,
      grouping: false,
      dataLabels: {
        enabled: true,
        format: "{y}%",
        style: {
          color: t.ink,
          fontSize: "14px",
          fontWeight: "600",
          textOutline: "none",
        },
      },
    },
    {
      name: "Target",
      type: "scatter",
      data: data.map((d, i) => ({ x: i, y: d[TARGET] })),
      marker: {
        symbol: "targettick",
        radius: 16,
        fillColor: "transparent",
        lineColor: t.ink,
        lineWidth: 3,
      },
    },
  ],
});
