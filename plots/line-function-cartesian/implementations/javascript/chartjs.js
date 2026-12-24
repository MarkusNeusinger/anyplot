// anyplot.ai
// line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the profit function, one quadratic piece a·m² + b·m + c per range of members
const PIECES = [
  { from: 0, to: 8, a: -0.5, b: 6, c: -12 }, // one climbing hall
  { from: 8, to: 10, a: -0.5, b: 6, c: -15 }, // a second hall rented from 800 members on
];

// Columns: set these to your data's column names
const SEGMENT = "Segment"; // role: segment
const MEMBERS = "Members (hundreds)"; // role: x
const PROFIT = "Profit (k€ per month)"; // role: y
const POINT = "Point"; // role: point

// Data: replace this block with your own records, one object per row
const ROWS_PER_PIECE = 400;
const data = PIECES.flatMap((piece, k) => {
  const last = k === PIECES.length - 1;
  const disc = piece.b ** 2 - 4 * piece.a * piece.c;
  const roots = disc < 0 ? [] : [-1, 1].map((s) => (-piece.b + s * Math.sqrt(disc)) / (2 * piece.a));
  const candidates = [
    ...roots.map((m) => [m, "root"]),
    [-piece.b / (2 * piece.a), piece.a < 0 ? "maximum" : "minimum"],
    [0, "y-intercept"],
  ].filter(([m]) => m >= piece.from && (last ? m <= piece.to : m < piece.to));
  if (k > 0) candidates.push([piece.from, "filled end"]);
  if (!last) candidates.push([piece.to, "open end"]);
  const keyPoints = new Map();
  candidates.forEach(([m, name]) => keyPoints.set(m, [...new Set([...(keyPoints.get(m) ?? []), name])]));
  const samples = Array.from({ length: ROWS_PER_PIECE }, (_, i) => piece.from + ((piece.to - piece.from) * i) / (ROWS_PER_PIECE - 1));
  return [
    ...samples.filter((m) => !keyPoints.has(m)).map((m) => [m, null]),
    ...[...keyPoints].map(([m, names]) => [m, names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0]]),
  ]
    .sort((p, q) => p[0] - q[0])
    .map(([m, point]) => ({ [SEGMENT]: k + 1, [MEMBERS]: m, [PROFIT]: piece.a * m * m + piece.b * m + piece.c, [POINT]: point }));
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SEGMENT] != null && Number.isFinite(d[MEMBERS]) && Number.isFinite(d[PROFIT]));
const segments = [...new Set(rows.map((d) => d[SEGMENT]))];
const keyRows = rows.filter((d) => d[POINT] != null && d[POINT] !== "");
const isOpenEnd = (d) => /open end/.test(d[POINT]);
const toXY = (d) => ({ x: d[MEMBERS], y: d[PROFIT] });

// Numbers as a textbook prints them: at most two decimals, real minus signs, whole numbers bare
const fmt = (v) => {
  const r = Math.abs(v) < 0.01 && v !== 0 ? Number(v.toPrecision(2)) : Math.round(v * 100) / 100;
  return String(r === 0 ? 0 : r).replace("-", "−");
};
const niceStep = (span) => {
  const p = 10 ** Math.floor(Math.log10(span));
  const f = span / p;
  return (f < 1.5 ? 1 : f < 3.5 ? 2 : f < 7.5 ? 5 : 10) * p;
};

const xs = rows.map((d) => d[MEMBERS]);
const ys = rows.map((d) => d[PROFIT]);
const [xLo, xHi] = [Math.min(0, ...xs), Math.max(0, ...xs)];
const [yLo, yHi] = [Math.min(0, ...ys), Math.max(0, ...ys)];
const xSpan = xHi - xLo || 1;
const ySpan = yHi - yLo || 1;

// Formula text, one line per piece of the function
const term = (coef, power) => {
  if (coef === 0) return "";
  const mag = Math.abs(coef) === 1 && power > 0 ? "" : fmt(Math.abs(coef));
  return `${coef < 0 ? "−" : "+"}${mag}${power === 2 ? "m²" : power === 1 ? "m" : ""}`;
};
const formulaLines = PIECES.map((p, k) => {
  const poly = [term(p.a, 2), term(p.b, 1), term(p.c, 0)].filter(Boolean).join(" ").replace(/^\+/, "").replace(/ ([+−])/g, " $1 ");
  const range = k === PIECES.length - 1 ? `m ≥ ${fmt(p.from)}` : `${fmt(p.from)} ≤ m < ${fmt(p.to)}`;
  return `P(m) = ${poly}   for ${range}`;
});

const FONT = "Inter, 'Helvetica Neue', Arial, sans-serif";
const title = "Bouldering Gym Profit · line-function-cartesian · javascript · chartjs · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / title.length));

// Axis arrows, axis names, point labels and the formula, placed clear of the curve
const cartesianLabels = {
  id: "cartesianLabels",
  afterDraw(chart) {
    const { ctx, chartArea: area } = chart;
    const { x, y } = chart.scales;
    const ox = x.getPixelForValue(0);
    const oy = y.getPixelForValue(0);
    ctx.save();

    // Arrowheads on the positive ends of both axes
    ctx.fillStyle = t.inkSoft;
    ctx.beginPath();
    ctx.moveTo(area.right + 6, oy);
    ctx.lineTo(area.right - 14, oy - 8);
    ctx.lineTo(area.right - 14, oy + 8);
    ctx.closePath();
    ctx.moveTo(ox, area.top - 6);
    ctx.lineTo(ox - 8, area.top + 14);
    ctx.lineTo(ox + 8, area.top + 14);
    ctx.closePath();
    ctx.fill();

    // Axis names beside the arrowheads
    ctx.fillStyle = t.ink;
    ctx.font = `500 18px ${FONT}`;
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(MEMBERS, area.right - 4, oy - 14);
    const xName = ctx.measureText(MEMBERS).width;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText(PROFIT, ox + 16, area.top - 4);
    const yName = ctx.measureText(PROFIT).width;

    // Obstacles: curve samples, markers, axis lines, tick label bands, axis names
    const curve = rows.map((d) => [x.getPixelForValue(d[MEMBERS]), y.getPixelForValue(d[PROFIT])]);
    const boxes = [
      { l: area.left, r: area.right, t: oy - 2, b: oy + 28 },
      { l: ox - 64, r: ox + 2, t: area.top, b: area.bottom },
      { l: area.right - 4 - xName, r: area.right, t: oy - 36, b: oy - 14 },
      { l: ox + 16, r: ox + 16 + yName, t: area.top - 4, b: area.top + 18 },
      ...keyRows.map((d) => {
        const [px, py] = [x.getPixelForValue(d[MEMBERS]), y.getPixelForValue(d[PROFIT])];
        return { l: px - 11, r: px + 11, t: py - 11, b: py + 11 };
      }),
    ];
    const gap = (a, b) => Math.hypot(Math.max(0, b.l - a.r, a.l - b.r), Math.max(0, b.t - a.b, a.t - b.b));
    const curveGap = (box) => Math.min(...curve.map(([px, py]) => gap(box, { l: px, r: px, t: py, b: py })));
    const clearance = (box) => {
      const inside = box.l >= area.left + 4 && box.r <= area.right - 4 && box.t >= area.top + 4 && box.b <= area.bottom - 4;
      return inside ? Math.min(curveGap(box), ...boxes.map((o) => gap(box, o))) : -Infinity;
    };

    // Point labels: names and coordinates, the ends of a jump coordinates only
    ctx.font = `16px ${FONT}`;
    keyRows.forEach((d) => {
      const names = d[POINT].split(/, | and /).filter((n) => !/end$/.test(n));
      const coords = `(${fmt(d[MEMBERS])}, ${fmt(d[PROFIT])})`;
      const text = names.length ? `${names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0]} ${coords}` : coords;
      const [px, py] = [x.getPixelForValue(d[MEMBERS]), y.getPixelForValue(d[PROFIT])];
      const w = ctx.measureText(text).width;
      const h = 18;
      let best = null;
      [20, 36, 64, 110].some((ring, ri) => {
        Array.from({ length: 16 }, (_, i) => -Math.PI / 2 + (i * Math.PI) / 8).forEach((ang) => {
          const cx = px + Math.cos(ang) * (ring + w / 2);
          const cy = py + Math.sin(ang) * (ring + h / 2);
          const box = { l: cx - w / 2, r: cx + w / 2, t: cy - h / 2, b: cy + h / 2 };
          const score = Math.min(clearance(box), 24);
          if (score >= 8 && (!best || score > best.score)) best = { box, score, cx, cy, ri };
        });
        return best !== null;
      });
      if (!best) return;
      if (best.ri > 1) {
        ctx.strokeStyle = t.inkSoft;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(Math.min(Math.max(px, best.box.l), best.box.r), Math.min(Math.max(py, best.box.t), best.box.b));
        ctx.lineTo(px, py);
        ctx.stroke();
      }
      ctx.fillStyle = t.ink;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(text, best.cx, best.cy);
      boxes.push(best.box);
    });

    // Formula block: as close to the curve as a clear 30 px margin allows
    ctx.font = `italic 18px ${FONT}`;
    const fw = Math.max(...formulaLines.map((s) => ctx.measureText(s).width));
    const fh = formulaLines.length * 26;
    let spot = null;
    for (let cy = area.top + fh / 2; cy <= area.bottom - fh / 2; cy += 12) {
      for (let cx = area.left + fw / 2; cx <= area.right - fw / 2; cx += 12) {
        const box = { l: cx - fw / 2, r: cx + fw / 2, t: cy - fh / 2, b: cy + fh / 2 };
        if (clearance(box) < 30) continue;
        const dist = curveGap(box);
        if (!spot || dist < spot.dist) spot = { box, dist };
      }
    }
    if (spot) {
      ctx.fillStyle = t.ink;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      formulaLines.forEach((s, i) => ctx.fillText(s, spot.box.l, spot.box.t + 13 + i * 26));
    }
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...segments.map((seg) => ({
        label: `${SEGMENT} ${seg}`,
        data: rows.filter((d) => d[SEGMENT] === seg).sort((p, q) => p[MEMBERS] - q[MEMBERS]).map(toXY),
        showLine: true,
        borderColor: t.palette[0],
        borderWidth: 4.5,
        pointRadius: 0,
        pointHoverRadius: 0,
        order: 2,
      })),
      {
        label: "Key points",
        data: keyRows.filter((d) => !isOpenEnd(d)).map(toXY),
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 2,
        pointRadius: 9,
        order: 0,
      },
      {
        label: "Open ends",
        data: keyRows.filter(isOpenEnd).map(toXY),
        backgroundColor: t.pageBg,
        borderColor: t.palette[0],
        borderWidth: 3.5,
        pointRadius: 8.5,
        order: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 12, right: 40, bottom: 24, left: 24 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleSize, weight: "600", family: FONT }, padding: { bottom: 28 } },
      legend: { display: false },
      tooltip: { callbacks: { label: (c) => `(${fmt(c.parsed.x)}, ${fmt(c.parsed.y)})` } },
    },
    scales: {
      x: {
        type: "linear",
        position: { y: 0 },
        min: xLo - 0.07 * xSpan,
        max: xHi + 0.07 * xSpan,
        grid: { color: t.grid, drawTicks: false },
        border: { color: t.inkSoft, width: 2 },
        ticks: {
          stepSize: niceStep(xSpan / 10),
          includeBounds: false,
          padding: 8,
          color: t.inkSoft,
          font: { size: 15, family: FONT },
          maxRotation: 0,
          callback: (v) => (v === 0 ? "" : fmt(v)),
        },
      },
      y: {
        type: "linear",
        position: { x: 0 },
        min: yLo - 0.1 * ySpan,
        max: yHi + 0.16 * ySpan,
        grid: { color: t.grid, drawTicks: false },
        border: { color: t.inkSoft, width: 2 },
        ticks: {
          stepSize: niceStep(ySpan / 8),
          includeBounds: false,
          color: t.inkSoft,
          font: { size: 15, family: FONT },
          // a y axis placed at x = 0 ignores ticks.padding, so two en spaces keep the labels off the axis markers
          callback: (v) => (v === 0 ? "" : `${fmt(v)}  `),
        },
      },
    },
  },
  plugins: [cartesianLabels],
});
