// anyplot.ai
// bar-stacked-labeled: Stacked Bar Chart with Total Labels
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Quarter"; // role: category
const SERVICE = "Service"; // role: component
const SPEND = "Spend ($K)"; // role: value

// Data: replace this block with your own records, one object per row
const quarterNames = ["2023 Q1", "2023 Q2", "2023 Q3", "2023 Q4", "2024 Q1", "2024 Q2"];
const spendByService = {
  Compute: [180, 195, 210, 225, 240, 258],
  Storage: [90, 95, 102, 110, 118, 125],
  Networking: [45, 48, 52, 58, 62, 67],
  Database: [65, 70, 75, 82, 88, 95],
};
const data = Object.entries(spendByService).flatMap(([service, values]) =>
  values.map((value, i) => ({ [QUARTER]: quarterNames[i], [SERVICE]: service, [SPEND]: value }))
);

// Plot: reads only data and the constants above
const quarters = [...new Set(data.map((d) => d[QUARTER]))];
const services = [...new Set(data.map((d) => d[SERVICE]))];
const valueOf = (quarter, service) =>
  data.find((d) => d[QUARTER] === quarter && d[SERVICE] === service)?.[SPEND] ?? null;
const totals = quarters.map((q) =>
  services.reduce((sum, service) => sum + (valueOf(q, service) ?? 0), 0)
);
const yAxisMax = Math.ceil((Math.max(...totals) * 1.15) / 100) * 100;

const title = "Cloud Spend · bar-stacked-labeled · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    data: services,
    top: 76,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 18,
    itemHeight: 14,
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "shadow" },
    valueFormatter: (value) => `$${value}K`,
  },
  grid: { left: 110, right: 60, top: 150, bottom: 70, containLabel: false },
  xAxis: {
    type: "category",
    data: quarters,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: SPEND,
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    max: yAxisMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    ...services.map((service) => ({
      name: service,
      type: "bar",
      stack: "spend",
      barWidth: "56%",
      data: quarters.map((q) => valueOf(q, service)),
    })),
    {
      name: "Total",
      type: "bar",
      stack: "spend",
      data: totals.map((_, i) =>
        i === totals.length - 1 ? { value: 0, label: { fontSize: 24 } } : 0
      ),
      itemStyle: { color: "transparent" },
      silent: true,
      tooltip: { show: false },
      label: {
        show: true,
        position: "top",
        distance: 14,
        color: t.ink,
        fontSize: 19,
        fontWeight: "bold",
        formatter: (params) => `$${totals[params.dataIndex]}K`,
      },
    },
  ],
});
