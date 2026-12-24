// anyplot.ai
// line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the function f(x) = tan(x) − 4x, its derivative and the plotted window
const f = (x) => Math.tan(x) - 4 * x;
const df = (x) => 1 / Math.cos(x) ** 2 - 4;
const FORMULA = "f(x) = tan(x) − 4x";
const DOMAIN = [-2.9, 2.9];
const Y_LIMIT = 13.5;
const EDGE = 0.0008; // how close the samples come to a vertical asymptote
const POLES = Array.from({ length: 9 }, (_, i) => Math.PI / 2 + (i - 4) * Math.PI).filter((p) => p > DOMAIN[0] && p < DOMAIN[1]);
const BOUNDS = [DOMAIN[0], ...POLES, DOMAIN[1]];
const PIECES = BOUNDS.slice(0, -1).map((lo, k) => ({
  from: lo + (k > 0 ? EDGE : 0),
  to: BOUNDS[k + 1] - (k < POLES.length ? EDGE : 0),
}));

// Columns: set these to your data's column names
const SEGMENT = "segment"; // role: segment
const X = "x"; // role: x
const Y = "y"; // role: y
const POINT = "point"; // role: point

// Data: replace this block with your own records, one object per row
const ROWS_PER_PIECE = 1000;
const round9 = (v) => Math.round(v * 1e9) / 1e9;
// sign changes of g on a fine grid, refined by bisection
const zerosOf = (g, a, b) => {
  const grid = Array.from({ length: 2001 }, (_, i) => a + ((b - a) * i) / 2000);
  return grid.slice(0, -1).flatMap((lo, i) => {
    let [l, h] = [lo, grid[i + 1]];
    if (g(l) >= 0 === g(h) >= 0) return [];
    Array.from({ length: 60 }).forEach(() => {
      const m = (l + h) / 2;
      if (g(l) >= 0 === g(m) >= 0) l = m;
      else h = m;
    });
    return [{ x: round9((l + h) / 2), rising: g(h) >= 0 }];
  });
};
const data = PIECES.flatMap((piece, k) => {
  const keyPoints = new Map();
  const add = (x, name) => keyPoints.set(x, [...new Set([...(keyPoints.get(x) ?? []), name])]);
  zerosOf(f, piece.from, piece.to).forEach((z) => add(z.x, "root"));
  zerosOf(df, piece.from, piece.to).forEach((z) => add(z.x, z.rising ? "minimum" : "maximum"));
  if (piece.from <= 0 && piece.to >= 0) add(0, "y-intercept");
  const samples = Array.from({ length: ROWS_PER_PIECE }, (_, i) => piece.from + ((piece.to - piece.from) * i) / (ROWS_PER_PIECE - 1));
  return [
    ...samples.filter((x) => !keyPoints.has(x)).map((x) => [x, null]),
    ...[...keyPoints].map(([x, names]) => [x, names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0]]),
  ]
    .sort((p, q) => p[0] - q[0])
    .map(([x, point]) => ({ [SEGMENT]: k + 1, [X]: x, [Y]: Math.round(f(x) * 1e6) / 1e6, [POINT]: point }));
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SEGMENT] != null && Number.isFinite(d[X]) && Number.isFinite(d[Y]));
const segments = [...new Set(rows.map((d) => d[SEGMENT]))];
const keyRows = rows.filter((d) => d[POINT] != null && d[POINT] !== "");

// Numbers as a textbook prints them: at most two decimals, real minus signs, whole numbers bare
const fmt = (v) => {
  const r = Math.abs(v) < 0.01 && v !== 0 ? Number(v.toPrecision(2)) : Math.round(v * 100) / 100;
  return String(r === 0 ? 0 : r).replace("-", "−");
};
const niceStep = (span) => {
  const p = 10 ** Math.floor(Math.log10(span));
  const q = span / p;
  return (q < 1.5 ? 1 : q < 3.5 ? 2 : q < 7.5 ? 5 : 10) * p;
};
// A key point's name as printed: "local maximum", "root and y-intercept"
const nameOf = (d) => {
  const names = d[POINT].split(/, | and /).map((n) => (/^(maximum|minimum)$/.test(n) ? `local ${n}` : n));
  return names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0];
};
const toXY = (d) => ({ x: d[X], y: d[Y] });
const poleText = (p) => {
  const n = Math.round((2 * p) / Math.PI);
  return `x = ${n < 0 ? "−" : ""}${Math.abs(n) === 1 ? "" : Math.abs(n)}π/2`;
};

const xs = rows.map((d) => d[X]);
const [xLo, xHi] = [Math.min(0, ...xs), Math.max(0, ...xs)];

const FONT = "Inter, 'Helvetica Neue', Arial, sans-serif";
const title = "line-function-cartesian · javascript · chartjs · anyplot.ai";
const MARKER_R = 9;

// Axis arrows, axis names, asymptote equations, point labels and the formula, placed clear of the curve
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
    ctx.font = `italic 500 20px ${FONT}`;
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(X, area.right - 4, oy - 14);
    const xName = ctx.measureText(X).width;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText(Y, ox + 16, area.top - 4);
    const yName = ctx.measureText(Y).width;

    // The curve as a dense pixel path inside the plot area, so a label can keep its distance from the line itself
    const inArea = ([px, py]) => px > area.left - 20 && px < area.right + 20 && py > area.top - 20 && py < area.bottom + 20;
    const curve = segments.flatMap((seg) => {
      const pts = rows.filter((d) => d[SEGMENT] === seg).map((d) => [x.getPixelForValue(d[X]), y.getPixelForValue(d[Y])]);
      return pts.flatMap((p, i) => {
        if (i === 0) return inArea(p) ? [p] : [];
        const q = pts[i - 1];
        if (!inArea(p) && !inArea(q)) return [];
        const n = Math.max(1, Math.ceil(Math.hypot(p[0] - q[0], p[1] - q[1]) / 4));
        return Array.from({ length: Math.min(n, 60) }, (_, j) => [q[0] + ((p[0] - q[0]) * (j + 1)) / n, q[1] + ((p[1] - q[1]) * (j + 1)) / n]).filter(inArea);
      });
    });

    // Obstacles: asymptote lines, markers, axis lines, tick label bands, axis names
    const strips = POLES.map((p) => ({ l: x.getPixelForValue(p) - 3, r: x.getPixelForValue(p) + 3, t: area.top, b: area.bottom }));
    const boxes = [
      { l: area.left, r: area.right, t: oy - 2, b: oy + 28 },
      { l: ox - 64, r: ox + 2, t: area.top, b: area.bottom },
      { l: area.right - 4 - xName, r: area.right, t: oy - 36, b: oy - 14 },
      { l: ox + 16, r: ox + 16 + yName, t: area.top - 4, b: area.top + 22 },
      ...strips,
      ...keyRows.map((d) => {
        const [px, py] = [x.getPixelForValue(d[X]), y.getPixelForValue(d[Y])];
        return { l: px - 11, r: px + 11, t: py - 11, b: py + 11 };
      }),
    ];
    const gap = (a, b) => Math.hypot(Math.max(0, b.l - a.r, a.l - b.r), Math.max(0, b.t - a.b, a.t - b.b));
    const curveGap = (box) => {
      let best = Infinity;
      curve.forEach(([px, py]) => {
        best = Math.min(best, Math.hypot(Math.max(0, box.l - px, px - box.r), Math.max(0, box.t - py, py - box.b)));
      });
      return best;
    };
    const clearance = (box, skip) => {
      const inside = box.l >= area.left + 4 && box.r <= area.right - 4 && box.t >= area.top + 4 && box.b <= area.bottom - 4;
      return inside ? Math.min(curveGap(box), ...boxes.filter((o) => o !== skip).map((o) => gap(box, o))) : -Infinity;
    };

    // Asymptote equations: beside their own line, on the side and at the height with the most room
    ctx.font = `16px ${FONT}`;
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "middle";
    POLES.forEach((p, i) => {
      const text = poleText(p);
      const w = ctx.measureText(text).width;
      const h = 18;
      const lx = x.getPixelForValue(p);
      let best = null;
      [-1, 1].forEach((side) => {
        for (let cy = area.top + 30; cy <= area.bottom - 30; cy += 8) {
          const cx = lx + side * (10 + w / 2);
          const box = { l: cx - w / 2, r: cx + w / 2, t: cy - h / 2, b: cy + h / 2 };
          const score = Math.min(clearance(box, strips[i]), 40) - Math.abs(cy - oy) / 40;
          if (!best || score > best.score) best = { box, score, cx, cy };
        }
      });
      if (!best) return;
      ctx.textAlign = "center";
      ctx.fillText(text, best.cx, best.cy);
      boxes.push(best.box);
    });

    // Point labels: name and coordinates, a leader line that ends at the marker's edge where the label stands further off
    keyRows.forEach((d) => {
      const text = `${nameOf(d)} (${fmt(d[X])}, ${fmt(d[Y])})`;
      const [px, py] = [x.getPixelForValue(d[X]), y.getPixelForValue(d[Y])];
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
      const [nx, ny] = [Math.min(Math.max(px, best.box.l), best.box.r), Math.min(Math.max(py, best.box.t), best.box.b)];
      const dist = Math.hypot(nx - px, ny - py);
      if (best.ri > 1 && dist > MARKER_R + 4) {
        const edge = MARKER_R + 1.5;
        ctx.strokeStyle = t.inkSoft;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(nx, ny);
        ctx.lineTo(px + ((nx - px) / dist) * edge, py + ((ny - py) / dist) * edge);
        ctx.stroke();
      }
      ctx.fillStyle = t.ink;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(text, best.cx, best.cy);
      boxes.push(best.box);
    });

    // Formula: as close to the curve as a clear 24 px margin allows
    ctx.font = `italic 20px ${FONT}`;
    const fw = ctx.measureText(FORMULA).width;
    const fh = 26;
    let spot = null;
    for (let cy = area.top + fh / 2; cy <= area.bottom - fh / 2; cy += 10) {
      for (let cx = area.left + fw / 2; cx <= area.right - fw / 2; cx += 10) {
        const box = { l: cx - fw / 2, r: cx + fw / 2, t: cy - fh / 2, b: cy + fh / 2 };
        if (clearance(box) < 24) continue;
        const dist = curveGap(box);
        if (!spot || dist < spot.dist) spot = { box, dist };
      }
    }
    if (spot) {
      ctx.fillStyle = t.ink;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(FORMULA, spot.box.l, (spot.box.t + spot.box.b) / 2);
    }
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Curves and asymptotes answer to no pointer: only the key markers do
const passive = { pointRadius: 0, pointHoverRadius: 0, pointHitRadius: 0 };

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...segments.map((seg) => ({
        label: `${SEGMENT} ${seg}`,
        data: rows.filter((d) => d[SEGMENT] === seg).sort((p, q) => p[X] - q[X]).map(toXY),
        showLine: true,
        borderColor: t.palette[0],
        borderWidth: 4.5,
        borderJoinStyle: "round",
        tension: 0.001, // a non-zero tension keeps Chart.js from collapsing steep samples into pixel columns
        order: 2,
        ...passive,
      })),
      ...POLES.map((p) => ({
        label: poleText(p),
        data: [
          { x: p, y: -Y_LIMIT },
          { x: p, y: Y_LIMIT },
        ],
        showLine: true,
        borderColor: t.inkSoft,
        borderWidth: 2.5,
        borderDash: [12, 9],
        order: 3,
        ...passive,
      })),
      {
        label: "Key points",
        data: keyRows.map((d) => ({ ...toXY(d), name: nameOf(d) })),
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 2,
        pointRadius: MARKER_R,
        pointHoverRadius: MARKER_R,
        pointHoverBackgroundColor: t.palette[0],
        pointHoverBorderColor: t.pageBg,
        pointHoverBorderWidth: 2,
        order: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: true },
    layout: { padding: { top: 12, right: 40, bottom: 24, left: 24 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: 22, weight: "600", family: FONT }, padding: { bottom: 28 } },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.dataset.label === "Key points",
        callbacks: {
          title: () => "",
          label: (c) => `${c.raw.name} (${fmt(c.parsed.x)}, ${fmt(c.parsed.y)})`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        position: { y: 0 },
        min: xLo,
        max: xHi,
        grid: { color: t.grid, drawTicks: false },
        border: { color: t.inkSoft, width: 2 },
        ticks: {
          stepSize: niceStep((xHi - xLo) / 6),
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
        min: -Y_LIMIT,
        max: Y_LIMIT,
        grid: { color: t.grid, drawTicks: false },
        border: { color: t.inkSoft, width: 2 },
        ticks: {
          stepSize: niceStep((2 * Y_LIMIT) / 6),
          includeBounds: false,
          color: t.inkSoft,
          font: { size: 15, family: FONT },
          // a y axis placed at x = 0 ignores ticks.padding, so two en spaces keep the labels off the axis markers
          callback: (v) => (v === 0 ? "" : `${fmt(v)}  `),
        },
      },
    },
  },
  plugins: [cartesianLabels],
});
