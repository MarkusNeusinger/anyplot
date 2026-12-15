// anyplot.ai
// scatter-annotated: Annotated Scatter Plot with Text Labels
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NAME = "Company"; // role: label
const REVENUE = "Annual Revenue ($M)"; // role: x
const VALUATION = "Valuation ($M)"; // role: y

// Constants
const OUTLIER_Z = 2; // a residual beyond this many standard deviations from the fit is an outlier

// Data: replace this block with your own records, one object per row
const data = [
  { [NAME]: "Nimbusly", [REVENUE]: 8, [VALUATION]: 31 },
  { [NAME]: "Quantara", [REVENUE]: 42, [VALUATION]: 144 },
  { [NAME]: "Fernwave", [REVENUE]: 15, [VALUATION]: 72 },
  { [NAME]: "Ledgerly", [REVENUE]: 95, [VALUATION]: 333 },
  { [NAME]: "Brightloom", [REVENUE]: 28, [VALUATION]: 108 },
  { [NAME]: "Cursive AI", [REVENUE]: 6, [VALUATION]: 30 },
  { [NAME]: "Solstice Bio", [REVENUE]: 61, [VALUATION]: 208 },
  { [NAME]: "Meadowstack", [REVENUE]: 33, [VALUATION]: 95 },
  { [NAME]: "Vantage Grid", [REVENUE]: 110, [VALUATION]: 351 },
  { [NAME]: "Pixelforge", [REVENUE]: 19, [VALUATION]: 51 },
  { [NAME]: "Cobalt Route", [REVENUE]: 47, [VALUATION]: 149 },
  { [NAME]: "Driftline", [REVENUE]: 12, [VALUATION]: 66 },
  { [NAME]: "Harborlytics", [REVENUE]: 75, [VALUATION]: 266 },
  { [NAME]: "Kelvin Labs", [REVENUE]: 24, [VALUATION]: 90 },
  { [NAME]: "Origami Cloud", [REVENUE]: 55, [VALUATION]: 340 },
  { [NAME]: "Tundra Works", [REVENUE]: 88, [VALUATION]: 125 },
];

// Plot: reads only data and the constants above
// Outliers: points far from the least-squares line through all points
const valid = data.filter((d) => d[REVENUE] != null && d[VALUATION] != null);
const meanX = valid.reduce((s, d) => s + d[REVENUE], 0) / valid.length;
const meanY = valid.reduce((s, d) => s + d[VALUATION], 0) / valid.length;
const slope =
  valid.reduce((s, d) => s + (d[REVENUE] - meanX) * (d[VALUATION] - meanY), 0) /
  valid.reduce((s, d) => s + (d[REVENUE] - meanX) ** 2, 0);
const residuals = valid.map((d) => d[VALUATION] - (meanY + slope * (d[REVENUE] - meanX)));
const residualSd = Math.sqrt(residuals.reduce((s, r) => s + r * r, 0) / valid.length);
const points = valid.map((d, i) => ({
  x: d[REVENUE],
  y: d[VALUATION],
  label: d[NAME],
  outlier: residualSd > 0 && Math.abs(residuals[i]) > OUTLIER_Z * residualSd,
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const LABEL_H = 20;
const RADIUS = (p) => (p.outlier ? 13 : 9);
const GAPS = [8, 26, 46, 68];
const ANGLES = Array.from({ length: 12 }, (_, k) => (k * Math.PI) / 6);

// Box of a label for a point, anchored `gap` px away at `angle` and growing away from the point
const labelBox = (px, py, r, w, angle, gap) => {
  const c = Math.cos(angle);
  const s = Math.sin(angle);
  const ax = px + c * (r + gap);
  const ay = py + s * (r + gap);
  const x0 = c > 0.3 ? ax : c < -0.3 ? ax - w : ax - w / 2;
  const y0 = s > 0.3 ? ay : s < -0.3 ? ay - LABEL_H : ay - LABEL_H / 2;
  return { x0, y0, x1: x0 + w, y1: y0 + LABEL_H };
};
const overlapArea = (a, b) =>
  Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));
const nearest = (b, x, y) => ({ x: Math.min(b.x1, Math.max(b.x0, x)), y: Math.min(b.y1, Math.max(b.y0, y)) });
const circleHitsBox = (b, cx, cy, r) => {
  const n = nearest(b, cx, cy);
  return Math.hypot(n.x - cx, n.y - cy) < r + 2;
};
// does the segment from (x0,y0) to (x1,y1) pass through the box?
const segmentHitsBox = (b, x0, y0, x1, y1) => {
  for (let k = 0; k <= 20; k++) {
    const x = x0 + ((x1 - x0) * k) / 20;
    const y = y0 + ((y1 - y0) * k) / 20;
    if (x > b.x0 - 2 && x < b.x1 + 2 && y > b.y0 - 2 && y < b.y1 + 2) return true;
  }
  return false;
};

// Labels move, points never do: each label takes the free spot near its point
// that avoids other labels, markers and leader lines.
const pointLabelsPlugin = {
  id: "pointLabels",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    const px = chart.getDatasetMeta(0).data;
    ctx.save();
    ctx.textBaseline = "middle";

    const items = px.map((el, i) => {
      const p = points[i];
      ctx.font = p.outlier ? "700 15px sans-serif" : "500 14px sans-serif";
      return { p, x: el.x, y: el.y, r: RADIUS(p), w: ctx.measureText(p.label).width + 8, font: ctx.font };
    });
    // crowded points choose first, so they get the freest spots
    const crowd = (a) => items.filter((b) => b !== a && Math.hypot(a.x - b.x, a.y - b.y) < 90).length;
    const order = [...items].sort((a, b) => crowd(b) - crowd(a));
    const placed = [];

    order.forEach((it) => {
      let best = null;
      GAPS.forEach((gap) => {
        ANGLES.forEach((angle) => {
          const box = labelBox(it.x, it.y, it.r, it.w, angle, gap);
          const anchor = nearest(box, it.x, it.y);
          let cost = gap * 2 + (Math.abs(Math.sin(angle)) > 0.9 ? 6 : 0);
          if (box.x0 < chartArea.left || box.x1 > chart.width - 6 || box.y0 < chartArea.top || box.y1 > chartArea.bottom) cost += 5000;
          items.forEach((o) => {
            if (circleHitsBox(box, o.x, o.y, o.r)) cost += 3000;
          });
          placed.forEach((q) => {
            cost += overlapArea(box, { x0: q.box.x0 - 3, y0: q.box.y0 - 1, x1: q.box.x1 + 3, y1: q.box.y1 + 1 }) * 10;
            if (segmentHitsBox(box, q.anchor.x0, q.anchor.y0, q.anchor.x1, q.anchor.y1)) cost += 2000;
            if (segmentHitsBox(q.box, it.x, it.y, anchor.x, anchor.y)) cost += 2000;
          });
          if (!best || cost < best.cost) best = { cost, box, anchor: { x0: it.x, y0: it.y, x1: anchor.x, y1: anchor.y } };
        });
      });
      placed.push({ it, ...best });
    });

    placed.forEach(({ it, box, anchor }) => {
      const len = Math.hypot(anchor.x1 - anchor.x0, anchor.y1 - anchor.y0);
      if (len > it.r + 4) {
        // thin leader line from the marker edge to the label
        const ux = (anchor.x1 - anchor.x0) / len;
        const uy = (anchor.y1 - anchor.y0) / len;
        ctx.strokeStyle = t.inkSoft;
        ctx.globalAlpha = 0.5;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(it.x + ux * it.r, it.y + uy * it.r);
        ctx.lineTo(anchor.x1, anchor.y1);
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      ctx.fillStyle = t.ink;
      ctx.font = it.font;
      ctx.textAlign = "left";
      ctx.fillText(it.p.label, box.x0 + 4, (box.y0 + box.y1) / 2);
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Startups",
        data: points,
        // Outliers render at full opacity and a larger radius so they stand
        // out from the ~70%-alpha trend cloud they deviate from.
        backgroundColor: points.map((p) => (p.outlier ? t.palette[0] : `${t.palette[0]}B3`)),
        borderColor: t.pageBg,
        borderWidth: 1.5,
        pointRadius: points.map(RADIUS),
        pointHoverRadius: points.map(RADIUS),
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 40, right: 40, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "scatter-annotated · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        title: { display: true, text: REVENUE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
      },
      y: {
        type: "linear",
        title: { display: true, text: VALUATION, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
      },
    },
  },
  plugins: [pointLabelsPlugin],
});
