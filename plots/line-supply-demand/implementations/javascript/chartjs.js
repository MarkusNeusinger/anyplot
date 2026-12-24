// anyplot.ai
// line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CURVE = "Curve"; // role: curve
const QUANTITY = "Quantity (thousand GPU-hours per day)"; // role: quantity
const PRICE = "Price (dollars per GPU-hour)"; // role: price

// Data: replace this block with your own records, one object per row
// Spot market for rented cloud GPU time: a gently curved demand, a straight supply,
// and the supply after a new data center comes online
const curveFormulas = [
  ["Demand", (q) => 7 - 0.11 * q + 0.0005 * q * q],
  ["Supply", (q) => 0.5 + 0.04 * q],
  ["Supply with new data center", (q) => 0.1 + 0.035 * q],
];
const data = curveFormulas.flatMap(([name, price]) =>
  Array.from({ length: 161 }, (_, i) => ({ [CURVE]: name, [QUANTITY]: i / 2, [PRICE]: Math.round(price(i / 2) * 1e4) / 1e4 })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CURVE] != null && Number.isFinite(d[QUANTITY]) && Number.isFinite(d[PRICE]));
const curves = [...new Set(rows.map((d) => d[CURVE]))].map((name) => {
  const pts = rows
    .filter((d) => d[CURVE] === name)
    .map((d) => ({ x: d[QUANTITY], y: d[PRICE] }))
    .sort((a, b) => a.x - b.x);
  return { name, pts, falling: pts.length > 1 && pts[pts.length - 1].y < pts[0].y };
});
// the first falling curve is demand, the first rising one supply; any further curve is a shift of its original
const demand = curves.find((c) => c.falling);
const supply = curves.find((c) => !c.falling);
curves.forEach((c) => {
  c.original = c.falling ? demand : supply;
  c.color = c.falling ? t.palette[0] : t.palette[1];
});

// price of a curve at quantity q, interpolated between its rows
const priceAt = (pts, q) => {
  const i = pts.findIndex((p) => p.x >= q);
  if (i < 0) return NaN;
  if (i === 0) return pts[0].x === q ? pts[0].y : NaN;
  const [a, b] = [pts[i - 1], pts[i]];
  return a.y + ((b.y - a.y) * (q - a.x)) / (b.x - a.x);
};

// first point where the falling curve drops to or below the rising one
const crossing = (down, up) => {
  const gaps = down.pts.map((p) => ({ x: p.x, v: p.y - priceAt(up.pts, p.x) })).filter((g) => Number.isFinite(g.v));
  const i = gaps.findIndex((g, k) => k > 0 && gaps[k - 1].v > 0 && g.v <= 0);
  if (i < 0) return null;
  const [a, b] = [gaps[i - 1], gaps[i]];
  const x = a.x + ((b.x - a.x) * a.v) / (a.v - b.v);
  return { x, y: priceAt(down.pts, x) };
};

// the curve from the price axis to the equilibrium, and the area between it and the price line (trapezoidal rule)
const surplus = (pts, eq) => {
  const seg = [...pts.filter((p) => p.x < eq.x), { x: eq.x, y: eq.y }];
  const area = seg
    .slice(1)
    .reduce((s, p, k) => s + ((Math.abs(seg[k].y - eq.y) + Math.abs(p.y - eq.y)) / 2) * (p.x - seg[k].x), 0);
  return { seg, area };
};

const unitOf = (label) => (label.match(/\(([^)]+)\)/) || [])[1] || label;
const quantityUnit = unitOf(QUANTITY);
const priceUnit = unitOf(PRICE);
// money unit: the price's currency in place of the traded item in the quantity's unit
const [currency, item = ""] = priceUnit.split(" per ");
const at = item ? quantityUnit.indexOf(item) : -1;
const moneyUnit =
  at >= 0
    ? quantityUnit.slice(0, at) + currency + quantityUnit.slice(at + item.length).replace(/^s\b/, "")
    : `${priceUnit} × ${quantityUnit}`;
const fmt = (v) => Number(v.toPrecision(3)).toLocaleString("en-US");
const alpha = (hex, a) => hex + Math.round(a * 255).toString(16).padStart(2, "0");

const eq = demand && supply ? crossing(demand, supply) : null;
const datasets = [];
const labels = [];
if (eq) {
  const consumer = surplus(demand.pts, eq);
  const producer = surplus(supply.pts, eq);
  [
    [consumer, demand, "Consumer surplus"],
    [producer, supply, "Producer surplus"],
  ].forEach(([s, c, name]) => {
    datasets.push({
      data: s.seg,
      fill: { value: eq.y },
      backgroundColor: alpha(c.color, 0.28),
      borderWidth: 0,
      pointRadius: 0,
    });
    labels.push({
      // centred between two price gridlines so none runs through the text
      x: eq.x / 6.5,
      y: Math.floor((s.seg[0].y + 2 * eq.y) / 3) + 0.5,
      lines: [name, `${fmt(s.area)} ${moneyUnit}`],
      align: "center",
    });
  });
}

curves.forEach((c) => {
  const shifted = c !== c.original;
  datasets.push({
    label: c.name,
    data: c.pts,
    borderColor: c.color,
    borderWidth: shifted ? 3.5 : 5,
    borderDash: shifted ? [14, 9] : [],
    pointRadius: 0,
    fill: false,
  });
  const end = c.pts[c.pts.length - 1];
  if (end) labels.push({ x: end.x, y: end.y, dx: 14, lines: [c.name], align: "left", color: c.color });
});

if (eq) {
  datasets.push({
    data: [
      { x: eq.x, y: 0 },
      { x: eq.x, y: eq.y },
      { x: 0, y: eq.y },
    ],
    borderColor: t.inkSoft,
    borderWidth: 2.5,
    borderDash: [9, 7],
    pointRadius: 0,
    fill: false,
  });
  const marks = [{ ...eq, title: "Equilibrium", hollow: false, avoid: supply, side: "above" }];
  curves
    .filter((c) => c !== c.original)
    .forEach((c) => {
      const p = crossing(c.falling ? c : demand, c.falling ? supply : c);
      if (p) marks.push({ ...p, title: "New equilibrium", hollow: true, avoid: demand, side: "below" });
    });
  marks.forEach((m) => {
    datasets.push({
      data: [{ x: m.x, y: m.y }],
      showLine: false,
      order: -1,
      pointRadius: 10,
      pointHoverRadius: 10,
      pointBackgroundColor: m.hollow ? t.pageBg : t.ink,
      pointHoverBackgroundColor: m.hollow ? t.pageBg : t.ink,
      pointBorderColor: t.ink,
      pointHoverBorderColor: t.ink,
      pointBorderWidth: 3,
      pointHoverBorderWidth: 3,
    });
    labels.push({
      x: m.x,
      y: m.y,
      lines: [m.title, `${fmt(m.x)} ${quantityUnit}`, `${fmt(m.y)} ${priceUnit}`],
      align: "left",
      avoid: m.avoid.pts,
      side: m.side,
    });
  });
}

// text for the areas, the curve ends and the equilibria, drawn over the datasets
const textLayer = {
  id: "textLayer",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const lineH = 22;
    labels.forEach((l) => {
      ctx.save();
      ctx.font = "16px sans-serif";
      const width = Math.max(...l.lines.map((s) => ctx.measureText(s).width));
      let px = scales.x.getPixelForValue(l.x) + (l.dx || 0);
      let top = scales.y.getPixelForValue(l.y) - (l.lines.length * lineH) / 2;
      if (l.avoid) {
        // beside the marker, clear of the named curve across the label's whole width
        px += 30;
        const last = l.avoid[l.avoid.length - 1].x;
        const ends = [px, px + width]
          .map((p) => scales.y.getPixelForValue(priceAt(l.avoid, Math.min(last, scales.x.getValueForPixel(p)))))
          .filter(Number.isFinite);
        const markY = scales.y.getPixelForValue(l.y);
        top =
          l.side === "above"
            ? Math.min(markY - 30, ...ends.map((e) => e - 16)) - l.lines.length * lineH
            : Math.max(markY + 30, ...ends.map((e) => e + 16));
      }
      if (l.avoid) {
        // page-coloured backing hides the gridline behind the text; a short leader joins label and marker
        const box = [px - 6, top - 4, px + width + 6, top + l.lines.length * lineH + 2];
        const mx = scales.x.getPixelForValue(l.x);
        const my = scales.y.getPixelForValue(l.y);
        const tx = Math.min(Math.max(mx, box[0]), box[2]);
        const ty = Math.min(Math.max(my, box[1]), box[3]);
        const len = Math.hypot(tx - mx, ty - my);
        ctx.fillStyle = t.pageBg;
        ctx.fillRect(box[0], box[1], box[2] - box[0], box[3] - box[1]);
        ctx.strokeStyle = t.ink;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(mx + ((tx - mx) * 13) / len, my + ((ty - my) * 13) / len);
        ctx.lineTo(tx, ty);
        ctx.stroke();
      }
      ctx.textAlign = l.align;
      ctx.textBaseline = "top";
      l.lines.forEach((s, i) => {
        ctx.font = `${i === 0 ? "bold " : ""}16px sans-serif`;
        ctx.fillStyle = i === 0 && l.color ? l.color : t.ink;
        ctx.fillText(s, px, top + i * lineH);
      });
      ctx.restore();
    });
  },
};

const title = "Cloud GPU Spot Market · line-supply-demand · javascript · chartjs · anyplot.ai";
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  plugins: [textLayer],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 290, bottom: 8, left: 12 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: Math.round(22 * Math.min(1, 67 / title.length)), weight: "600" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: { filter: (item) => item.dataset.label != null },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { color: t.inkSoft, width: 1.5 },
        title: { display: true, text: QUANTITY, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: 0,
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { color: t.inkSoft, width: 1.5 },
        title: { display: true, text: PRICE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
