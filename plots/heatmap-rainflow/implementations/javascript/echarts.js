// anyplot.ai
// heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MEAN = "Mean bending moment (kN·m)"; // role: mean
const AMPLITUDE = "Cycle amplitude, half-range (kN·m)"; // role: amplitude
const COUNT = "Cycles"; // role: count

// Data: replace this block with your own records, one object per bin
// Simulated rainflow counting of a wind-turbine blade-root bending-moment
// history: many small cycles over a wide range of means, fewer and more
// mean-centered cycles as the amplitude grows (the "diamond" envelope).
let seed = 1337;
function lcg() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
const N_AMP = 14;
const N_MEAN = 20;
const BIN = 10; // kN·m
const ENV_LIMIT = 150; // |mean| <= ENV_LIMIT - amplitude
const AMP_DECAY = 70;
const PEAK_COUNT = 4500;
const data = Array.from({ length: N_AMP }, (_, ai) => ai).flatMap((ai) => {
  const amp = BIN / 2 + ai * BIN;
  const meanLimit = ENV_LIMIT - amp;
  return Array.from({ length: N_MEAN }, (_, mi) => {
    const mean = -95 + mi * BIN;
    const meanFactor = Math.max(0, 1 - (mean / meanLimit) ** 2);
    const jitter = 0.75 + 0.5 * lcg();
    const count = Math.round(PEAK_COUNT * Math.exp(-amp / AMP_DECAY) * meanFactor * jitter);
    return { [MEAN]: mean, [AMPLITUDE]: amp, [COUNT]: count };
  });
});

// Plot: reads only data and the constants above
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

const means = [...new Set(data.map((d) => d[MEAN]))].sort((a, b) => a - b);
const amps = [...new Set(data.map((d) => d[AMPLITUDE]))].sort((a, b) => a - b);
// Zero-count bins are left out so the page shows through; counts are on a log scale.
const cells = data
  .filter((d) => d[COUNT] > 0)
  .map((d) => [means.indexOf(d[MEAN]), amps.indexOf(d[AMPLITUDE]), Math.log10(d[COUNT])]);
const maxLog = Math.max(...cells.map((c) => c[2]));
const fromLog = (v) => Math.round(10 ** v);

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "heatmap-rainflow · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    formatter: (p) =>
      `${MEAN}: ${means[p.value[0]]}<br/>${AMPLITUDE}: ${amps[p.value[1]]}<br/>${COUNT}: ${fromLog(p.value[2])}`,
  },
  grid: { left: 150, right: 260, top: 140, bottom: 150 },
  xAxis: {
    type: "category",
    data: means,
    name: MEAN,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 1, rotate: 45 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
  },
  yAxis: {
    type: "category",
    data: amps,
    name: AMPLITUDE,
    nameLocation: "middle",
    nameGap: 90,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 1 },
    axisLine: { show: false },
    axisTick: { show: false },
  },
  visualMap: {
    type: "continuous",
    min: 0,
    max: maxLog,
    calculable: true,
    orient: "vertical",
    right: 40,
    top: "middle",
    itemHeight: 620,
    inRange: { color: ramp },
    text: [`${COUNT} (log scale)`, ""],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    formatter: (value) => `${fromLog(value)}`,
  },
  series: [
    {
      type: "heatmap",
      data: cells,
      itemStyle: { borderColor: t.pageBg, borderWidth: 1 },
      emphasis: { itemStyle: { borderColor: t.ink, borderWidth: 2 } },
    },
  ],
});
