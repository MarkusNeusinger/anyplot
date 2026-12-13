// anyplot.ai
// bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-14

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// Semantic zone colors mapped to Imprint palette
// Fitness-platform convention (grey→blue→green→ochre→red) is a widely-shared
// expectation — the semantic exception in default-style-guide.md applies here.
const Z1_GREY = THEME === "light" ? "#6B6A63" : "#A8A79F"; // Imprint muted
const zoneColors = [
  Z1_GREY,    // Z1 Recovery  — muted grey (lowest intensity)
  "#4467A3",  // Z2 Endurance — Imprint blue (pos 3)
  "#009E73",  // Z3 Aerobic   — Imprint green (pos 1, brand)
  "#BD8233",  // Z4 Threshold — Imprint ochre (pos 4, nearest orange)
  "#AE3030",  // Z5 Maximum   — Imprint red (pos 5, semantic high-effort)
];

// Columns: set these to your data's column names
const ZONE = "Zone";  // role: zone
const ZONE_NAME = "Zone name";  // descriptive label shown with each zone
const MINUTES = "Time (minutes)";  // role: minutes
const HR_LOW = "HR low (bpm)";  // role: hr_low
const HR_HIGH = "HR high (bpm)";  // role: hr_high

// Data: 60-minute tempo run, replace this block with your own records, one object per zone
const data = [
  { [ZONE]: "Z1", [ZONE_NAME]: "Recovery",  [MINUTES]: 8,  [HR_LOW]: null, [HR_HIGH]: 111 },
  { [ZONE]: "Z2", [ZONE_NAME]: "Endurance", [MINUTES]: 22, [HR_LOW]: 111,  [HR_HIGH]: 130 },
  { [ZONE]: "Z3", [ZONE_NAME]: "Aerobic",   [MINUTES]: 15, [HR_LOW]: 130,  [HR_HIGH]: 148 },
  { [ZONE]: "Z4", [ZONE_NAME]: "Threshold", [MINUTES]: 12, [HR_LOW]: 148,  [HR_HIGH]: 167 },
  { [ZONE]: "Z5", [ZONE_NAME]: "Maximum",   [MINUTES]: 3,  [HR_LOW]: 167,  [HR_HIGH]: null },
];

// Plot: reads only data and the constants above
const total = data.reduce((s, d) => s + (d[MINUTES] ?? 0), 0);
const maxMinutes = Math.max(...data.map((d) => d[MINUTES]).filter((v) => v != null));
const zoneKeys = data.map((d) => `${d[ZONE]}\n${d[ZONE_NAME]}`);
const hrRanges = data.map((d) => {
  const lo = d[HR_LOW];
  const hi = d[HR_HIGH];
  if (lo == null && hi == null) return "";
  if (lo == null) return `< ${hi} bpm`;
  if (hi == null) return `> ${lo} bpm`;
  return `${lo}–${hi} bpm`;
});
const colorFor = (i) => zoneColors[i] ?? t.palette[i % t.palette.length];

const barData = data.map((d, i) => ({
  value: d[MINUTES],
  itemStyle: { color: colorFor(i) },
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",

  title: {
    text: "bar-heart-rate-zones · javascript · echarts · anyplot.ai",
    subtext: `60-min Tempo Run  ·  Total: ${total} min  ·  Max HR: 185 bpm`,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },

  tooltip: {
    trigger: "axis",
    axisPointer: { type: "none" },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) => {
      const idx = params[0].dataIndex;
      return (
        `<b>${zoneKeys[idx].replace(/\n/g, " ")}</b><br/>` +
        `Duration: <b>${data[idx][MINUTES]} min</b><br/>` +
        `HR range: ${hrRanges[idx]}`
      );
    },
  },

  grid: {
    left: 90,
    right: 60,
    top: 118,
    bottom: 165,
  },

  xAxis: {
    type: "category",
    data: zoneKeys,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      lineHeight: 21,
      margin: 14,
      // Add HR boundary range as a third line below zone name
      formatter: (value, index) => `${value}\n{hr|${hrRanges[index]}}`,
      rich: {
        hr: { color: t.inkSoft, fontSize: 13, align: "center" },
      },
    },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    name: MINUTES,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 15 },
    min: 0,
    max: Math.ceil(maxMinutes * 1.2),
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: "{value}",
    },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    {
      type: "bar",
      data: barData,
      barWidth: "52%",
      itemStyle: { borderRadius: [4, 4, 0, 0] },
      label: {
        show: true,
        position: "top",
        formatter: (params) => `${params.value} min`,
        color: t.ink,
        fontSize: 16,
        fontWeight: "bold",
        distance: 8,
      },
      // Highlight the top two zones as the high-intensity tempo-run signature
      markArea: {
        silent: true,
        data: zoneKeys.length >= 2 ? [
          [
            {
              xAxis: zoneKeys[zoneKeys.length - 2],
              itemStyle: {
                color: THEME === "light"
                  ? "rgba(174, 48, 48, 0.07)"
                  : "rgba(174, 48, 48, 0.13)",
              },
              label: {
                show: true,
                formatter: "High Intensity",
                position: "insideTop",
                color: t.inkSoft,
                fontSize: 13,
                fontStyle: "italic",
                distance: 8,
              },
            },
            { xAxis: zoneKeys[zoneKeys.length - 1] },
          ],
        ] : [],
      },
    },
  ],
});
