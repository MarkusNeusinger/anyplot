// anyplot.ai
// bar-stacked: Stacked Bar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: category
const PRODUCT = "Product line"; // role: component
const REVENUE = "Revenue ($K)"; // role: value

// Data: monthly SaaS revenue composition by product line ($K)
const data = [
  { [MONTH]: "Jan", [PRODUCT]: "Subscriptions", [REVENUE]: 20 },
  { [MONTH]: "Feb", [PRODUCT]: "Subscriptions", [REVENUE]: 25 },
  { [MONTH]: "Mar", [PRODUCT]: "Subscriptions", [REVENUE]: 30 },
  { [MONTH]: "Apr", [PRODUCT]: "Subscriptions", [REVENUE]: 36 },
  { [MONTH]: "May", [PRODUCT]: "Subscriptions", [REVENUE]: 42 },
  { [MONTH]: "Jun", [PRODUCT]: "Subscriptions", [REVENUE]: 50 },
  { [MONTH]: "Jan", [PRODUCT]: "Software", [REVENUE]: 58 },
  { [MONTH]: "Feb", [PRODUCT]: "Software", [REVENUE]: 62 },
  { [MONTH]: "Mar", [PRODUCT]: "Software", [REVENUE]: 65 },
  { [MONTH]: "Apr", [PRODUCT]: "Software", [REVENUE]: 70 },
  { [MONTH]: "May", [PRODUCT]: "Software", [REVENUE]: 74 },
  { [MONTH]: "Jun", [PRODUCT]: "Software", [REVENUE]: 78 },
  { [MONTH]: "Jan", [PRODUCT]: "Services", [REVENUE]: 30 },
  { [MONTH]: "Feb", [PRODUCT]: "Services", [REVENUE]: 32 },
  { [MONTH]: "Mar", [PRODUCT]: "Services", [REVENUE]: 35 },
  { [MONTH]: "Apr", [PRODUCT]: "Services", [REVENUE]: 33 },
  { [MONTH]: "May", [PRODUCT]: "Services", [REVENUE]: 38 },
  { [MONTH]: "Jun", [PRODUCT]: "Services", [REVENUE]: 40 },
  { [MONTH]: "Jan", [PRODUCT]: "Hardware", [REVENUE]: 42 },
  { [MONTH]: "Feb", [PRODUCT]: "Hardware", [REVENUE]: 45 },
  { [MONTH]: "Mar", [PRODUCT]: "Hardware", [REVENUE]: 40 },
  { [MONTH]: "Apr", [PRODUCT]: "Hardware", [REVENUE]: 48 },
  { [MONTH]: "May", [PRODUCT]: "Hardware", [REVENUE]: 44 },
  { [MONTH]: "Jun", [PRODUCT]: "Hardware", [REVENUE]: 50 },
];

// Plot: reads only data and the constants above
const months = [...new Set(data.map((d) => d[MONTH]))];
const products = [...new Set(data.map((d) => d[PRODUCT]))];
const valueAt = (month, product) =>
  data.find((d) => d[MONTH] === month && d[PRODUCT] === product)?.[REVENUE] ??
  null;
const columns = products.map((p) => months.map((m) => valueAt(m, p)));
const totals = months.map((_, i) =>
  columns.reduce((sum, col) => sum + (col[i] ?? 0), 0)
);
const avgTotal = Math.round(totals.reduce((a, b) => a + b, 0) / totals.length);
const subs = columns[0];
const subsFirst = subs[0];
const subsLast = subs[subs.length - 1];
const showGrowth = months.length > 1 && !!subsFirst && subsLast != null;
const subsGrowthPct = showGrowth
  ? Math.round(((subsLast - subsFirst) / subsFirst) * 100)
  : 0;
const growthText = `${subsGrowthPct < 0 ? "\u2212" : "+"}${Math.abs(
  subsGrowthPct
)}%\nvs ${months[0]}`;

const chart = echarts.init(document.getElementById("container"));

const titleText =
  "Monthly SaaS Revenue by Product Line · bar-stacked · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / titleText.length));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: titleText,
    left: "center",
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    top: 70,
    data: products,
    selectedMode: false,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "shadow" },
    formatter: (params) => {
      const idx = params[0].dataIndex;
      const total = totals[idx];
      const rows = params
        .filter((p) => p.seriesName !== "Total" && p.value != null)
        .map(
          (p) =>
            `${p.marker} ${p.seriesName}: $${p.value}K (${Math.round(
              (p.value / total) * 100
            )}%)`
        )
        .join("<br/>");
      return `<strong>${months[idx]}</strong><br/>${rows}<br/><strong>Total: $${total}K</strong>`;
    },
  },
  grid: { left: 90, right: 60, top: 130, bottom: 70 },
  xAxis: {
    type: "category",
    data: months,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: REVENUE,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    ...products.map((name, i) => ({
      name,
      type: "bar",
      stack: "revenue",
      barWidth: "55%",
      data: columns[i],
      // Rounded top corners on the topmost stack segment only.
      ...(i === products.length - 1 && {
        itemStyle: { borderRadius: [6, 6, 0, 0] },
      }),
      // Call out the fastest-growing component on the final bar.
      ...(i === 0 && {
        label: {
          show: true,
          position: "inside",
          color: "#1A1A17",
          fontSize: 16,
          fontWeight: 700,
          lineHeight: 20,
          formatter: (params) =>
            showGrowth && params.dataIndex === months.length - 1
              ? growthText
              : "",
        },
      }),
    })),
    {
      name: "Total",
      type: "bar",
      stack: "revenue",
      data: months.map(() => 0),
      itemStyle: { color: "transparent" },
      label: {
        show: true,
        position: "top",
        color: t.ink,
        fontSize: 15,
        fontWeight: 500,
        formatter: (params) => totals[params.dataIndex],
      },
      tooltip: { show: false },
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: {
          color: t.inkSoft,
          fontSize: 16,
          backgroundColor: t.pageBg,
          padding: [2, 6],
          formatter: `Avg total: $${avgTotal}K`,
          // Start of the line sits above the shorter January stack, clear of the bars.
          position: "insideStartTop",
        },
        data: [{ yAxis: avgTotal }],
      },
    },
  ],
});
