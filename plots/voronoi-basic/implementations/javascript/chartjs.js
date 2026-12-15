// anyplot.ai
// voronoi-basic: Voronoi Diagram for Spatial Partitioning
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Distance East (km)"; // role: x
const Y = "Distance North (km)"; // role: y
const LABEL = "Store"; // role: label

// Data: retail store locations across a 100 km x 100 km metro region
const data = [
  { [LABEL]: "Harborview", [X]: 15.5, [Y]: 8.5 },
  { [LABEL]: "Millbrook", [X]: 32.5, [Y]: 14.5 },
  { [LABEL]: "Southgate", [X]: 66.5, [Y]: 17.5 },
  { [LABEL]: "Lakeside", [X]: 85.5, [Y]: 9.5 },
  { [LABEL]: "Westfield", [X]: 14.5, [Y]: 40.5 },
  { [LABEL]: "Old Town", [X]: 33.5, [Y]: 35.5 },
  { [LABEL]: "Riverside", [X]: 67.5, [Y]: 32.5 },
  { [LABEL]: "Eastport", [X]: 84.5, [Y]: 41.5 },
  { [LABEL]: "Pinewood", [X]: 10.5, [Y]: 67.5 },
  { [LABEL]: "Central", [X]: 40.5, [Y]: 59.5 },
  { [LABEL]: "Maple Hill", [X]: 57.5, [Y]: 58.5 },
  { [LABEL]: "Brighton", [X]: 91.5, [Y]: 64.5 },
  { [LABEL]: "Oakridge", [X]: 13.5, [Y]: 82.5 },
  { [LABEL]: "Northgate", [X]: 33.5, [Y]: 90.5 },
  { [LABEL]: "Fairview", [X]: 67.5, [Y]: 91.5 },
  { [LABEL]: "Summit", [X]: 84.5, [Y]: 85.5 },
];

// Plot: reads only data and the constants above
const colors = data.map((_, i) => t.palette[i % t.palette.length]);
const axisMax = Math.ceil(Math.max(...data.flatMap((d) => [d[X], d[Y]])) / 10) * 10;

const hexToRgba = (hex, alpha) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${alpha})`;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Clip a convex polygon (in canvas pixel space) to the half-plane closer to
// `site` than `other` (Sutherland-Hodgman against the perpendicular bisector).
// Intersecting the frame with one bisector per neighbor gives the exact cell.
function clipToBisector(poly, site, other) {
  const midX = (site.x + other.x) / 2;
  const midY = (site.y + other.y) / 2;
  const dx = other.x - site.x;
  const dy = other.y - site.y;
  const side = (p) => (p.x - midX) * dx + (p.y - midY) * dy;

  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const curr = poly[i];
    const next = poly[(i + 1) % poly.length];
    const currSide = side(curr);
    const nextSide = side(next);
    if (currSide < 0) out.push(curr);
    if (currSide < 0 !== nextSide < 0) {
      const tRatio = currSide / (currSide - nextSide);
      out.push({ x: curr.x + tRatio * (next.x - curr.x), y: curr.y + tRatio * (next.y - curr.y) });
    }
  }
  return out;
}

// Chart.js has no Voronoi type: the plugin fills the cells behind the seed
// points (computed in pixel space) and labels the seeds on top.
const voronoiCells = {
  id: "voronoiCells",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const sites = data.map((d) => ({ x: scales.x.getPixelForValue(d[X]), y: scales.y.getPixelForValue(d[Y]) }));

    ctx.save();
    sites.forEach((site, i) => {
      let cell = [
        { x: chartArea.left, y: chartArea.top },
        { x: chartArea.right, y: chartArea.top },
        { x: chartArea.right, y: chartArea.bottom },
        { x: chartArea.left, y: chartArea.bottom },
      ];
      sites.forEach((other, j) => {
        if (i !== j) cell = clipToBisector(cell, site, other);
      });
      if (cell.length < 3) return;

      ctx.beginPath();
      cell.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath();
      ctx.fillStyle = hexToRgba(colors[i], 0.32);
      ctx.fill();
      ctx.strokeStyle = t.pageBg;
      ctx.lineWidth = 4;
      ctx.stroke();
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "600 16px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    data.forEach((d) => {
      ctx.fillText(d[LABEL], scales.x.getPixelForValue(d[X]), scales.y.getPixelForValue(d[Y]) - 20);
    });
    ctx.restore();
  },
};

const title = "voronoi-basic · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.round(26 * (title.length > 67 ? 67 / title.length : 1));

new Chart(canvas, {
  type: "scatter",
  plugins: [voronoiCells],
  data: {
    datasets: [
      {
        label: "Store locations",
        data: data.map((d) => ({ x: d[X], y: d[Y] })),
        pointBackgroundColor: colors,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 3,
        pointRadius: 14,
        pointHoverRadius: 14,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 16 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleFontSize },
        padding: { top: 12, bottom: 16 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        min: 0,
        max: axisMax,
        ticks: { color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
        title: { display: true, text: X, color: t.ink, font: { size: 20 } },
      },
      y: {
        min: 0,
        max: axisMax,
        ticks: { color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
        title: { display: true, text: Y, color: t.ink, font: { size: 20 } },
      },
    },
  },
});
