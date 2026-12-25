// anyplot.ai
// line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0]; // Imprint position 1: the moving observer's tilted axes and nothing else
const FILL = window.ANYPLOT_THEME === "dark" ? "rgba(240,239,232,0.07)" : "rgba(26,26,23,0.06)";
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";
const FONT = Chart.defaults.font.family;

// Constants
const BETA = 0.6; // speed of the moving observer as a fraction of c
const GAMMA = 1 / Math.sqrt(1 - BETA * BETA);
const KM_PER_MICROSECOND = 0.299792458; // ct in km for one microsecond of time
const WORLDLINE = "worldline"; // the kind of a point on a moving object's path
const EVENT = "event"; // the kind of a single point

// Columns: set these to your data's column names
const OBJECT = "Object"; // role: object
const KIND = "Kind"; // role: kind
const STEP = "Step"; // role: step
const POSITION = "Position x (km)"; // role: x
const TIME = "Time ct (km)"; // role: ct

// Data: replace this block with your own records, one object per row
// A thought experiment downtown: an express tram passes City Hall at 0.6 c, and two
// lamps switch on that are simultaneous for the tram rider but not for the town.
const data = [
  { [OBJECT]: "City Hall", [KIND]: "worldline", [STEP]: 1, [POSITION]: 0, [TIME]: -2 },
  { [OBJECT]: "City Hall", [KIND]: "worldline", [STEP]: 2, [POSITION]: 0, [TIME]: 7 },
  { [OBJECT]: "Market Hall", [KIND]: "worldline", [STEP]: 1, [POSITION]: 3.5, [TIME]: -2 },
  { [OBJECT]: "Market Hall", [KIND]: "worldline", [STEP]: 2, [POSITION]: 3.5, [TIME]: 7 },
  { [OBJECT]: "Express tram", [KIND]: "worldline", [STEP]: 1, [POSITION]: -1.2, [TIME]: -2 },
  { [OBJECT]: "Express tram", [KIND]: "worldline", [STEP]: 2, [POSITION]: 0, [TIME]: 0 },
  { [OBJECT]: "Express tram", [KIND]: "worldline", [STEP]: 3, [POSITION]: 4.2, [TIME]: 7 },
  { [OBJECT]: "Library lamp on", [KIND]: "event", [STEP]: 1, [POSITION]: -1, [TIME]: 1.8 },
  { [OBJECT]: "Market Hall lamp on", [KIND]: "event", [STEP]: 1, [POSITION]: 3.5, [TIME]: 4.5 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[POSITION]) && Number.isFinite(d[TIME]));
const primeX = (x, ct) => GAMMA * (x - BETA * ct);
const primeCt = (x, ct) => GAMMA * (ct - BETA * x);
const fmt = (v) => String(Math.round(v * 100) / 100 + 0).replace("-", "−");

// Equal, square window around the data with the origin inside it
const xs = [0, ...rows.map((d) => d[POSITION])];
const cts = [0, ...rows.map((d) => d[TIME])];
const span = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...cts) - Math.min(...cts)) || 1;
const rawStep = span / 9;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= rawStep);
const side = Math.ceil((span * 1.2) / step) * step;
const xMin = Math.floor(((Math.min(...xs) + Math.max(...xs)) / 2 - side / 2) / step) * step;
const ctMin = Math.floor(((Math.min(...cts) + Math.max(...cts)) / 2 - side / 2) / step) * step;
const [xMax, ctMax] = [xMin + side, ctMin + side];
const far = side * 3; // light lines and region fills run past the plot edges and are clipped there

// Moving observer: the worldline that runs along the ct′ axis, x = β·ct
const tol = 1e-6 * span;
const objects = [...new Set(rows.filter((d) => d[KIND] === WORLDLINE).map((d) => d[OBJECT]))];
const pathOf = (name) => rows.filter((d) => d[OBJECT] === name && d[KIND] === WORLDLINE).sort((a, b) => a[STEP] - b[STEP]);
const observer = objects.find((name) => {
  const path = pathOf(name);
  return path.some((d) => Math.abs(d[TIME]) > tol) && path.every((d) => Math.abs(d[POSITION] - BETA * d[TIME]) <= tol);
});
const restObjects = objects.filter((name) => name !== observer);
const events = rows.filter((d) => d[KIND] === EVENT);

const line = (label, points, color, width, extra = {}) => ({
  label,
  data: points.map(([x, y]) => ({ x, y })),
  showLine: true,
  borderColor: color,
  backgroundColor: color,
  borderWidth: width,
  pointRadius: 0,
  pointHoverRadius: 0,
  pointHitRadius: 0,
  pointStyle: "line",
  fill: false,
  ...extra,
});

// Extra points along a path, so a hover anywhere on a worldline finds it (the drawn line is unchanged)
const densify = (path, per = 24) =>
  path.flatMap(([x0, y0], i) => {
    const next = path[i + 1];
    if (!next) return [[x0, y0]];
    return Array.from({ length: per }, (_, j) => [x0 + ((next[0] - x0) * j) / per, y0 + ((next[1] - y0) * j) / per]);
  });

const datasets = [];
restObjects.forEach((name, i) => {
  const path = pathOf(name);
  datasets.push(line(name, densify(path.map((d) => [d[POSITION], d[TIME]])), t.palette[i + 1], 5, { order: 3, tip: true, pointHitRadius: 8 }));
});
if (observer) {
  const path = pathOf(observer);
  datasets.push(line(`${observer} (moving observer, ct′ axis)`, densify(path.map((d) => [d[POSITION], d[TIME]])), BRAND, 7, { order: 2, tip: true, pointHitRadius: 8 }));
}
datasets.push(line("Light lines x = ±ct", [[-far, -far], [far, far]], t.palette[3], 3, { order: 8, borderDash: [] }));
datasets.push({
  label: "Events",
  data: events.map((d) => ({ x: d[POSITION], y: d[TIME], name: d[OBJECT] })),
  tip: true,
  pointHitRadius: 6,
  pointStyle: "rectRot",
  pointRadius: 10,
  pointHoverRadius: 12,
  backgroundColor: t.ink,
  borderColor: t.pageBg,
  borderWidth: 2,
  order: 1,
});

// Structure without a legend entry: light-cone fills, the second light line, both pairs of axes
const quiet = { noLegend: true };
datasets.push(line("Future and past", [[0, 0], [far, far], [-far, far], [0, 0]], FILL, 0, { ...quiet, fill: "shape", order: 12 }));
datasets.push(line("Future and past", [[0, 0], [far, -far], [-far, -far], [0, 0]], FILL, 0, { ...quiet, fill: "shape", order: 12 }));
datasets.push(line("Light lines x = ±ct", [[far, -far], [-far, far]], t.palette[3], 3, { ...quiet, order: 8 }));
datasets.push(line("x axis", [[xMin, 0], [xMax, 0]], t.ink, 2, { ...quiet, order: 7 }));
datasets.push(line("ct axis", [[0, ctMin], [0, ctMax]], t.ink, 2, { ...quiet, order: 7 }));
datasets.push(line("ct′ axis", [[-BETA * far, -far], [BETA * far, far]], BRAND, 2.5, { ...quiet, order: 6 }));
datasets.push(line("x′ axis", [[-far, -BETA * far], [far, BETA * far]], BRAND, 2.5, { ...quiet, order: 6 }));

// Tick marks on the tilted axes: one primed unit is √((1+β²)/(1−β²)) times longer on the page
const tiltDeg = (Math.atan(BETA) * 180) / Math.PI;
const inside = ([x, ct]) => x >= xMin && x <= xMax && ct >= ctMin && ct <= ctMax;
const tickRange = [];
for (let k = Math.ceil(-side / step) * step; k <= side; k += step) if (Math.abs(k) > step / 2) tickRange.push(k);
const ctTicks = tickRange.map((k) => [GAMMA * BETA * k, GAMMA * k, k]).filter(inside);
const xTicks = tickRange.map((k) => [GAMMA * k, GAMMA * BETA * k, k]).filter(inside);
const tickSet = (label, ticks, rotation) => ({
  label,
  data: ticks.map(([x, y]) => ({ x, y })),
  pointStyle: "line",
  pointRadius: 9,
  pointHoverRadius: 9,
  pointHitRadius: 0,
  rotation,
  borderColor: BRAND,
  borderWidth: 2.5,
  noLegend: true,
  order: 5,
});
datasets.push(tickSet("ct′ ticks", ctTicks, tiltDeg));
datasets.push(tickSet("x′ ticks", xTicks, 90 - tiltDeg));

// Dashed projections from every event off all four axes to the tilted axes
const offAxes = events.filter((d) => {
  const c = [d[POSITION], d[TIME], primeX(d[POSITION], d[TIME]), primeCt(d[POSITION], d[TIME])];
  return c.every((v) => Math.abs(v) > tol);
});
offAxes.forEach((d) => {
  const [xp, ctp] = [primeX(d[POSITION], d[TIME]), primeCt(d[POSITION], d[TIME])];
  const dash = { ...quiet, borderDash: [10, 7], order: 4 };
  datasets.push(line("to ct′ axis", [[d[POSITION], d[TIME]], [GAMMA * BETA * ctp, GAMMA * ctp]], BRAND, 2.5, dash));
  datasets.push(line("to x′ axis", [[d[POSITION], d[TIME]], [GAMMA * xp, GAMMA * BETA * xp]], BRAND, 2.5, dash));
});

// Lines of simultaneity for the moving observer: events that share one ct′
const byCtPrime = new Map();
events.forEach((d) => {
  const key = fmt(primeCt(d[POSITION], d[TIME]));
  byCtPrime.set(key, [...(byCtPrime.get(key) ?? []), d]);
});
const simultaneous = [...byCtPrime.values()].filter((group) => group.length > 1);
simultaneous.forEach((group) => {
  const tau = primeCt(group[0][POSITION], group[0][TIME]);
  const ends = [-far, far].map((xi) => [GAMMA * (BETA * tau + xi), GAMMA * (tau + BETA * xi)]);
  datasets.push(line(`ct′ = ${fmt(tau)}`, ends, "rgba(0,158,115,0.4)", 6, { ...quiet, order: 9 }));
});

// Text drawn beside the marks: region names, tilted-axis names and ticks, speed, event coordinates
const notes = [];
const regionFont = `600 17px ${FONT}`;
notes.push({ x: xMin / 2, ct: ctMax - 0.13 * side, text: ["FUTURE"], color: MUTED, font: regionFont });
const pastCt = ctMin + 0.08 * side;
notes.push({ x: 0.45 * Math.abs(pastCt), ct: pastCt, text: ["PAST"], color: MUTED, font: regionFont });
notes.push({ x: xMax - 0.1 * side, ct: ctMin + 0.25 * side, text: ["ELSEWHERE"], color: MUTED, font: regionFont });
notes.push({ x: xMin + 0.09 * side, ct: ctMin + 0.25 * side, text: ["ELSEWHERE"], color: MUTED, font: regionFont });
const axisFont = `italic 700 24px ${FONT}`;
const ctEnd = ctMax - 0.04 * side;
notes.push({ x: BETA * ctEnd, ct: ctEnd, dx: -16, text: ["ct′"], color: BRAND, font: axisFont, align: "right" });
const xEnd = xMax - 0.04 * side;
notes.push({ x: xEnd, ct: BETA * xEnd, dy: -22, text: ["x′"], color: BRAND, font: axisFont });
ctTicks.forEach(([x, ct, k]) => notes.push({ x, ct, dx: 12, text: [fmt(k)], color: BRAND, font: `14px ${FONT}`, align: "left" }));
xTicks.forEach(([x, ct, k]) => notes.push({ x, ct, dx: 8, dy: 18, text: [fmt(k)], color: BRAND, font: `14px ${FONT}`, align: "left" }));
notes.push({
  fx: 0.02,
  fy: 0.03,
  text: [`Moving observer${observer ? `: ${observer}` : ""}, v = ${fmt(BETA)}c`, `γ = ${fmt(GAMMA)}, tilt ${fmt(tiltDeg)}°`],
  color: BRAND,
  font: `600 18px ${FONT}`,
  align: "left",
  baseline: "top",
});
events.forEach((d) => {
  const [x, ct] = [d[POSITION], d[TIME]];
  const left = primeX(x, ct) < 0;
  const text = [d[OBJECT], `(x, ct) = (${fmt(x)}, ${fmt(ct)})`, `(x′, ct′) = (${fmt(primeX(x, ct))}, ${fmt(primeCt(x, ct))})`];
  const base = { color: t.ink, font: `600 15px ${FONT}`, text };
  if (left) {
    // above the diamond, between the light line x = −ct and the upright ct axis
    notes.push({ ...base, x, ct, dx: -12, dy: -92 });
  } else {
    // right of the light line x = ct and above the x′ axis, joined to the event by a thin leader
    notes.push({ ...base, x: ct + 0.75, ct: ct + 0.25, align: "left", leader: [x, ct] });
  }
});

const overlay = {
  id: "minkowskiNotes",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: area, scales } = chart;
    ctx.save();
    notes.forEach((n) => {
      const px = n.fx !== undefined ? area.left + n.fx * area.width : scales.x.getPixelForValue(n.x) + (n.dx ?? 0);
      const py = n.fy !== undefined ? area.top + n.fy * area.height : scales.y.getPixelForValue(n.ct) + (n.dy ?? 0);
      if (n.leader) {
        const [ex, ey] = [scales.x.getPixelForValue(n.leader[0]), scales.y.getPixelForValue(n.leader[1])];
        const [dx, dy] = [px - 8 - ex, py - ey];
        const gap = 14 / Math.hypot(dx, dy);
        ctx.beginPath();
        ctx.moveTo(ex + dx * gap, ey + dy * gap);
        ctx.lineTo(px - 8, py);
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = MUTED;
        ctx.stroke();
      }
      ctx.font = n.font;
      ctx.textAlign = n.align ?? "center";
      ctx.textBaseline = n.baseline ?? "middle";
      ctx.lineJoin = "round";
      const lineHeight = parseFloat(n.font.match(/(\d+)px/)[1]) * 1.3;
      const top = n.baseline === "top" ? py : py - ((n.text.length - 1) * lineHeight) / 2;
      n.text.forEach((s, i) => {
        ctx.lineWidth = 5;
        ctx.strokeStyle = t.pageBg;
        ctx.strokeText(s, px, top + i * lineHeight);
        ctx.fillStyle = n.color;
        ctx.fillText(s, px, top + i * lineHeight);
      });
    });
    ctx.restore();
  },
};

const title = `Express Tram Thought Experiment · line-spacetime-minkowski · javascript · chartjs · anyplot.ai`;
const axisScale = (text) => ({
  type: "linear",
  ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: step },
  grid: { color: t.grid },
  border: { color: t.inkSoft },
  title: { display: true, text, color: t.ink, font: { size: 17 } },
});

// Hover finds one event or worldline: the nearest of the marks that carry `tip`
Chart.Interaction.modes.tip = (chart, e, opts, useFinalPosition) =>
  Chart.Interaction.modes
    .point(chart, e, { ...opts, intersect: true }, useFinalPosition)
    .filter((item) => chart.data.datasets[item.datasetIndex].tip === true)
    .map((item) => ({ item, dist: Math.hypot(item.element.x - e.x, item.element.y - e.y) }))
    .sort((a, b) => a.dist - b.dist)
    .slice(0, 1)
    .map(({ item }) => item);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chart = new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [overlay],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "tip", intersect: true },
    layout: { padding: { left: 10, right: 24, top: 0, bottom: 10 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: Math.round(22 * Math.min(1, 67 / title.length)), weight: "600" } },
      subtitle: {
        display: true,
        text: `x and ct share one unit: 1 km of ct is ${fmt(1 / KM_PER_MICROSECOND)} µs · primed coordinates x′ = γ(x − βct), ct′ = γ(ct − βx)`,
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 8 },
      },
      legend: {
        onClick: () => {}, // toggling a light line would remove half the light cone
        labels: {
          color: t.ink,
          font: { size: 15 },
          usePointStyle: true,
          boxWidth: 34,
          padding: 18,
          filter: (item, chartData) => !chartData.datasets[item.datasetIndex].noLegend,
        },
      },
      tooltip: {
        filter: (item) => item.dataset.tip === true,
        callbacks: {
          label: (c) => {
            const { x, y } = c.raw;
            const name = c.raw.name ?? c.dataset.label;
            return `${name}: (x, ct) = (${fmt(x)}, ${fmt(y)}), (x′, ct′) = (${fmt(primeX(x, y))}, ${fmt(primeCt(x, y))})`;
          },
        },
      },
    },
    scales: {
      x: { ...axisScale(POSITION), min: xMin, max: xMax },
      y: { ...axisScale(TIME), min: ctMin, max: ctMax },
    },
  },
});

// Equal scales: pad the layout until the plot area is square
for (let pass = 0; pass < 4; pass++) {
  const { width, height } = chart.chartArea;
  const diff = width - height;
  if (Math.abs(diff) < 0.5) break;
  const pad = chart.options.layout.padding;
  if (diff > 0) {
    pad.left += diff / 2;
    pad.right += diff / 2;
  } else {
    pad.bottom += -diff;
  }
  chart.update();
}
