// anyplot.ai
// line-parametric: Parametric Curve Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CURVE = "Curve";  // role: extra
const PARAM = "t";  // role: t
const X = "x(t)";  // role: x
const Y = "y(t)";  // role: y

// Data: replace this block with your own records, one object per row
const N = 800;
const curveSpecs = [
  { name: "Lissajous: x = sin(3t), y = sin(2t)", span: 2 * Math.PI, x: (s) => Math.sin(3 * s), y: (s) => Math.sin(2 * s) },
  {
    name: "Archimedean spiral: 3 revolutions",
    span: 6 * Math.PI,
    x: (s) => (s / (6 * Math.PI)) * Math.cos(s),
    y: (s) => (s / (6 * Math.PI)) * Math.sin(s),
  },
];
const data = curveSpecs.flatMap((c) =>
  Array.from({ length: N }, (_, i) => {
    const s = (c.span * i) / (N - 1);
    return { [CURVE]: c.name, [PARAM]: s, [X]: c.x(s), [Y]: c.y(s) };
  })
);

// Plot: reads only data and the constants above
const curves = [...new Set(data.map((d) => d[CURVE]))];

// the color at v (0..1) along the theme's Imprint marks ramp, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const rampStart = rampAt(t.seqMarks, 0);
const rampEnd = rampAt(t.seqMarks, 1);
const rampCss = t.seqMarks.map(([p, c]) => `${c} ${p * 100}%`).join(",");

// Square plot area: fixed axis bands make equal x and y ranges equal in pixels
const AREA = 620;
const Y_BAND = 72;
const X_BAND = 64;
const PAD = 12;

const container = document.getElementById("container");
container.style.cssText = `display:flex;flex-direction:column;background:${t.pageBg};padding:0 40px;box-sizing:border-box;`;

const titleDiv = document.createElement("div");
titleDiv.style.cssText = `text-align:center;color:${t.ink};font:600 22px/1.4 sans-serif;padding:16px 0 4px;flex-shrink:0;`;
titleDiv.textContent = "line-parametric · javascript · chartjs · anyplot.ai";
container.appendChild(titleDiv);

const row = document.createElement("div");
row.style.cssText = "display:flex;flex:1;justify-content:space-evenly;align-items:center;";
container.appendChild(row);

const legendDiv = document.createElement("div");
legendDiv.style.cssText = "display:flex;justify-content:center;align-items:center;gap:36px;padding:6px 0 14px;flex-shrink:0;";
legendDiv.innerHTML = `
  <div style="display:flex;align-items:center;gap:10px;font:16px sans-serif;color:${t.inkSoft};">
    <span style="display:inline-block;width:100px;height:6px;background:linear-gradient(to right,${rampCss});border-radius:3px;"></span>
    <span>color encodes direction of t: start &#8594; end</span>
  </div>
  <div style="display:flex;align-items:center;gap:8px;font:16px sans-serif;color:${t.inkSoft};">
    <span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:${rampStart};border:2px solid ${t.pageBg};"></span>
    <span>t = 0</span>
    <span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:${rampEnd};border:2px solid ${t.pageBg};margin-left:10px;"></span>
    <span>t = T</span>
  </div>
`;
container.appendChild(legendDiv);

// Plugin: draw only the bottom and left spines (L-shaped frame)
const lShapePlugin = {
  id: "lShape",
  afterDraw(chart) {
    const { ctx, chartArea: { left, right, top, bottom } } = chart;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(left, bottom);
    ctx.lineTo(right, bottom);
    ctx.moveTo(left, top);
    ctx.lineTo(left, bottom);
    ctx.stroke();
    ctx.restore();
  },
};

const BANDS = 64;
const STEP = 0.4;
const tickLabel = (v) => (Math.abs(v) < 1e-9 ? "0" : v.toFixed(1));

for (const curve of curves) {
  const rows = data.filter((d) => d[CURVE] === curve);
  const points = rows.map((d) => ({ x: d[X], y: d[Y] }));
  const tMin = Math.min(...rows.map((d) => d[PARAM]));
  const tMax = Math.max(...rows.map((d) => d[PARAM]));
  const reach = Math.max(...points.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y))));
  const lim = Math.ceil((reach * 1.04) / STEP) * STEP;

  const wrap = document.createElement("div");
  wrap.style.cssText = `display:flex;flex-direction:column;align-items:center;`;
  const sub = document.createElement("div");
  sub.style.cssText = `color:${t.ink};font:600 18px/1.3 sans-serif;padding-bottom:6px;`;
  sub.textContent = curve;
  const div = document.createElement("div");
  div.style.cssText = `width:${AREA + Y_BAND + 2 * PAD}px;height:${AREA + X_BAND + 2 * PAD}px;`;
  const canvas = document.createElement("canvas");
  div.appendChild(canvas);
  wrap.append(sub, div);
  row.appendChild(wrap);

  const axis = (title, band, vertical) => ({
    min: -lim,
    max: lim,
    ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: STEP, callback: tickLabel },
    grid: { color: t.grid },
    title: { display: true, text: title, color: t.ink, font: { size: 16 } },
    border: { display: false },
    afterFit(scale) {
      if (vertical) scale.width = band;
      else scale.height = band;
    },
  });

  new Chart(canvas, {
    type: "scatter",
    plugins: [lShapePlugin],
    data: {
      datasets: [
        {
          label: curve,
          data: points,
          showLine: true,
          pointRadius: 0,
          borderWidth: 3,
          borderCapStyle: "round",
          borderJoinStyle: "round",
          // any tension leaves Chart.js's pixel-rounding fast path, which steps near-vertical strokes
          tension: 0.01,
          segment: {
            // equal colors per band: Chart.js strokes adjacent segments with the same style as one path
            borderColor: (ctx) => rampAt(t.seqMarks, Math.floor(((rows[ctx.p0DataIndex][PARAM] - tMin) / (tMax - tMin)) * BANDS) / (BANDS - 1)),
          },
        },
        {
          label: "t = T",
          data: [points[points.length - 1]],
          pointRadius: 8,
          pointHoverRadius: 8,
          pointBackgroundColor: rampEnd,
          pointBorderColor: t.pageBg,
          pointBorderWidth: 2,
          showLine: false,
        },
        {
          label: "t = 0",
          data: [points[0]],
          pointRadius: 8,
          pointHoverRadius: 8,
          pointBackgroundColor: rampStart,
          pointBorderColor: t.pageBg,
          pointBorderWidth: 2,
          showLine: false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: { legend: { display: false } },
      scales: { x: axis(X, X_BAND, false), y: axis(Y, Y_BAND, true) },
      layout: { padding: PAD },
    },
  });
}
