// anyplot.ai
// bifurcation-basic: Bifurcation Diagram for Dynamical Systems
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0]; // #009E73 — Imprint palette position 1 (first series)

// Constants: period-doubling thresholds of the logistic map. Labels sit at
// alternating ends of their lines so the three closely spaced ones near the
// onset of chaos (3.449 / 3.544 / 3.5699) don't crowd each other.
const BIFURCATIONS = [
  { at: 3.0, text: "period-2", position: "insideStartTop" },
  { at: 3.449, text: "period-4", position: "insideEndBottom" },
  { at: 3.544, text: "period-8", position: "insideStartTop" },
  { at: 3.5699, text: "chaos", position: "insideEndBottom" },
];

// Columns: set these to your data's column names
const PARAMETER = "Growth rate  r"; // role: parameter
const STATE = "Long-term state  x"; // role: state

// Data: replace this block with your own records, one object per row.
// Logistic map x(n+1) = r * x(n) * (1 - x(n)): for each r, iterate, discard the
// transient and keep the long-term orbit. Deterministic — no RNG needed.
const data = [];
{
  const R_MIN = 2.5;
  const R_MAX = 4.0;
  const R_STEPS = 1500; // parameter resolution across [2.5, 4.0]
  const TRANSIENT = 300; // iterations discarded before the orbit settles
  const KEEP = 100; // long-term state values recorded per r
  for (let i = 0; i < R_STEPS; i++) {
    const r = R_MIN + ((R_MAX - R_MIN) * i) / (R_STEPS - 1);
    let x = 0.5;
    for (let n = 0; n < TRANSIENT; n++) {
      x = r * x * (1 - x);
    }
    for (let n = 0; n < KEEP; n++) {
      x = r * x * (1 - x);
      data.push({ [PARAMETER]: r, [STATE]: x });
    }
  }
}

// Plot: reads only data and the constants above
const params = data.map((d) => d[PARAMETER]).filter((v) => v != null);
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "bifurcation-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },
  grid: { left: 92, right: 56, top: 96, bottom: 84 },
  xAxis: {
    type: "value",
    min: params.reduce((a, b) => Math.min(a, b)),
    max: params.reduce((a, b) => Math.max(a, b)),
    name: PARAMETER,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: 1, // the logistic map's state space
    name: STATE,
    nameLocation: "middle",
    nameGap: 56,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "scatter",
      data: data.map((d) => [d[PARAMETER], d[STATE]]),
      symbolSize: 1.1, // very small points → density-based visualization
      large: true, // optimised path for the 150k-point cloud
      largeThreshold: 2000,
      progressive: 0, // draw all points in one pass so the screenshot is complete
      itemStyle: { color: BRAND, opacity: 0.34 },
      markLine: {
        symbol: "none",
        silent: true,
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.4, opacity: 0.7 },
        label: { color: t.inkSoft, fontSize: 16 },
        data: BIFURCATIONS.map((b) => ({
          xAxis: b.at,
          label: { formatter: b.text, position: b.position },
        })),
      },
    },
  ],
});
