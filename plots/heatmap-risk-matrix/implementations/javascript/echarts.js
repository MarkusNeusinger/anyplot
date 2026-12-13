// anyplot.ai
// heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const IMPACT_LEVELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"];
const LIKELIHOOD_LEVELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost Certain"];
// Jitter offsets that separate risks sharing a cell, by number of risks in the cell
const JITTER_PATTERNS = {
  1: [[0, 0]],
  2: [[-0.22, 0], [0.22, 0]],
  3: [[-0.22, -0.18], [0.22, -0.18], [0, 0.22]],
  4: [[-0.2, -0.2], [0.2, -0.2], [-0.2, 0.2], [0.2, 0.2]],
};
// Zone colors — Imprint semantic palette: green=low → amber=medium → ochre=high → red=critical
const ZONE_COLORS = ["#009E73", "#DDCC77", "#BD8233", "#AE3030"];

// Columns: set these to your data's column names
const RISK = "Risk";  // role: risk_name
const LIKELIHOOD = "Likelihood";  // role: likelihood
const IMPACT = "Impact";  // role: impact

// Data: replace this block with your own records, one object per row
// IT infrastructure project — 12 identified risks
const data = [
  { [RISK]: "Data Breach",       [LIKELIHOOD]: 3, [IMPACT]: 5 },
  { [RISK]: "Staff Attrition",   [LIKELIHOOD]: 4, [IMPACT]: 3 },
  { [RISK]: "Budget Overrun",    [LIKELIHOOD]: 3, [IMPACT]: 4 },
  { [RISK]: "Scope Creep",       [LIKELIHOOD]: 5, [IMPACT]: 3 },
  { [RISK]: "Vendor Failure",    [LIKELIHOOD]: 2, [IMPACT]: 4 },
  { [RISK]: "Ransomware",        [LIKELIHOOD]: 2, [IMPACT]: 5 },
  { [RISK]: "Reg. Compliance",   [LIKELIHOOD]: 3, [IMPACT]: 3 },
  { [RISK]: "Integration Fault", [LIKELIHOOD]: 4, [IMPACT]: 4 },
  { [RISK]: "Natural Disaster",  [LIKELIHOOD]: 1, [IMPACT]: 5 },
  { [RISK]: "API Deprecation",   [LIKELIHOOD]: 4, [IMPACT]: 2 },
  { [RISK]: "Market Shift",      [LIKELIHOOD]: 3, [IMPACT]: 2 },
  { [RISK]: "Phishing Attack",   [LIKELIHOOD]: 5, [IMPACT]: 2 },
];

// Plot: reads only data and the constants above
// 5×5 background risk-score grid: [impact_idx, likelihood_idx, score]
const heatmapData = [];
for (let l = 0; l < LIKELIHOOD_LEVELS.length; l++) {
  for (let i = 0; i < IMPACT_LEVELS.length; i++) {
    const score = (i + 1) * (l + 1);
    // the light amber Medium cells take dark ink; the other zones keep cream
    const onAmber = score >= 5 && score <= 9;
    heatmapData.push({
      value: [i, l, score],
      label: onAmber ? { color: "#1A1A17", textShadowBlur: 0 } : {},
    });
  }
}

const cellKey = (d) => `${d[IMPACT]},${d[LIKELIHOOD]}`;
const cellGroups = {};
data.forEach((d) => {
  (cellGroups[cellKey(d)] ??= []).push(d);
});

const scatterData = data.map((d) => {
  const group = cellGroups[cellKey(d)];
  const count = Math.min(group.length, 4);
  const [jx, jy] = JITTER_PATTERNS[count][group.indexOf(d)] || [0, 0];
  return { value: [d[IMPACT] - 1 + jx, d[LIKELIHOOD] - 1 + jy], name: d[RISK] };
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",

  title: {
    text: "heatmap-risk-matrix · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "600" },
  },

  visualMap: {
    type: "piecewise",
    seriesIndex: [0],
    pieces: [
      { min: 1,  max: 4,  label: "Low 1–4",        color: ZONE_COLORS[0] },
      { min: 5,  max: 9,  label: "Medium 5–9",      color: ZONE_COLORS[1] },
      { min: 10, max: 19, label: "High 10–16",      color: ZONE_COLORS[2] },
      { min: 20, max: 25, label: "Critical 20–25",  color: ZONE_COLORS[3] },
    ],
    orient: "horizontal",
    left: "center",
    bottom: 30,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 22,
    itemHeight: 22,
    itemGap: 24,
  },

  grid: {
    left: 180,
    right: 50,
    top: 88,
    bottom: 178,
    containLabel: false,
  },

  xAxis: {
    type: "category",
    data: IMPACT_LEVELS,
    name: IMPACT.toUpperCase(),
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.ink, fontSize: 16, fontWeight: "700" },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
    axisTick: { show: false },
  },

  yAxis: {
    type: "category",
    data: LIKELIHOOD_LEVELS,
    name: LIKELIHOOD.toUpperCase(),
    nameLocation: "middle",
    nameGap: 135,
    nameTextStyle: { color: t.ink, fontSize: 16, fontWeight: "700" },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
    axisTick: { show: false },
  },

  series: [
    {
      name: "Risk Score",
      type: "heatmap",
      data: heatmapData,
      itemStyle: {
        borderWidth: 4,
        borderColor: t.pageBg,
      },
      emphasis: { disabled: true },
      label: {
        show: true,
        formatter: params => params.value[2],
        fontSize: 16,
        fontWeight: "700",
        color: "#F0EFE8",
        textShadowColor: "rgba(26,26,23,0.7)",
        textShadowBlur: 5,
        offset: [0, 50],
      },
    },
    {
      name: "Risks",
      type: "scatter",
      data: scatterData,
      symbolSize: 15,
      itemStyle: {
        color: t.ink,
        borderColor: t.pageBg,
        borderWidth: 2,
      },
      label: {
        show: true,
        formatter: params => params.name,
        position: "top",
        distance: 8,
        color: t.ink,
        fontSize: 13,
        fontWeight: "600",
        backgroundColor: t.elevatedBg,
        padding: [3, 6, 3, 6],
        borderRadius: 3,
      },
      emphasis: { disabled: true },
    },
  ],
});
