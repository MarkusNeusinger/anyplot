// anyplot.ai
// area-stacked-percent: 100% Stacked Area Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Quarter";  // role: time
const PROVIDER = "Provider";  // role: category
const SPEND = "Spend ($M)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [QUARTER]: "2022 Q1", [PROVIDER]: "Cascade Cloud", [SPEND]: 820 }, { [QUARTER]: "2022 Q1", [PROVIDER]: "Meridian Cloud", [SPEND]: 640 }, { [QUARTER]: "2022 Q1", [PROVIDER]: "Nimbus Systems", [SPEND]: 510 }, { [QUARTER]: "2022 Q1", [PROVIDER]: "Anchorpoint", [SPEND]: 300 }, { [QUARTER]: "2022 Q1", [PROVIDER]: "Other providers", [SPEND]: 230 },
  { [QUARTER]: "2022 Q2", [PROVIDER]: "Cascade Cloud", [SPEND]: 880 }, { [QUARTER]: "2022 Q2", [PROVIDER]: "Meridian Cloud", [SPEND]: 690 }, { [QUARTER]: "2022 Q2", [PROVIDER]: "Nimbus Systems", [SPEND]: 520 }, { [QUARTER]: "2022 Q2", [PROVIDER]: "Anchorpoint", [SPEND]: 310 }, { [QUARTER]: "2022 Q2", [PROVIDER]: "Other providers", [SPEND]: 220 },
  { [QUARTER]: "2022 Q3", [PROVIDER]: "Cascade Cloud", [SPEND]: 930 }, { [QUARTER]: "2022 Q3", [PROVIDER]: "Meridian Cloud", [SPEND]: 730 }, { [QUARTER]: "2022 Q3", [PROVIDER]: "Nimbus Systems", [SPEND]: 540 }, { [QUARTER]: "2022 Q3", [PROVIDER]: "Anchorpoint", [SPEND]: 300 }, { [QUARTER]: "2022 Q3", [PROVIDER]: "Other providers", [SPEND]: 210 },
  { [QUARTER]: "2022 Q4", [PROVIDER]: "Cascade Cloud", [SPEND]: 1010 }, { [QUARTER]: "2022 Q4", [PROVIDER]: "Meridian Cloud", [SPEND]: 760 }, { [QUARTER]: "2022 Q4", [PROVIDER]: "Nimbus Systems", [SPEND]: 560 }, { [QUARTER]: "2022 Q4", [PROVIDER]: "Anchorpoint", [SPEND]: 310 }, { [QUARTER]: "2022 Q4", [PROVIDER]: "Other providers", [SPEND]: 200 },
  { [QUARTER]: "2023 Q1", [PROVIDER]: "Cascade Cloud", [SPEND]: 1080 }, { [QUARTER]: "2023 Q1", [PROVIDER]: "Meridian Cloud", [SPEND]: 790 }, { [QUARTER]: "2023 Q1", [PROVIDER]: "Nimbus Systems", [SPEND]: 590 }, { [QUARTER]: "2023 Q1", [PROVIDER]: "Anchorpoint", [SPEND]: 300 }, { [QUARTER]: "2023 Q1", [PROVIDER]: "Other providers", [SPEND]: 190 },
  { [QUARTER]: "2023 Q2", [PROVIDER]: "Cascade Cloud", [SPEND]: 1160 }, { [QUARTER]: "2023 Q2", [PROVIDER]: "Meridian Cloud", [SPEND]: 810 }, { [QUARTER]: "2023 Q2", [PROVIDER]: "Nimbus Systems", [SPEND]: 610 }, { [QUARTER]: "2023 Q2", [PROVIDER]: "Anchorpoint", [SPEND]: 290 }, { [QUARTER]: "2023 Q2", [PROVIDER]: "Other providers", [SPEND]: 180 },
  { [QUARTER]: "2023 Q3", [PROVIDER]: "Cascade Cloud", [SPEND]: 1230 }, { [QUARTER]: "2023 Q3", [PROVIDER]: "Meridian Cloud", [SPEND]: 830 }, { [QUARTER]: "2023 Q3", [PROVIDER]: "Nimbus Systems", [SPEND]: 640 }, { [QUARTER]: "2023 Q3", [PROVIDER]: "Anchorpoint", [SPEND]: 280 }, { [QUARTER]: "2023 Q3", [PROVIDER]: "Other providers", [SPEND]: 170 },
  { [QUARTER]: "2023 Q4", [PROVIDER]: "Cascade Cloud", [SPEND]: 1310 }, { [QUARTER]: "2023 Q4", [PROVIDER]: "Meridian Cloud", [SPEND]: 850 }, { [QUARTER]: "2023 Q4", [PROVIDER]: "Nimbus Systems", [SPEND]: 670 }, { [QUARTER]: "2023 Q4", [PROVIDER]: "Anchorpoint", [SPEND]: 270 }, { [QUARTER]: "2023 Q4", [PROVIDER]: "Other providers", [SPEND]: 160 },
  { [QUARTER]: "2024 Q1", [PROVIDER]: "Cascade Cloud", [SPEND]: 1390 }, { [QUARTER]: "2024 Q1", [PROVIDER]: "Meridian Cloud", [SPEND]: 860 }, { [QUARTER]: "2024 Q1", [PROVIDER]: "Nimbus Systems", [SPEND]: 710 }, { [QUARTER]: "2024 Q1", [PROVIDER]: "Anchorpoint", [SPEND]: 260 }, { [QUARTER]: "2024 Q1", [PROVIDER]: "Other providers", [SPEND]: 150 },
  { [QUARTER]: "2024 Q2", [PROVIDER]: "Cascade Cloud", [SPEND]: 1470 }, { [QUARTER]: "2024 Q2", [PROVIDER]: "Meridian Cloud", [SPEND]: 870 }, { [QUARTER]: "2024 Q2", [PROVIDER]: "Nimbus Systems", [SPEND]: 750 }, { [QUARTER]: "2024 Q2", [PROVIDER]: "Anchorpoint", [SPEND]: 250 }, { [QUARTER]: "2024 Q2", [PROVIDER]: "Other providers", [SPEND]: 140 },
  { [QUARTER]: "2024 Q3", [PROVIDER]: "Cascade Cloud", [SPEND]: 1540 }, { [QUARTER]: "2024 Q3", [PROVIDER]: "Meridian Cloud", [SPEND]: 880 }, { [QUARTER]: "2024 Q3", [PROVIDER]: "Nimbus Systems", [SPEND]: 790 }, { [QUARTER]: "2024 Q3", [PROVIDER]: "Anchorpoint", [SPEND]: 240 }, { [QUARTER]: "2024 Q3", [PROVIDER]: "Other providers", [SPEND]: 130 },
  { [QUARTER]: "2024 Q4", [PROVIDER]: "Cascade Cloud", [SPEND]: 1610 }, { [QUARTER]: "2024 Q4", [PROVIDER]: "Meridian Cloud", [SPEND]: 890 }, { [QUARTER]: "2024 Q4", [PROVIDER]: "Nimbus Systems", [SPEND]: 830 }, { [QUARTER]: "2024 Q4", [PROVIDER]: "Anchorpoint", [SPEND]: 230 }, { [QUARTER]: "2024 Q4", [PROVIDER]: "Other providers", [SPEND]: 120 },
];

// Plot: reads only data and the constants above
const quarters = [...new Set(data.map((d) => d[QUARTER]))];
const providers = [...new Set(data.map((d) => d[PROVIDER]))];

// Spend per provider and quarter (null where a row is missing), and each quarter's total
const spendOf = (name, q) =>
  data.find((d) => d[QUARTER] === q && d[PROVIDER] === name)?.[SPEND] ?? null;
const totals = quarters.map((q) =>
  providers.reduce((sum, name) => sum + (spendOf(name, q) ?? 0), 0)
);
const sharePct = {};
providers.forEach((name) => {
  sharePct[name] = quarters.map((q, i) => {
    const v = spendOf(name, q);
    return v == null ? null : (100 * v) / totals[i];
  });
});

// Give each band a little depth: a vertical gradient fill (richer near the
// band's own boundary, softer toward the stack) instead of a flat opacity.
function hexToRgba(hex, alpha) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
}
function bandGradient(hex) {
  return new echarts.graphic.LinearGradient(0, 0, 0, 1, [
    { offset: 0, color: hexToRgba(hex, 0.92) },
    { offset: 1, color: hexToRgba(hex, 0.6) },
  ]);
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Cloud Spend Share · area-stacked-percent · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 20, fontWeight: 500 },
  },
  grid: { left: 90, right: 40, top: 130, bottom: 110 },
  legend: {
    top: 68,
    left: "center",
    icon: "roundRect",
    itemWidth: 16,
    itemHeight: 10,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: {
    trigger: "axis",
    valueFormatter: (v) => (v == null ? "–" : `${Math.round(v * 10) / 10}% of spend`),
  },
  xAxis: {
    type: "category",
    data: quarters,
    boundaryGap: false,
    axisLabel: { color: t.inkSoft, fontSize: 14, rotate: 30 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: 100,
    interval: 20,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: providers.map((name, i) => ({
    id: name,
    name,
    type: "line",
    stack: "share",
    areaStyle: { color: bandGradient(t.palette[i % t.palette.length]), opacity: 0.9 },
    lineStyle: { width: 1, color: t.pageBg },
    showSymbol: false,
    emphasis: { focus: "series" },
    data: sharePct[name],
  })),
});

// Legend click: re-normalize the shares among the providers still shown, so the
// stack keeps filling 0-100% instead of leaving a gap (the picture is unchanged
// while every provider is selected)
chart.on("legendselectchanged", (e) => {
  const shown = providers.filter((name) => e.selected[name]);
  const shownTotals = quarters.map((q) =>
    shown.reduce((sum, name) => sum + (spendOf(name, q) ?? 0), 0)
  );
  chart.setOption({
    series: providers.map((name) => ({
      id: name,
      data: quarters.map((q, i) => {
        const v = spendOf(name, q);
        return v == null || !shownTotals[i] ? null : (100 * v) / shownTotals[i];
      }),
    })),
  });
});
