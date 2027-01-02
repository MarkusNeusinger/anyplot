// anyplot.ai
// streamgraph-basic: Basic Stream Graph
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: time
const GENRE = "Genre";  // role: category
const HOURS = "Listening hours (thousands)";  // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  const monthLabels = [
    "Jan 24", "Feb 24", "Mar 24", "Apr 24", "May 24", "Jun 24",
    "Jul 24", "Aug 24", "Sep 24", "Oct 24", "Nov 24", "Dec 24",
    "Jan 25", "Feb 25", "Mar 25", "Apr 25", "May 25", "Jun 25",
    "Jul 25", "Aug 25", "Sep 25", "Oct 25", "Nov 25", "Dec 25",
  ];
  // Smooth seasonal listening-hour trends per genre, deterministic
  const trends = [
    { name: "Pop", base: 42, amp: 10, period: 12, phase: 0 },
    { name: "Hip-Hop", base: 35, amp: 14, period: 9, phase: 2 },
    { name: "Electronic", base: 28, amp: 9, period: 6, phase: 5 },
    { name: "Rock", base: 24, amp: 6, period: 14, phase: 8 },
    { name: "Jazz", base: 14, amp: 4, period: 18, phase: 3 },
  ];
  return trends.flatMap((g) =>
    monthLabels.map((label, m) => ({
      [MONTH]: label,
      [GENRE]: g.name,
      [HOURS]: Math.max(2, Math.round(g.base + g.amp * Math.sin((2 * Math.PI * (m + g.phase)) / g.period))),
    }))
  );
})();

// Plot: reads only data and the constants above
const months = [...new Set(data.map((d) => d[MONTH]))];
const genres = [...new Set(data.map((d) => d[GENRE]))];
const series = genres.map((genre) =>
  months.map((m) => data.find((d) => d[MONTH] === m && d[GENRE] === genre)?.[HOURS] ?? 0)
);

// Centered (symmetric) baseline so the stack reads as a river, not a bar stack
const baseline = months.map((_, m) => -series.reduce((sum, s) => sum + s[m], 0) / 2);

let cumulative = baseline.slice();
const layerTops = series.map((s) => {
  cumulative = cumulative.map((c, m) => c + s[m]);
  return cumulative.slice();
});

// Each band's lower edge is the previous band's top (the first band's is the baseline)
const layerBottoms = [baseline, ...layerTops.slice(0, -1)];

// Hover picks the band under the pointer, not the nearest line: the month comes
// from the pointer's x, the band from where its y falls between the band edges.
Chart.Interaction.modes.layer = (chart, e) => {
  const x = chart.scales.x.getValueForPixel(e.x);
  const value = chart.scales.y.getValueForPixel(e.y);
  const pos = Math.min(Math.max(x, 0), months.length - 1);
  const lo = Math.floor(pos);
  const hi = Math.min(lo + 1, months.length - 1);
  const f = pos - lo;
  const at = (edge) => edge[lo] * (1 - f) + edge[hi] * f;
  const i = genres.findIndex((_, k) => value >= at(layerBottoms[k]) && value <= at(layerTops[k]));
  if (i < 0) return [];
  const index = Math.round(pos);
  return [{ element: chart.getDatasetMeta(i + 1).data[index], datasetIndex: i + 1, index }];
};
Chart.Tooltip.positioners.pointer = (items, eventPosition) => eventPosition;

// Some palette colors fall below 3:1 contrast on the page — a thin ink stroke
// on every band keeps all band edges legible.

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const datasets = [
  {
    label: "",
    data: baseline,
    borderWidth: 0,
    pointRadius: 0,
    fill: false,
    cubicInterpolationMode: "monotone",
  },
  ...genres.map((genre, i) => ({
    label: genre,
    data: layerTops[i],
    borderColor: t.ink,
    backgroundColor: t.palette[i],
    borderWidth: 1,
    pointRadius: 0,
    fill: i,
    cubicInterpolationMode: "monotone",
  })),
];

new Chart(canvas, {
  type: "line",
  data: { labels: months, datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "layer", intersect: false },
    plugins: {
      title: {
        display: true,
        text: "streamgraph-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 28 },
        padding: { bottom: 14 },
      },
      legend: {
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 20 },
          filter: (item) => item.text !== "",
        },
      },
      tooltip: {
        // the stacked tops are drawing positions; report each genre's own value
        mode: "layer",
        intersect: false,
        position: "pointer",
        filter: (item) => item.datasetIndex > 0,
        callbacks: {
          label: (item) => `${item.dataset.label}: ${series[item.datasetIndex - 1][item.dataIndex]}`,
        },
      },
    },
    scales: {
      x: {
        type: "category",
        ticks: {
          color: t.inkSoft,
          font: { size: 17 },
          maxRotation: 0,
          autoSkip: true,
          maxTicksLimit: 12,
        },
        grid: { display: false },
        title: { display: true, text: MONTH, color: t.ink, font: { size: 20 } },
      },
      // value axis shows only its title: thickness is read, not position
      y: {
        display: true,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
        title: { display: true, text: HOURS, color: t.ink, font: { size: 20 } },
      },
    },
  },
});
