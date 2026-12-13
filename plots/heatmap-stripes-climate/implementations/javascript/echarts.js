// anyplot.ai
// heatmap-stripes-climate: Climate Warming Stripes
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: year
const ANOMALY = "Temperature anomaly (°C)"; // role: anomaly

// Data: replace this block with your own records, one object per row
// Deterministic LCG so the trend + noise are reproducible without a browser RNG.
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
}
const rand = makeLcg(42);
const data = Array.from({ length: 175 }, (_, i) => {
  const progress = i / 174;
  // Cool, flat pre-industrial baseline that accelerates into a modern warm tail.
  const trend = -0.35 + 1.55 * Math.pow(progress, 2.2);
  const noise = (rand() - 0.5) * 0.25;
  return { [YEAR]: 1850 + i, [ANOMALY]: Math.round((trend + noise) * 100) / 100 };
});

// Plot: reads only data and the constants above
const years = data.map((d) => String(d[YEAR]));
// Symmetric domain around zero so equal +/- anomalies get equal color intensity.
const limit = Math.max(...data.map((d) => Math.abs(d[ANOMALY])).filter(Number.isFinite));

// Imprint diverging field ramp, sampled at 256 even steps for visualMap.
// The stops run red -> blue; temperature wants cold (low) -> warm (high), so flip them.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) =>
        Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f)
          .toString(16)
          .padStart(2, "0"),
      )
      .join("")
  );
};
const coldToWarm = t.divFields.map(([p, c]) => [1 - p, c]).reverse();
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(coldToWarm, k / 255));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "heatmap-stripes-climate · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 0, right: 0, top: 90, bottom: 0 },
  xAxis: { type: "category", data: years, show: false },
  yAxis: { type: "category", data: [ANOMALY], show: false },
  visualMap: {
    show: false,
    min: -limit,
    max: limit,
    dimension: 2,
    inRange: { color: ramp },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (p) => {
      const v = p.value[2];
      return `${years[p.value[0]]}: ${v >= 0 ? "+" : ""}${v.toFixed(2)}°C`;
    },
  },
  series: [
    {
      type: "heatmap",
      data: data.map((d, i) => [i, 0, d[ANOMALY]]),
      progressive: 0,
      itemStyle: { borderWidth: 0 },
    },
  ],
});
