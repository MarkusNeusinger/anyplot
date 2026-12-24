// anyplot.ai
// dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const OBSERVATION = "pupil"; // what one dot stands for, used in the note on the plot
const MAX_STEPS = 40; // more recording steps than this across the range → equal-width bins
const TARGET_BINS = 15; // rough number of bins when the values are grouped
const niceStep = (raw) => {
  const p = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((s) => s >= raw * 0.999);
};

// Columns: set these to your data's column names
const PRACTICE = "Instrument practice per week (hours)"; // role: value
const ENSEMBLE = "Ensemble"; // role: group

// Data: replace this block with your own records, one object per row
let seed = 20261224;
const rand = () => {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 2 ** 32;
};
const ensembles = [
  { name: "Brass band", n: 26, mean: 4.5, sd: 1.6 },
  { name: "String orchestra", n: 31, mean: 6.5, sd: 2.0 },
  { name: "Jazz combo", n: 22, mean: 5.0, sd: 2.4 },
];
const data = ensembles.flatMap((e) =>
  Array.from({ length: e.n }, () => {
    const z = rand() + rand() + rand() + rand() - 2; // roughly normal, sd ≈ 0.58
    const hours = Math.round(Math.max(0, e.mean + (z / 0.58) * e.sd) * 2) / 2;
    return { [PRACTICE]: hours, [ENSEMBLE]: e.name };
  }),
);
data.push({ [PRACTICE]: 14.5, [ENSEMBLE]: "String orchestra" }); // one pupil preparing for an audition

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[PRACTICE]));
const values = rows.map((d) => d[PRACTICE]);
const lo = Math.min(...values);
const hi = Math.max(...values);
const span = hi - lo;
const unique = [...new Set(values)].sort((a, b) => a - b);
const diffs = unique.slice(1).map((v, i) => v - unique[i]).filter((g) => g > span * 1e-9);
const recordStep = diffs.length ? Math.min(...diffs) : Math.abs(lo) || 1;
const coarse = span / recordStep <= MAX_STEPS;

// Coarse values: one stack exactly above each value; fine values: bins of equal width,
// a value on a border goes into the bin on its right
const width = coarse ? recordStep : niceStep(span / TARGET_BINS);
const origin = coarse ? lo : Math.floor(lo / width + 1e-9) * width;
const binOf = (v) => (coarse ? Math.round((v - origin) / width) : Math.floor((v - origin) / width + 1e-9));
const centerOf = (k) => origin + (coarse ? k : k + 0.5) * width;

const groups = [...new Set(rows.map((d) => d[ENSEMBLE] ?? ""))];
const stacks = groups.map((g) => {
  const counts = new Map();
  rows.filter((d) => (d[ENSEMBLE] ?? "") === g).forEach((d) => {
    const k = binOf(d[PRACTICE]);
    counts.set(k, (counts.get(k) || 0) + 1);
  });
  return counts;
});
const sizes = stacks.map((m) => [...m.values()].reduce((a, b) => a + b, 0));
const tallest = stacks.map((m) => Math.max(...m.values()));
const totalTallest = tallest.reduce((a, b) => a + b, 0);

const unitMatch = PRACTICE.match(/\(([^)]+)\)\s*$/);
const unit = unitMatch ? ` ${unitMatch[1]}` : "";
const fmt = (v) => String(Number(v.toPrecision(6)));
const groupLabel = (i) => (groups[i] ? `${groups[i]} (n = ${sizes[i]})` : `n = ${sizes[i]}`);
const note = coarse
  ? `One dot is one ${OBSERVATION} · one stack per recorded value (steps of ${fmt(width)}${unit})`
  : `One dot is one ${OBSERVATION} · Bin width: ${fmt(width)}${unit}`;

// Each group gets a block of rows: its tallest stack plus an equal share of the spare rows above it.
// The first group sits on top; a dot of stack position j stands at baseline + j + 0.5.
const layoutRows = (rowsAvail) => {
  const gap = (rowsAvail - totalTallest) / groups.length;
  const bases = groups.map((_, i) => tallest.slice(i + 1).reduce((a, b) => a + b + gap, 0));
  const points = stacks.map((m, i) =>
    [...m.entries()].flatMap(([k, c]) => Array.from({ length: c }, (_, j) => ({ x: centerOf(k), y: bases[i] + j + 0.5 }))),
  );
  return { bases, points };
};

const minRows = totalTallest + groups.length * 1.6;
const centers = stacks.flatMap((m) => [...m.keys()]).map(centerOf);
// The axis ends on round ticks, at least one bin beyond the outermost stacks
const tickStep = niceStep((Math.max(...centers) - Math.min(...centers) + 2 * width) / 15);
const xMin = Math.floor((Math.min(...centers) - width) / tickStep + 1e-9) * tickStep;
const xMax = Math.ceil((Math.max(...centers) + width) / tickStep - 1e-9) * tickStep;
let layout = layoutRows(minRows);
const edge = 1.5;

const title = `Weekly Practice by Ensemble · dot-stacked · javascript · chartjs · anyplot.ai`;
const titleSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: groups.map((g, i) => ({
      label: groupLabel(i),
      data: layout.points[i],
      backgroundColor: t.palette[i],
      borderColor: t.pageBg,
      borderWidth: edge,
      pointRadius: 6,
      pointHoverRadius: 6,
      pointHoverBorderWidth: edge,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 16, right: 40, top: 8, bottom: 8 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleSize, weight: "600" }, padding: { top: 8, bottom: 6 } },
      subtitle: { display: true, text: note, color: t.inkSoft, font: { size: 17 }, padding: { bottom: 18 } },
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (ctx) => `${groups[ctx.datasetIndex] || "Value"}: ${fmt(ctx.parsed.x)}${unit}${coarse ? "" : ` (bin centre)`}`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        ticks: { color: t.inkSoft, font: { size: 16 }, stepSize: tickStep },
        grid: { color: t.grid, drawTicks: false },
        border: { display: false },
        title: { display: true, text: PRACTICE, color: t.ink, font: { size: 18 }, padding: { top: 12 } },
      },
      y: {
        min: 0,
        max: minRows,
        afterBuildTicks: (axis) => {
          axis.ticks = layout.bases.map((v) => ({ value: v }));
        },
        ticks: {
          color: t.ink,
          font: { size: 17, weight: "600" },
          padding: 12,
          callback: (v) => {
            const i = layout.bases.findIndex((b) => Math.abs(b - v) < 1e-6);
            return i >= 0 ? groupLabel(i) : "";
          },
        },
        grid: { color: t.inkSoft, lineWidth: 1.5, drawTicks: false },
        border: { display: false },
      },
    },
  },
});

// With the plot area known, make one row exactly one dot tall and no dot wider than its bin
const area = chart.chartArea;
const binPx = Math.abs(chart.scales.x.getPixelForValue(origin + width) - chart.scales.x.getPixelForValue(origin));
const rowsAvail = Math.max(minRows, (area.bottom - area.top) / binPx);
const diameter = (area.bottom - area.top) / rowsAvail;
layout = layoutRows(rowsAvail);
chart.options.scales.y.max = rowsAvail;
chart.data.datasets.forEach((ds, i) => {
  ds.data = layout.points[i];
  ds.pointRadius = diameter / 2 - edge / 2;
  ds.pointHoverRadius = diameter / 2 - edge / 2;
});
chart.update();
