// anyplot.ai
// cat-box-strip: Box Plot with Strip Overlay
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// --- Deterministic PRNG (LCG) + Box-Muller gaussian -------------------------
let seed = 42;
function lcg() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function gaussian(mean, std) {
  const u1 = Math.max(lcg(), 1e-12);
  const u2 = lcg();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}

// --- Box-plot summary stats (Tukey whiskers, 1.5x IQR fence) ---------------
function boxStats(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const quantile = (p) => {
    const pos = (sorted.length - 1) * p;
    const lo = Math.floor(pos);
    const hi = Math.ceil(pos);
    return lo === hi
      ? sorted[lo]
      : sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
  };
  const q1 = quantile(0.25);
  const median = quantile(0.5);
  const q3 = quantile(0.75);
  const iqr = q3 - q1;
  const lowerFence = q1 - 1.5 * iqr;
  const upperFence = q3 + 1.5 * iqr;
  const withinFence = sorted.filter((v) => v >= lowerFence && v <= upperFence);
  const whiskerMin = withinFence.length ? withinFence[0] : sorted[0];
  const whiskerMax = withinFence.length
    ? withinFence[withinFence.length - 1]
    : sorted[sorted.length - 1];
  return [whiskerMin, q1, median, q3, whiskerMax];
}

// Columns: set these to your data's column names
const AGE_GROUP = "Runner Age Group"; // role: category
const FINISH_TIME = "Finish Time (minutes)"; // role: value

// Data: marathon finish times (minutes) by runner age group, one row per runner
const data = [
  ["20-29", 245, 28, 58],
  ["30-39", 252, 30, 65],
  ["40-49", 268, 32, 62],
  ["50-59", 288, 34, 45],
  ["60+", 315, 36, 34],
].flatMap(([group, mean, std, count]) =>
  Array.from({ length: count }, () => ({
    [AGE_GROUP]: group,
    [FINISH_TIME]: Math.max(150, gaussian(mean, std)),
  })),
);

// Plot: reads only data and the constants above
const ageGroups = [...new Set(data.map((d) => d[AGE_GROUP]))];
const rawByGroup = ageGroups.map((g) =>
  data.filter((d) => d[AGE_GROUP] === g && d[FINISH_TIME] != null).map((d) => d[FINISH_TIME]),
);
const boxData = rawByGroup.map(boxStats);
const medians = boxData.map((d) => d[2]);
const medianDelta = Math.round(medians[medians.length - 1] - medians[0]);

// Strip overlay: every runner, jittered across its category band (x in category units)
const stripPoints = [];
rawByGroup.forEach((values, catIndex) => {
  values.forEach((v) => {
    stripPoints.push([catIndex + (lcg() - 0.5) * 0.72, v]);
  });
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "cat-box-strip · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: ["Distribution", "Runners"],
    top: 50,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  grid: { left: 100, right: 190, top: 110, bottom: 90 },
  xAxis: [
    {
      type: "category",
      data: ageGroups,
      name: AGE_GROUP,
      nameLocation: "middle",
      nameGap: 45,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    {
      // hidden value axis aligned with the category slots, so the jitter keeps its fractional x
      type: "value",
      min: -0.5,
      max: ageGroups.length - 0.5,
      show: false,
    },
  ],
  yAxis: {
    type: "value",
    scale: true,
    name: FINISH_TIME,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Distribution",
      type: "boxplot",
      data: boxData,
      boxWidth: [20, 40],
      itemStyle: {
        color: "transparent",
        borderColor: t.palette[0],
        borderWidth: 2.5,
      },
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: {
          show: true,
          color: t.inkSoft,
          fontSize: 14,
          position: "end",
          offset: [108, 0],
          formatter: `Median +${medianDelta} min\n(${ageGroups[0]} → ${ageGroups[ageGroups.length - 1]})`,
        },
        data: [
          [
            { coord: [ageGroups[0], medians[0]] },
            { coord: [ageGroups[ageGroups.length - 1], medians[medians.length - 1]] },
          ],
        ],
      },
      z: 2,
    },
    {
      name: "Runners",
      type: "scatter",
      xAxisIndex: 1,
      data: stripPoints,
      symbolSize: 7,
      itemStyle: { color: t.palette[0], opacity: window.ANYPLOT_THEME === "dark" ? 0.7 : 0.45 },
      z: 3,
      silent: true,
    },
  ],
});
