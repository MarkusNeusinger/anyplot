// anyplot.ai
// sn-curve-basic: S-N Curve (Wöhler Curve)
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CYCLES = "Cycles to Failure (N)"; // role: cycles
const STRESS = "Stress Amplitude (MPa)"; // role: stress

// Reference properties of the tested material (quenched-and-tempered 4340 steel)
const ultimateStrength = 745; // MPa
const yieldStrength = 650; // MPa, about 0.87 of ultimate
const enduranceLimit = 260; // MPa

// Seeded generator for the sample test data
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}

// Data: replace this block with your own records, one object per row
const rand = lcg(42);
const trueA = 1450; // MPa, Basquin intercept of the simulated material
const trueB = -0.11; // Basquin exponent of the simulated material
const stressLevels = [620, 560, 500, 450, 410, 375, 345, 320, 300, 280, 265];
const specimensPerLevel = 4;
const data = stressLevels.flatMap((stress) => {
  const meanCycles = Math.pow(stress / trueA, 1 / trueB);
  return Array.from({ length: specimensPerLevel }, (_, i) => {
    const jitter = (i - (specimensPerLevel - 1) / 2) * 0.24;
    const scatterFactor = 1 + jitter + (rand() - 0.5) * 0.08;
    return { [CYCLES]: meanCycles * scatterFactor, [STRESS]: stress };
  });
});

// Plot: reads only data and the constants above
const cyclesAll = data.map((d) => d[CYCLES]);
const stressAll = data.map((d) => d[STRESS]);

// Basquin fit: least squares of log10(stress) on log10(cycles), stress = A * N^B
const lx = cyclesAll.map(Math.log10);
const ly = stressAll.map(Math.log10);
const mx = lx.reduce((a, b) => a + b, 0) / lx.length;
const my = ly.reduce((a, b) => a + b, 0) / ly.length;
const fitB = lx.reduce((a, x, i) => a + (x - mx) * (ly[i] - my), 0) / lx.reduce((a, x) => a + (x - mx) ** 2, 0);
const fitA = Math.pow(10, my - fitB * mx);

// Axis limits from the data: whole decades for cycles, headroom around the stresses
const xMin = Math.pow(10, Math.floor(Math.log10(Math.min(...cyclesAll))));
const xMax = Math.pow(10, Math.ceil(Math.log10(Math.max(...cyclesAll))));
const yMin = Math.min(...stressAll, enduranceLimit) * 0.75;
const yMax = Math.max(...stressAll, ultimateStrength) * 1.25;
const yTicks = [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000].filter((v) => v >= yMin && v <= yMax);

// Fit curve from the left axis edge down to the endurance limit
const logNStart = Math.log10(xMin);
const logNEnd = Math.log10(Math.pow(enduranceLimit / fitA, 1 / fitB));
const fitSteps = 60;
const fitCurve = [];
for (let i = 0; i <= fitSteps; i++) {
  const cycles = Math.pow(10, logNStart + (i / fitSteps) * (logNEnd - logNStart));
  fitCurve.push([cycles, fitA * Math.pow(cycles, fitB)]);
}

const SUPERSCRIPTS = { 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹" };
function formatDecadeTick(value) {
  const exponent = Math.log10(value);
  if (Math.abs(exponent - Math.round(exponent)) > 1e-6) return "";
  const digits = String(Math.round(exponent)).split("");
  return "10" + digits.map((d) => SUPERSCRIPTS[d] ?? d).join("");
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "sn-curve-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 36,
    textStyle: { color: t.ink, fontSize: 24, fontWeight: 600 },
  },
  legend: {
    data: ["Test specimens", "Basquin fit"],
    top: 96,
    left: "center",
    itemWidth: 22,
    itemHeight: 12,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    valueFormatter: (value) => Math.round(value).toLocaleString(),
  },
  grid: { left: 140, right: 90, top: 180, bottom: 120 },
  xAxis: {
    type: "log",
    min: xMin,
    max: xMax,
    name: CYCLES,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: formatDecadeTick },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "log",
    min: yMin,
    max: yMax,
    name: STRESS,
    nameLocation: "middle",
    nameGap: 80,
    nameRotate: 90,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, customValues: yTicks },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid }, customValues: yTicks },
  },
  series: [
    {
      name: "Test specimens",
      type: "scatter",
      data: data.map((d) => [d[CYCLES], d[STRESS]]),
      symbolSize: 13,
      itemStyle: { color: t.palette[0], opacity: 0.85 },
    },
    {
      name: "Basquin fit",
      type: "line",
      data: fitCurve,
      showSymbol: false,
      lineStyle: { color: t.palette[1], width: 3 },
      itemStyle: { color: t.palette[1] },
      markArea: {
        silent: true,
        itemStyle: { color: t.ink, opacity: 0.06 },
        label: { show: true, position: "insideTopLeft", color: t.inkSoft, fontSize: 13, fontStyle: "italic" },
        data: [[{ yAxis: yMin, name: "Infinite life region" }, { yAxis: enduranceLimit }]],
      },
      markLine: {
        silent: true,
        symbol: "none",
        label: { color: t.ink, fontSize: 14, position: "insideEndTop" },
        lineStyle: { color: t.ink, width: 1.5 },
        data: [
          {
            yAxis: ultimateStrength,
            lineStyle: { type: "solid" },
            label: { formatter: "Ultimate Strength · {c} MPa" },
          },
          {
            yAxis: yieldStrength,
            lineStyle: { type: "dashed" },
            label: { formatter: "Yield Strength · {c} MPa" },
          },
          {
            yAxis: enduranceLimit,
            lineStyle: { type: "dotted" },
            label: { formatter: "Endurance Limit · {c} MPa", position: "insideEndBottom" },
          },
        ],
      },
    },
  ],
});
