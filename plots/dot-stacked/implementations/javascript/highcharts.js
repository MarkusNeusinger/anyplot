// anyplot.ai
// dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants
const DOT_MEANS = "One dot is one runner";

// Columns: set these to your data's column names
const FINISH_TIME = "Finish time (min)"; // role: value
const CLUB = "Running club"; // role: group

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261224;
  const rand = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  const normal = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
  const clubs = [
    { name: "Riverside Joggers", n: 34, mean: 31.5, sd: 3.8 },
    { name: "Hillside Striders", n: 27, mean: 26.8, sd: 2.9 },
  ];
  const rows = [];
  for (const club of clubs) {
    for (let i = 0; i < club.n; i++) {
      const minutes = Math.round((club.mean + club.sd * normal()) * 10) / 10;
      rows.push({ [FINISH_TIME]: minutes, [CLUB]: club.name });
    }
  }
  rows.push({ [FINISH_TIME]: 47.6, [CLUB]: "Riverside Joggers" }); // a walker who joined the run
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[FINISH_TIME]));
const groupOf = (d) => d[CLUB] ?? "All runners";
const groups = [...new Set(rows.map(groupOf))];
const values = rows.map((d) => d[FINISH_TIME]);
const [lo, hi] = [Math.min(...values), Math.max(...values)];

// Coarse values that often repeat get one stack per value; fine values go into equal bins of a 1-2-5 width
const distinct = [...new Set(values)].sort((a, b) => a - b);
const coarse = distinct.length <= rows.length / 2;
const minStep = distinct.slice(1).reduce((m, v, i) => Math.min(m, v - distinct[i]), Infinity);
const rawStep = (hi - lo || 1) / 30;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const niceStep = [1, 2, 5, 10].map((k) => k * mag).find((s) => s >= rawStep);
const binWidth = coarse && Number.isFinite(minStep) ? minStep : niceStep;
const binStart = coarse ? lo - binWidth / 2 : Math.floor(lo / binWidth) * binWidth;
// a value on the border of two bins belongs to the bin on the right
const binOf = (v) => Math.floor((v - binStart) / binWidth + 1e-9);
const binCenter = (b) => binStart + (b + 0.5) * binWidth;
const nBins = binOf(hi) + 1;

// Stack heights per group, then one baseline per group, the first group on top
const stacks = groups.map((g) => {
  const counts = new Map();
  rows.filter((d) => groupOf(d) === g).forEach((d) => {
    const b = binOf(d[FINISH_TIME]);
    counts.set(b, (counts.get(b) ?? 0) + 1);
  });
  return counts;
});
const tallest = stacks.map((c) => Math.max(...c.values()));
const MIN_GAP = 1.2; // least room above each group's tallest stack, in dot heights
const totalTallest = tallest.reduce((s, v) => s + v, 0);

// Fixed margins give a known plot area, so one dot is as wide as its bin unless the tallest stacks need it smaller
const margin = { top: 118, right: 60, bottom: 96, left: 250 };
const plotW = size.width - margin.left - margin.right;
const plotH = size.height - margin.top - margin.bottom;
const xMin = binStart - binWidth * 0.5;
const xMax = binStart + (nBins + 0.5) * binWidth;
const pxPerBin = plotW / (xMax - xMin) * binWidth;
const dot = Math.min(pxPerBin, plotH / (totalTallest + MIN_GAP * groups.length));
const edge = Math.max(0.8, dot * 0.03);

// The height left over is shared out as room above each group, so the groups fill the plot
const unitsHigh = plotH / dot;
const gap = (unitsHigh - totalTallest) / groups.length;
const bases = [];
let level = 0;
for (let i = groups.length - 1; i >= 0; i--) {
  bases[i] = level;
  level += tallest[i] + gap;
}

const series = groups.map((g, i) => {
  const filled = new Map();
  const points = rows
    .filter((d) => groupOf(d) === g)
    .sort((a, b) => a[FINISH_TIME] - b[FINISH_TIME])
    .map((d) => {
      const b = binOf(d[FINISH_TIME]);
      const k = filled.get(b) ?? 0;
      filled.set(b, k + 1);
      return { x: binCenter(b), y: bases[i] + k + 0.5, value: d[FINISH_TIME] };
    });
  return { name: g, data: points, color: t.palette[i] };
});

const unit = (FINISH_TIME.match(/\(([^)]+)\)/) ?? [])[1] ?? "";
const binNote = coarse ? "one stack per recorded value" : `Bin width: ${binWidth} ${unit}`.trim();
const title = "Fun Run Finish Times · dot-stacked · javascript · highcharts · anyplot.ai";

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: margin.top,
    marginRight: margin.right,
    marginBottom: margin.bottom,
    marginLeft: margin.left,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: title,
    style: { color: t.ink, fontSize: `${Math.round(22 * Math.min(1, 67 / title.length))}px`, fontWeight: "600" },
  },
  subtitle: {
    text: `${DOT_MEANS} · ${binNote}`,
    style: { color: t.inkSoft, fontSize: "16px" },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink, fontSize: "14px" },
    pointFormatter() {
      return `${this.series.name}<br/>${FINISH_TIME}: <b>${this.value}</b>`;
    },
    headerFormat: "",
  },
  xAxis: {
    min: xMin,
    max: xMax,
    startOnTick: false,
    endOnTick: false,
    title: { text: FINISH_TIME, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    lineWidth: 1.5,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: 0,
    max: unitsHigh,
    startOnTick: false,
    endOnTick: false,
    title: { text: null },
    labels: { enabled: false },
    gridLineWidth: 0,
    plotLines: groups.map((g, i) => ({
      value: bases[i],
      color: t.inkSoft,
      width: 1.5,
      zIndex: 3,
      label: {
        text: `<b>${g}</b><br/>(n = ${series[i].data.length})`,
        align: "left",
        textAlign: "right",
        verticalAlign: "bottom",
        x: -16,
        y: -4,
        style: { color: t.ink, fontSize: "16px" },
      },
    })),
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: {
        symbol: "circle",
        radius: dot / 2 - edge / 2,
        lineWidth: edge,
        lineColor: t.pageBg,
        states: { hover: { lineColor: t.ink } },
      },
      states: { inactive: { opacity: 1 } },
    },
  },
  series,
});
