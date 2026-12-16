// anyplot.ai
// bar-stacked-labeled: Stacked Bar Chart with Total Labels
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Quarter"; // role: category
const PRODUCT_LINE = "Product line"; // role: component
const REVENUE = "Revenue ($M)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Hardware", [REVENUE]: 41 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Hardware", [REVENUE]: 38 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Hardware", [REVENUE]: 44 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Hardware", [REVENUE]: 51 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Software", [REVENUE]: 27 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Software", [REVENUE]: 32 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Software", [REVENUE]: 35 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Software", [REVENUE]: 39 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Services", [REVENUE]: 18 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Services", [REVENUE]: 21 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Services", [REVENUE]: 19 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Services", [REVENUE]: 24 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Support", [REVENUE]: 11 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Support", [REVENUE]: 14 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Support", [REVENUE]: 13 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Support", [REVENUE]: 16 },
];

// Plot: reads only data and the constants above
const quarters = [...new Set(data.map((d) => d[QUARTER]))];
const lines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
const valueOf = (q, line) =>
  data.find((d) => d[QUARTER] === q && d[PRODUCT_LINE] === line)?.[REVENUE] ?? null;
const totals = quarters.map((q) =>
  lines.reduce((sum, line) => sum + (valueOf(q, line) ?? 0), 0),
);

// The strongest quarter (highest stacked total) anchors the storytelling
// emphasis below: a soft highlight band plus a bolder, brand-green total
// label draw the eye straight to it.
const peakIndex = totals.indexOf(Math.max(...totals));
const peakQuarter = quarters[peakIndex];
const peakValues = lines.map((line) => valueOf(peakQuarter, line) ?? -Infinity);
const leader = lines[peakValues.indexOf(Math.max(...peakValues))];
const climbs = totals.every((v, i) => i === 0 || v > totals[i - 1]);
const subtitle =
  peakQuarter +
  " leads at $" +
  Math.max(...peakValues) +
  "M in " +
  leader +
  (climbs ? " — total revenue climbs every quarter" : "");
const peakBand = Highcharts.color(t.palette[0]).setOpacity(0.08).get();

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-stacked-labeled · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "27px", fontWeight: "700" },
  },
  subtitle: {
    text: subtitle,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: quarters,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotBands: [
      {
        from: peakIndex - 0.5,
        to: peakIndex + 0.5,
        color: peakBand,
      },
    ],
  },
  yAxis: {
    title: {
      text: REVENUE,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    endOnTick: false,
    maxPadding: 0.14,
    stackLabels: {
      enabled: true,
      useHTML: true,
      style: { textOutline: "none" },
      formatter: function () {
        const isPeak = this.x === peakIndex;
        const color = isPeak ? t.palette[0] : t.ink;
        const fontSize = isPeak ? "19px" : "17px";
        return (
          '<span style="color:' +
          color +
          ";font-size:" +
          fontSize +
          ';font-weight:700;">$' +
          this.total +
          "M</span>"
        );
      },
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    column: {
      borderWidth: 0,
      borderRadius: 2,
      stacking: "normal",
      pointPadding: 0.08,
      groupPadding: 0.14,
    },
  },
  series: lines.map((line) => ({
    name: line,
    data: quarters.map((q) => valueOf(q, line)),
  })),
});
