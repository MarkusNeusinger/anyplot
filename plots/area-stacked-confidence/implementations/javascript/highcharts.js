// anyplot.ai
// area-stacked-confidence: Stacked Area Chart with Confidence Bands
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: x
const REVENUE = ["Cloud Services", "Hardware", "Professional Services"]; // role: y
const REVENUE_LOWER = ["Cloud Services lower", "Hardware lower", "Professional Services lower"]; // role: y_lower
const REVENUE_UPPER = ["Cloud Services upper", "Hardware upper", "Professional Services upper"]; // role: y_upper
const REVENUE_TITLE = "Revenue ($M)"; // role: extra

// Data: replace this block with your own records, one object per row
// Quarterly revenue forecast by product line, with 90% prediction intervals
// that widen the further out the forecast horizon extends.
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const productLines = [
    { base: 18, growth: 1.3, noise: 1.1 },
    { base: 12, growth: 0.5, noise: 0.9 },
    { base: 8, growth: 0.7, noise: 0.6 },
  ];
  const rows = Array.from({ length: 24 }, (_, i) => ({ [MONTH]: new Date(Date.UTC(2025, i, 1)).toISOString() }));
  productLines.forEach((p, k) => {
    const center = rows.map((_, i) => {
      const wobble = (rand() - 0.5) * 2 * p.noise;
      return Math.round((p.base + p.growth * i + wobble) * 10) / 10;
    });
    rows.forEach((row, i) => {
      const halfWidth = Math.round((1.5 + 0.35 * i + rand() * 1.5) * 10) / 10;
      row[REVENUE[k]] = center[i];
      row[REVENUE_LOWER[k]] = Math.max(0, center[i] - halfWidth);
      row[REVENUE_UPPER[k]] = center[i] + halfWidth;
    });
  });
  return rows;
})();

// Plot: reads only data and the constants above
const timestamps = data.map((d) => new Date(d[MONTH]).getTime());
const months = timestamps;

// One array per product line, aligned with the months
const seriesData = REVENUE.map((name, k) => ({
  name,
  center: data.map((d) => d[name] ?? null),
  lower: data.map((d) => d[REVENUE_LOWER[k]] ?? null),
  upper: data.map((d) => d[REVENUE_UPPER[k]] ?? null),
}));

// Cumulative center value of every series stacked *below* series i. Highcharts
// stacks 'area' series in reverse insertion order (the first series added
// lands on top), so series i's own layer sits on top of every series that
// comes after it in the array: the band for series i must use that same
// base to align with its rendered position (bands follow the same stack
// order as the central values).
const cumulativeBelow = seriesData.map((_, i) =>
  months.map((_, idx) => seriesData.slice(i + 1).reduce((sum, s) => sum + s.center[idx], 0))
);

const centerSeries = seriesData.map((s, i) => ({
  type: "area",
  name: s.name,
  data: s.center.map((v, idx) => [timestamps[idx], v]),
  stack: "revenue",
  stacking: "normal",
  color: t.palette[i],
  fillOpacity: 0.85,
  lineWidth: 2,
  marker: { enabled: false },
}));

const bandSeries = seriesData.flatMap((s, i) => {
  const base = months.map((_, idx) => cumulativeBelow[i][idx] + s.lower[idx]);
  const width = months.map((_, idx) => s.upper[idx] - s.lower[idx]);
  const bandColor = Highcharts.color(t.palette[i]).setOpacity(0.28).get();
  // xAxis.reversedStacks defaults to true, so within a stack the FIRST series
  // added ends up on top: the visible band must be added before its
  // invisible base to land above it, not below.
  return [
    {
      type: "area",
      name: `${s.name} band`,
      data: width.map((v, idx) => [timestamps[idx], v]),
      stack: `band${i}`,
      stacking: "normal",
      color: bandColor,
      fillOpacity: 1,
      lineWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
      marker: { enabled: false },
    },
    {
      type: "area",
      name: `${s.name} band base`,
      data: base.map((v, idx) => [timestamps[idx], v]),
      stack: `band${i}`,
      stacking: "normal",
      color: "transparent",
      fillOpacity: 0,
      lineWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
      marker: { enabled: false },
    },
  ];
});

const legendProxy = {
  type: "area",
  name: "90% prediction interval",
  data: [],
  color: Highcharts.color(t.inkSoft).setOpacity(0.35).get(),
  lineWidth: 0,
  enableMouseTracking: false,
  marker: { enabled: false },
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "area-stacked-confidence · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Quarterly revenue forecast by product line, shaded bands show the 90% prediction interval",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: REVENUE_TITLE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: 0,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    shared: true,
    valueSuffix: "M",
    valueDecimals: 1,
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [...centerSeries, ...bandSeries, legendProxy],
});
