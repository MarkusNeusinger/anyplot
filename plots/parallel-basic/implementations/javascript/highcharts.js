// anyplot.ai
// parallel-basic: Basic Parallel Coordinates Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-07-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SEGMENT = "Segment"; // role: category
const DIMENSIONS = ["Price", "Rating", "Monthly Sales", "Inventory", "Return Rate", "Discount"]; // role: dimension_

// Data: replace this block with your own records, one object per row
// Product segments: cheaper items sell in higher volume, carry deeper stock,
// see more returns and heavier discounting; premium items command higher
// price and rating but move slower. A tiny fixed-seed LCG keeps it
// deterministic (the browser has no seeded Math.random()).
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const gaussian = (mean, std) => {
  const u1 = rand() || 1e-9;
  const u2 = rand();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
};
const segments = [
  { name: "Budget", means: [25, 3.3, 850, 1200, 8, 18], stds: [8, 0.4, 200, 300, 2, 5] },
  { name: "Mid-Range", means: [75, 4.0, 420, 600, 4, 9], stds: [20, 0.3, 120, 150, 1.2, 3] },
  { name: "Premium", means: [220, 4.6, 95, 150, 1.5, 3], stds: [60, 0.25, 35, 50, 0.6, 1.5] },
];
const clampMin = [5, 1, 10, 10, 0, 0];
const clampMax = [Infinity, 5, Infinity, Infinity, 100, 100];
const data = segments.flatMap((seg) =>
  Array.from({ length: 20 }, () => ({
    [SEGMENT]: seg.name,
    ...Object.fromEntries(
      DIMENSIONS.map((dim, d) => [
        dim,
        Math.min(clampMax[d], Math.max(clampMin[d], gaussian(seg.means[d], seg.stds[d]))),
      ])
    ),
  }))
);

// Plot: reads only data and the constants above
const formatters = [
  (v) => `$${v.toFixed(0)}`,
  (v) => `${v.toFixed(1)}★`,
  (v) => `${Math.round(v)} units/mo`,
  (v) => `${Math.round(v)} units`,
  (v) => `${v.toFixed(1)}%`,
  (v) => `${v.toFixed(1)}%`,
];

// Min-max normalize each dimension to [0, 1] so all axes share one scale.
const valuesOf = (dim) => data.map((d) => d[dim]).filter((v) => v != null);
const mins = DIMENSIONS.map((dim) => Math.min(...valuesOf(dim)));
const maxs = DIMENSIONS.map((dim) => Math.max(...valuesOf(dim)));
const segmentNames = [...new Set(data.map((d) => d[SEGMENT]))];

// Hover a line (or its legend entry) to spotlight every line of that segment
// and fade the rest, to trace one group across all axes.
const baseOpacity = 0.4;
const dimmedOpacity = 0.06;
const highlightOpacity = 0.95;

function highlightSegment(chart, name) {
  chart.series.forEach((s) => {
    if (s.graph) s.graph.attr({ opacity: s.name === name ? highlightOpacity : dimmedOpacity });
  });
}

function resetOpacities(chart) {
  chart.series.forEach((s) => {
    if (s.graph) s.graph.attr({ opacity: baseOpacity });
  });
}

function toggleSegmentVisibility(chart, name) {
  const segmentSeries = chart.series.filter((s) => s.name === name);
  const anyVisible = segmentSeries.some((s) => s.visible);
  segmentSeries.forEach((s) => s.setVisible(!anyVisible, false));
  chart.redraw();
}

const seenSegments = new Set();
const lineSeries = data.map((row) => {
  const segment = row[SEGMENT];
  const firstOfSegment = !seenSegments.has(segment);
  seenSegments.add(segment);
  return {
    name: segment,
    color: t.palette[segmentNames.indexOf(segment)],
    lineWidth: 1.3,
    opacity: baseOpacity,
    marker: { enabled: false },
    showInLegend: firstOfSegment,
    data: DIMENSIONS.map((dim, d) => ({
      y: row[dim] == null ? null : (row[dim] - mins[d]) / (maxs[d] - mins[d] || 1),
      custom: { real: row[dim] },
    })),
    events: {
      mouseOver: function () {
        highlightSegment(this.chart, this.name);
      },
      mouseOut: function () {
        resetOpacities(this.chart);
      },
      legendItemClick: function () {
        toggleSegmentVisibility(this.chart, this.name);
        return false;
      },
    },
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "parallel-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Product segments across price, rating, sales, inventory, returns & discount (normalized 0–1)",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: DIMENSIONS,
    tickmarkPlacement: "on",
    lineWidth: 0,
    gridLineWidth: 1.5,
    gridLineColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: 0,
    max: 1,
    tickInterval: 0.25,
    title: { text: "Normalized Value", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    gridLineColor: t.grid,
    gridLineWidth: 1,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter: function () {
      const index = this.point.index;
      return `<b>${this.series.name}</b><br>${DIMENSIONS[index]}: ${formatters[index](this.point.custom.real)}`;
    },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: lineSeries,
});
