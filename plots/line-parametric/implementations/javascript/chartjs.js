// anyplot.ai
// line-parametric: Parametric Curve Plot
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PARAM = "t";  // role: t
const X = "x(t)";  // role: x
const Y = "y(t)";  // role: y

// Data: replace this block with your own records, one row per sample of t.
// Curves follow one another; t restarts where the next curve begins.
const N = 600;
const TWO_PI = 2 * Math.PI;
const curveAt = [
  (ti) => ({ [X]: Math.sin(3 * ti + Math.PI / 4), [Y]: Math.sin(2 * ti) }),
  (ti) => ({ [X]: (ti / (3 * TWO_PI)) * Math.cos(ti), [Y]: (ti / (3 * TWO_PI)) * Math.sin(ti) }),
];
const turns = [1, 3];
const data = curveAt.flatMap((at, k) =>
  Array.from({ length: N }, (_, i) => {
    const ti = (turns[k] * TWO_PI * i) / (N - 1);
    return { [PARAM]: ti, ...at(ti) };
  }),
);

// Plot: reads only data and the constants above
// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const colorStart = rampAt(t.seqMarks, 0);
const colorEnd = rampAt(t.seqMarks, 1);
const gradientCss = t.seqMarks.map(([p, c]) => `${c} ${p * 100}%`).join(",");

const container = document.getElementById("container");
container.style.cssText = `
  display: flex;
  flex-direction: column;
  background: ${t.pageBg};
  padding: 0 40px;
  box-sizing: border-box;
`;

const titleDiv = document.createElement("div");
titleDiv.style.cssText = `
  text-align: center;
  color: ${t.ink};
  font: 600 22px/1.4 sans-serif;
  padding: 18px 0 6px;
  flex-shrink: 0;
`;
titleDiv.textContent = "line-parametric · javascript · chartjs · anyplot.ai";
container.appendChild(titleDiv);

const row = document.createElement("div");
row.style.cssText = `
  display: flex;
  flex: 1;
  justify-content: space-evenly;
  align-items: center;
`;
container.appendChild(row);

const legendDiv = document.createElement("div");
legendDiv.style.cssText = `
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 32px;
  padding: 8px 0 14px;
  flex-shrink: 0;
`;
legendDiv.innerHTML = `
  <div style="display:flex;align-items:center;gap:10px;font:14px sans-serif;color:${t.inkSoft};">
    <span style="display:inline-block;width:90px;height:5px;background:linear-gradient(to right,${gradientCss});border-radius:3px;"></span>
    <span>color encodes direction of t: start &#8594; end</span>
  </div>
  <div style="display:flex;align-items:center;gap:8px;font:14px sans-serif;color:${t.inkSoft};">
    <span style="display:inline-block;width:11px;height:11px;border-radius:50%;background:${colorStart};border:2px solid ${t.pageBg};"></span>
    <span>t = 0</span>
    <span style="display:inline-block;width:11px;height:11px;border-radius:50%;background:${colorEnd};border:2px solid ${t.pageBg};margin-left:10px;"></span>
    <span>t = T</span>
  </div>
`;
container.appendChild(legendDiv);

// Plugin: remove top/right chart borders, draw only bottom + left (L-shaped frame)
const lShapePlugin = {
  id: "lShape",
  afterDraw(chart) {
    const { ctx, chartArea: { left, right, top, bottom } } = chart;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(left, top - 2, right - left + 2, 3);
    ctx.fillRect(right - 1, top, 3, bottom - top + 2);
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

const titles = ["Lissajous — x = sin(3t + π/4), y = sin(2t)", "Archimedean Spiral — 3 revolutions"];
// split the records into curves where t restarts
const curves = [];
data.forEach((d, i) => {
  if (i === 0 || d[PARAM] < data[i - 1][PARAM]) curves.push([]);
  curves[curves.length - 1].push(d);
});

for (const [k, rows] of curves.entries()) {
  const curve = titles[k];
  const points = rows.map((d) => ({ x: d[X], y: d[Y] }));
  const tMin = rows[0][PARAM];
  const tSpan = rows[rows.length - 1][PARAM] - tMin;
  // equal limits on both axes, derived from the curve's extent
  const extent = Math.max(...rows.map((d) => Math.max(Math.abs(d[X]), Math.abs(d[Y]))));
  const lim = Math.ceil(extent * 1.05 * 4) / 4;

  const div = document.createElement("div");
  div.style.cssText = "width: 700px; height: 700px;";
  const canvas = document.createElement("canvas");
  div.appendChild(canvas);
  row.appendChild(div);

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
          borderWidth: 2.5,
          segment: {
            borderColor: (ctx) => rampAt(t.seqMarks, (rows[ctx.p0DataIndex][PARAM] - tMin) / tSpan),
          },
        },
        {
          data: [points[0]],
          pointRadius: 8,
          pointHoverRadius: 8,
          pointBackgroundColor: colorStart,
          pointBorderColor: t.pageBg,
          pointBorderWidth: 2,
          showLine: false,
          label: "t = 0",
        },
        {
          data: [points[points.length - 1]],
          pointRadius: 8,
          pointHoverRadius: 8,
          pointBackgroundColor: colorEnd,
          pointBorderColor: t.pageBg,
          pointBorderWidth: 2,
          showLine: false,
          label: "t = T",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: {
        title: {
          display: true,
          text: curve,
          color: t.ink,
          font: { size: 16, weight: "600" },
          padding: { bottom: 10 },
        },
        legend: { display: false },
      },
      scales: {
        x: {
          min: -lim,
          max: lim,
          ticks: { color: t.inkSoft, font: { size: 13 }, maxTicksLimit: 7 },
          grid: { color: t.grid },
          title: { display: true, text: X, color: t.ink, font: { size: 14 } },
          border: { display: false },
        },
        y: {
          min: -lim,
          max: lim,
          ticks: { color: t.inkSoft, font: { size: 13 }, maxTicksLimit: 7 },
          grid: { color: t.grid },
          title: { display: true, text: Y, color: t.ink, font: { size: 14 } },
          border: { display: false },
        },
      },
      layout: { padding: 12 },
    },
  });
}
