// anyplot.ai
// violin-split: Split Violin Plot
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

// Only the core Highcharts bundle is loaded (no highcharts-more), so there is
// no native arearange/violin series. Instead each half-violin is a plain
// "area" series: x = recovery score, y = category index +/- normalized KDE
// density, filled to a per-series threshold at the category's baseline. That
// reads as a horizontal split violin (score on the shared x-axis, one row per
// clinic) rather than the classic vertical orientation — a valid orientation
// variant that stays inside the core bundle.

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CLINIC = "Clinic"; // role: category
const SCORE = "Recovery Score"; // role: value
const PHASE = "Treatment phase"; // role: split_group

// Constants
const HALF_WIDTH = 0.42; // tallest density of a half reaches this far from the row's baseline

// Data: replace this block with your own records, one object per row
const rows = [];
{
  // Deterministic LCG + Box-Muller normal samples
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const normal = (mean, sd) => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return mean + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const spec = [
    { clinic: "Riverside", before: [52, 14], after: [68, 10] },
    { clinic: "Northgate", before: [48, 16], after: [64, 12] },
    { clinic: "Harbor View", before: [58, 12], after: [70, 9] },
    { clinic: "Westfield", before: [45, 18], after: [60, 14] },
  ];
  for (const s of spec) {
    for (const [phase, [mean, sd]] of [
      ["Before treatment", s.before],
      ["After treatment", s.after],
    ]) {
      for (let k = 0; k < 180; k++) {
        rows.push({
          [CLINIC]: s.clinic,
          [SCORE]: Math.min(100, Math.max(0, normal(mean, sd))),
          [PHASE]: phase,
        });
      }
    }
  }
}
const data = rows;

// Plot: reads only data and the constants above
const clinics = [...new Set(data.map((d) => d[CLINIC]))];
const phases = [...new Set(data.map((d) => d[PHASE]))];

function std(arr) {
  const m = arr.reduce((a, b) => a + b, 0) / arr.length;
  return Math.sqrt(arr.reduce((a, b) => a + (b - m) * (b - m), 0) / arr.length);
}
function median(arr) {
  const s = [...arr].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}
function kde(samples, bandwidth, grid) {
  return grid.map((x) => {
    let sum = 0;
    for (const v of samples) {
      const u = (x - v) / bandwidth;
      sum += Math.exp(-0.5 * u * u);
    }
    return sum / (samples.length * bandwidth * Math.sqrt(2 * Math.PI));
  });
}

const valid = data.map((d) => d[SCORE]).filter((v) => v != null);
const lo = Math.min(...valid);
const hi = Math.max(...valid);
const areaSeries = [];
const medianPoints = phases.map(() => []);

clinics.forEach((clinic, i) => {
  phases.forEach((phase, p) => {
    const samples = data
      .filter((d) => d[CLINIC] === clinic && d[PHASE] === phase && d[SCORE] != null)
      .map((d) => d[SCORE]);
    const bandwidth = 1.06 * std(samples) * Math.pow(samples.length, -0.2);
    // each half is evaluated only over its own data range, padded by one bandwidth
    // and kept inside the observed score range so the axis stays within valid scores
    const from = Math.max(Math.min(...samples) - bandwidth, lo);
    const to = Math.min(Math.max(...samples) + bandwidth, hi);
    const grid = Array.from({ length: 61 }, (_, k) => from + ((to - from) * k) / 60);
    const density = kde(samples, bandwidth, grid);
    const peak = Math.max(...density);
    // the first group hangs below the row's baseline, the second rises above it
    const sign = p === 0 ? -1 : 1;
    areaSeries.push({
      name: phase,
      type: "area",
      color: t.palette[p],
      threshold: i,
      showInLegend: i === 0,
      data: grid.map((x, idx) => ({ x, y: i + sign * (density[idx] / peak) * HALF_WIDTH })),
      tooltip: { headerFormat: "", pointFormat: `{series.name} · ${SCORE} {point.x:.1f}` },
    });
    // the median diamond sits inside the half it describes
    medianPoints[p].push({ x: median(samples), y: i + sign * HALF_WIDTH * 0.35 });
  });
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "violin-split · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Patient recovery scores before vs. after treatment, by clinic",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: SCORE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    gridLineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: -0.6,
    max: clinics.length - 1 + 0.6,
    startOnTick: false,
    endOnTick: false,
    tickPositions: clinics.map((_, i) => i),
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    title: { text: null },
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return clinics[this.value] ?? "";
      },
    },
    plotLines: clinics.map((_, i) => ({ value: i, color: t.grid, width: 1, zIndex: 2 })),
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    area: {
      lineWidth: 2,
      fillOpacity: 0.75,
      marker: { enabled: false },
      states: { hover: { enabled: false } },
    },
  },
  series: [
    ...areaSeries,
    ...phases.map((phase, p) => ({
      name: "Median",
      type: "scatter",
      color: t.ink,
      data: medianPoints[p],
      marker: { symbol: "diamond", radius: 5, lineWidth: 1.5, lineColor: t.pageBg },
      // one legend key for both median series
      ...(p === 0 ? { showInLegend: true } : { linkedTo: ":previous" }),
      tooltip: { headerFormat: "", pointFormat: `Median, ${phase} · ${SCORE} {point.x:.1f}` },
    })),
  ],
});
