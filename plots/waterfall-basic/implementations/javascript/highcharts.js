// anyplot.ai
// waterfall-basic: Basic Waterfall Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STEP = "Step";  // role: category
const AMOUNT = "Amount ($ thousands)";  // role: value

// Data: first row is the start total, last row the end total (its amount is
// the running sum, so null here), every row between is a change
const data = [
  { [STEP]: "Starting Balance", [AMOUNT]: 500 },
  { [STEP]: "Product Revenue", [AMOUNT]: 350 },
  { [STEP]: "Service Revenue", [AMOUNT]: 150 },
  { [STEP]: "COGS", [AMOUNT]: -220 },
  { [STEP]: "Operating Expenses", [AMOUNT]: -180 },
  { [STEP]: "Interest Expense", [AMOUNT]: -30 },
  { [STEP]: "Tax Adjustment", [AMOUNT]: -70 },
  { [STEP]: "Ending Balance", [AMOUNT]: null },
];

// Plot: reads only data and the constants above
// Only the core Highcharts bundle is loaded (no `modules/waterfall.js`), so the
// waterfall is built from stacked `column` series: an invisible "base" series
// floats each visible segment, and a dashed line bridges consecutive totals.
const last = data.length - 1;
const categories = data.map((d) => d[STEP]);
const steps = data.map((d, i) => ({
  type: i === 0 || i === last ? "total" : (d[AMOUNT] ?? 0) >= 0 ? "increase" : "decrease",
  value: d[AMOUNT] ?? 0,
}));

// Running cumulative total after each step; the end total reads its value off
// the running sum.
const cumulative = [];
let running = 0;
steps.forEach((s, i) => {
  if (i === 0) running = s.value;
  else if (s.type === "total") s.value = running;
  else running += s.value;
  cumulative.push(running);
});

const fmtTotal = (v) => `$${v.toLocaleString()}`;
const fmtChange = (v) =>
  v >= 0 ? `+$${v.toLocaleString()}` : `−$${Math.abs(v).toLocaleString()}`;
// Change label plus the running total it leaves the waterfall at.
const fmtChangeWithRunningTotal = (v, cum) => `${fmtChange(v)} → ${fmtTotal(cum)}`;

const baseData = [];
const totalData = [];
const increaseData = [];
const decreaseData = [];

steps.forEach((s, i) => {
  if (s.type === "total") {
    baseData.push(0);
    totalData.push({ y: s.value, custom: { label: fmtTotal(s.value) } });
    increaseData.push(null);
    decreaseData.push(null);
  } else if (s.type === "increase") {
    const prevCum = cumulative[i] - s.value;
    baseData.push(prevCum);
    totalData.push(null);
    increaseData.push({
      y: s.value,
      custom: { label: fmtChangeWithRunningTotal(s.value, cumulative[i]) },
    });
    decreaseData.push(null);
  } else {
    baseData.push(cumulative[i]);
    totalData.push(null);
    increaseData.push(null);
    decreaseData.push({
      y: -s.value,
      custom: { label: fmtChangeWithRunningTotal(s.value, cumulative[i]) },
    });
  }
});

// Height (in axis units) at which the connector between bar i and bar i+1 sits
// — the running total right after bar i, which is also the boundary point the
// two neighbouring columns share.
const connectorLevels = cumulative.slice(0, -1);

function firstShapeArgsAt(chart, index) {
  for (const series of chart.series) {
    const point = series.points[index];
    if (point && point.shapeArgs) return point.shapeArgs;
  }
  return null;
}

Highcharts.chart("container", {
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      render: function () {
        const chart = this;
        if (chart.waterfallConnectors) {
          chart.waterfallConnectors.forEach((el) => el.destroy());
        }
        chart.waterfallConnectors = [];
        const shapeArgs = firstShapeArgsAt(chart, 0);
        if (!shapeArgs) return;
        const halfWidth = shapeArgs.width / 2;
        const xAxis = chart.xAxis[0];
        const yAxis = chart.yAxis[0];
        connectorLevels.forEach((level, i) => {
          const x1 = xAxis.toPixels(i) + halfWidth;
          const x2 = xAxis.toPixels(i + 1) - halfWidth;
          const y = yAxis.toPixels(level);
          const path = chart.renderer
            .path(["M", x1, y, "L", x2, y])
            .attr({
              "stroke-width": 1.5,
              stroke: t.inkSoft,
              dashstyle: "Dash",
              zIndex: 5,
            })
            .add();
          chart.waterfallConnectors.push(path);
        });
      },
    },
  },
  credits: { enabled: false },
  title: {
    text: "waterfall-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Quarterly financial breakdown — starting to ending balance",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: AMOUNT,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    reversedStacks: false,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter: function () {
      return `<b>${this.series.name}</b>: ${this.point.custom.label}`;
    },
  },
  plotOptions: {
    series: { animation: false, stacking: "normal" },
    column: {
      stacking: "normal",
      borderWidth: 0,
      borderRadius: 2,
      pointPadding: 0.08,
      groupPadding: 0.12,
      dataLabels: {
        enabled: true,
        y: -16,
        style: {
          color: t.ink,
          fontSize: "14px",
          fontWeight: "600",
          textOutline: "none",
        },
        formatter: function () {
          return this.point.custom ? this.point.custom.label : null;
        },
      },
    },
  },
  series: [
    {
      name: "Base",
      data: baseData,
      color: "transparent",
      enableMouseTracking: false,
      showInLegend: false,
      dataLabels: { enabled: false },
    },
    {
      name: "Increase",
      data: increaseData,
      color: t.palette[0],
      dataLabels: { verticalAlign: "top", y: -22 },
    },
    {
      name: "Decrease",
      data: decreaseData,
      color: t.palette[4],
      dataLabels: { verticalAlign: "bottom", y: 22 },
    },
    {
      name: "Total",
      data: totalData,
      color: t.ink,
      dataLabels: { style: { color: t.pageBg } },
    },
  ],
});
