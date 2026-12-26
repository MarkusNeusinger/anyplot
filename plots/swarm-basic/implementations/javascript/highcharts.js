// anyplot.ai
// swarm-basic: Basic Swarm Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Seeded generator (mulberry32) so the sample is the same on every render
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

// Columns: set these to your data's column names
const GROUP = "Treatment Group"; // role: category
const CRP = "CRP Level (mg/L)"; // role: value

// Data: replace this block with your own records, one object per row
const rand = mulberry32(42);
const specs = [
  { name: "Placebo", mean: 8.2, sd: 2.4, n: 42 },
  { name: "Low Dose", mean: 6.5, sd: 2.1, n: 40 },
  { name: "Med Dose", mean: 4.8, sd: 1.9, n: 40 },
  { name: "High Dose", mean: 3.1, sd: 1.6, n: 38 },
];
const data = specs.flatMap((s) =>
  Array.from({ length: s.n }, () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    return { [GROUP]: s.name, [CRP]: Math.max(0.2, s.mean + z * s.sd) };
  }),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[GROUP]))];
const groups = categories.map((name) => {
  const values = data.filter((d) => d[GROUP] === name).map((d) => d[CRP]).filter((v) => v != null);
  return { name, values, sampleMean: values.reduce((a, b) => a + b, 0) / values.length };
});

// Pixel geometry (CSS px in the 1600 px mount; the PNG is 2x): points are 16 px across
const POINT_RADIUS = 8;
const GAP = 0.5; // clear space between two touching points
const MEAN_BAR_HEIGHT = 3;

// Beeswarm layout in pixel space: each point, in value order, takes the smallest
// sideways offset at which it clears every point already placed. An isolated
// point therefore stays on the center line of its group.
function swarmOffsets(ys, minDist) {
  const placed = [];
  const offsets = new Array(ys.length);
  ys.map((_, i) => i)
    .sort((a, b) => ys[a] - ys[b])
    .forEach((i) => {
      const near = placed.filter((p) => Math.abs(p.y - ys[i]) < minDist);
      const candidates = [0];
      near.forEach((p) => {
        const dx = Math.sqrt(minDist * minDist - (p.y - ys[i]) ** 2);
        candidates.push(p.x - dx, p.x + dx);
      });
      const fits = (x) => near.every((p) => Math.hypot(p.x - x, p.y - ys[i]) >= minDist - 1e-6);
      const x = candidates
        .filter(fits)
        .sort((a, b) => Math.abs(a) - Math.abs(b) || b - a)[0];
      offsets[i] = x;
      placed.push({ x, y: ys[i] });
    });
  return offsets;
}

const [, crpName, crpUnit] = CRP.match(/^(.*?)\s*\((.*)\)$/) ?? [null, CRP, ""];

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "swarm-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories,
    lineWidth: 0,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: GROUP, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    title: { text: CRP, style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    symbolWidth: 28,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    useHTML: false,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      return "<b>" + this.series.name + "</b><br/>" + crpName + ": " + this.y + (crpUnit ? " " + crpUnit : "");
    },
  },
  plotOptions: {
    series: { animation: false, stickyTracking: false },
    scatter: { marker: { symbol: "circle", radius: POINT_RADIUS, lineWidth: 0 } },
  },
  series: [
    ...groups.map((g, i) => ({
      name: g.name,
      type: "scatter",
      color: t.palette[i],
      zIndex: 2,
      opacity: 0.88,
      data: g.values.map((v) => ({ x: i, y: Number(v.toFixed(2)) })),
      showInLegend: false,
    })),
    ...groups.map((g, i) => ({
      // The mean is a thin bar beneath the points, so it hides none of them;
      // it takes no mouse events, so the point under it is the one that answers
      name: "Group mean",
      type: "line",
      color: t.ink,
      lineWidth: MEAN_BAR_HEIGHT,
      zIndex: 1,
      linkedTo: i === 0 ? undefined : ":previous",
      enableMouseTracking: false,
      marker: { enabled: false },
      data: [{ x: i - 0.1, y: Number(g.sampleMean.toFixed(2)) }, { x: i + 0.1, y: Number(g.sampleMean.toFixed(2)) }],
    })),
  ],
});

// Second pass: the axes now have their final scale, so the swarm is laid out in pixels
const xPerPx = (chart.xAxis[0].max - chart.xAxis[0].min) / chart.xAxis[0].len;
groups.forEach((g, i) => {
  const ys = g.values.map((v) => chart.yAxis[0].toPixels(v, true));
  const offsets = swarmOffsets(ys, 2 * POINT_RADIUS + GAP);
  chart.series[i].setData(
    g.values.map((v, k) => ({ x: i + offsets[k] * xPerPx, y: Number(v.toFixed(2)) })),
    false,
  );
  g.left = Math.min(...offsets) - POINT_RADIUS;
  g.right = Math.max(...offsets) + POINT_RADIUS;
});
groups.forEach((g, i) => {
  const mean = Number(g.sampleMean.toFixed(2));
  chart.series[groups.length + i].setData(
    [
      { x: i + g.left * xPerPx, y: mean },
      {
        x: i + g.right * xPerPx,
        y: mean,
        dataLabels: {
          enabled: true,
          allowOverlap: true,
          crop: false,
          overflow: "allow",
          align: "left",
          x: 6,
          verticalAlign: "middle",
          format: "mean " + g.sampleMean.toFixed(1),
          style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "2px " + t.pageBg },
        },
      },
    ],
    false,
  );
});
chart.redraw(false);
