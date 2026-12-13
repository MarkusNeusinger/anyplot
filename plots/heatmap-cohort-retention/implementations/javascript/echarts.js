// anyplot.ai
// heatmap-cohort-retention: Cohort Retention Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
// Imprint sequential ramp (fields stops of the active theme), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
// Cell text flips between white and near-black by the luminance of the cell color under it
const textOn = (hex) => {
  const [r, g, b] = [0, 1, 2].map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16));
  return 0.299 * r + 0.587 * g + 0.114 * b > 140 ? "#1A1A17" : "#FFFFFF";
};

// Columns: set these to your data's column names
const COHORT = "Cohort";  // role: cohort
const PERIOD = "Months since signup";  // role: period
const RETENTION = "Retention (%)";  // role: retention_rate
const COHORT_SIZE = "Cohort size (users)";  // role: cohort_size

// Data: replace this block with your own records, one object per row (only the periods a cohort has reached)
const data = (() => {
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"];
  const sizes = [2100, 1850, 2340, 1920, 2580, 2210, 1760, 2450, 2030, 1640];
  // Typical monthly SaaS decay, scaled per cohort: product improvements lifted retention over the year
  const base = [100, 82, 68, 57, 49, 43, 38, 34, 31, 28];
  const quality = [0.88, 0.91, 0.89, 0.93, 0.95, 0.92, 0.96, 0.94, 0.97, 0.99];
  return months.flatMap((m, ci) =>
    base.slice(0, base.length - ci).map((b, p) => ({
      [COHORT]: `${m} 2024`,
      [PERIOD]: p,
      [RETENTION]: p === 0 ? 100 : Math.round(b * quality[ci]),
      [COHORT_SIZE]: sizes[ci],
    }))
  );
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[RETENTION] != null);
const cohorts = [...new Set(rows.map((d) => d[COHORT]))];
const periods = [...new Set(rows.map((d) => d[PERIOD]))].sort((a, b) => a - b);
const sizeOf = Object.fromEntries(rows.map((d) => [d[COHORT], d[COHORT_SIZE]]));
const cohortLabels = cohorts.map((c) => `${c}  (n=${+(sizeOf[c] / 1000).toFixed(1)}k)`);
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));
const maxRate = Math.max(...rows.map((d) => d[RETENTION]));

const cells = rows.map((d) => ({
  value: [periods.indexOf(d[PERIOD]), cohorts.indexOf(d[COHORT]), d[RETENTION]],
  label: { color: textOn(rampAt(t.seqFields, d[RETENTION] / maxRate)) },
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: t.pageBg,
  color: t.palette,

  title: {
    text: "heatmap-cohort-retention · javascript · echarts · anyplot.ai",
    subtext: "Monthly SaaS cohorts — later cohorts show improved Month-1 retention",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "600" },
    subtextStyle: { color: t.inkSoft, fontSize: 14 }
  },

  tooltip: {
    trigger: "item",
    formatter: (params) => {
      const [p, c, v] = params.value;
      return `${cohorts[c]} cohort · Month ${periods[p]}<br/>Retention: <b>${v}%</b>`;
    }
  },

  grid: { left: 210, right: 110, top: 130, bottom: 80 },

  xAxis: {
    type: "category",
    data: periods.map((p) => `Month ${p}`),
    position: "top",
    axisLabel: { color: t.inkSoft, fontSize: 14, margin: 10 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false }
  },

  yAxis: {
    type: "category",
    data: cohortLabels,
    inverse: true,
    axisLabel: { color: t.inkSoft, fontSize: 13, margin: 12 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false }
  },

  visualMap: {
    min: 0,
    max: maxRate,
    calculable: false,
    show: true,
    orient: "vertical",
    right: 15,
    top: "middle",
    itemWidth: 18,
    itemHeight: 200,
    text: [`${maxRate}%`, "0%"],
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: ramp }
  },

  series: [{
    name: RETENTION,
    type: "heatmap",
    data: cells,
    label: {
      show: true,
      formatter: (params) => `${params.value[2]}%`,
      fontSize: 14,
      fontWeight: "500"
    },
    itemStyle: { borderWidth: 2, borderColor: t.pageBg }
  }]
});
