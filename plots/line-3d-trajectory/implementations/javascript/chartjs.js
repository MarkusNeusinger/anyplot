// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: facts of the domain, in thousand km
const EARTH_RADIUS = 6.371;

// Columns: set these to your data's column names
const X = "X position (1000 km)"; // role: x
const Y = "Y position (1000 km)"; // role: y
const Z = "Z position (1000 km)"; // role: z
const ELAPSED = "Elapsed time (h)"; // role: color

// Data: replace this block with your own records, one object per row
// A satellite transfer in an Earth-centered frame over 24 h: one turn of a low orbit (radius 6.8,
// tilted 51.6 degrees, 1.55 h), half a Kepler ellipse out to 42.2 (5.3 h), then the level
// geostationary circle, which the satellite follows until the day is over
const LEO_RADIUS = 6.8;
const GEO_RADIUS = 42.2;
const INCLINATION = (51.6 * Math.PI) / 180;
const LEO_HOURS = 1.55;
const TRANSFER_HOURS = 5.3;
const DURATION_H = 24;
const GEO_PERIOD_H = 23.93;
const LEO_POINTS = 70;
const TRANSFER_POINTS = 150;
const GEO_POINTS = 300;
const semiMajor = (LEO_RADIUS + GEO_RADIUS) / 2;
const eccentricity = (GEO_RADIUS - LEO_RADIUS) / (GEO_RADIUS + LEO_RADIUS);
const semiMinor = semiMajor * Math.sqrt(1 - eccentricity ** 2);
// A point in the tilted orbital plane: u along the line of nodes, v up the plane
const inPlane = (u, v) => [u, v * Math.cos(INCLINATION), v * Math.sin(INCLINATION)];
const toRow = ([x, y, z], hours) => ({ [X]: x, [Y]: y, [Z]: z, [ELAPSED]: hours });
const lowOrbit = Array.from({ length: LEO_POINTS }, (_, i) => {
  const angle = (2 * Math.PI * i) / LEO_POINTS;
  return toRow(inPlane(LEO_RADIUS * Math.cos(angle), LEO_RADIUS * Math.sin(angle)), (LEO_HOURS * i) / LEO_POINTS);
});
// Uniform steps of the eccentric anomaly E; Kepler's equation turns them into elapsed time
const transfer = Array.from({ length: TRANSFER_POINTS }, (_, j) => {
  const E = (Math.PI * j) / (TRANSFER_POINTS - 1);
  const meanAnomaly = E - eccentricity * Math.sin(E);
  return toRow(inPlane(semiMajor * (Math.cos(E) - eccentricity), semiMinor * Math.sin(E)), LEO_HOURS + (TRANSFER_HOURS * meanAnomaly) / Math.PI);
});
const arrival = LEO_HOURS + TRANSFER_HOURS;
const geoOrbit = Array.from({ length: GEO_POINTS }, (_, k) => {
  const hours = arrival + ((DURATION_H - arrival) * (k + 1)) / GEO_POINTS;
  const angle = Math.PI + (2 * Math.PI * (hours - arrival)) / GEO_PERIOD_H;
  return toRow([GEO_RADIUS * Math.cos(angle), GEO_RADIUS * Math.sin(angle), 0], hours);
});
const data = [...lowOrbit, ...transfer, ...geoOrbit];

// Plot: reads only data and the constants above
// Chart.js has no 3D chart type, so every (x, y, z) point is projected onto the 2D canvas with an
// orthographic camera; dragging changes the camera angles and the wheel zooms, both re-projecting.
const AXIS_COLUMNS = [X, Y, Z];
// The box holds the path and the whole Earth, which sits at the frame's origin
const extent = AXIS_COLUMNS.map((col) => {
  const values = data.map((d) => d[col]).filter(Number.isFinite);
  return [Math.min(...values, -EARTH_RADIUS), Math.max(...values, EARTH_RADIUS)];
});
const center = extent.map(([lo, hi]) => (lo + hi) / 2);
const times = data.map((d) => d[ELAPSED]);
const [timeLow, timeHigh] = [Math.min(...times), Math.max(...times)];
const timeRatio = (time) => (timeHigh > timeLow ? (time - timeLow) / (timeHigh - timeLow) : 0);

// A round step (1, 2, 5 or 10 times a power of ten) that cuts span into about count parts
const niceStep = (span, count) => {
  const raw = span / count;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].map((m) => m * magnitude).find((s) => s >= raw);
};
const tickSteps = extent.map(([lo, hi]) => niceStep(hi - lo, 8));
const tickValues = (k) => {
  const [lo, hi] = extent[k];
  const values = [];
  for (let v = Math.ceil(lo / tickSteps[k] - 1e-9) * tickSteps[k]; v <= hi + 1e-9; v += tickSteps[k]) values.push(v);
  return values;
};
const timeStep = niceStep(timeHigh - timeLow, 6);

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const camera = { azimuth: Math.PI / 4, elevation: Math.PI / 5.5, zoom: 1 };

// Screen x, screen y, and depth (larger = nearer the viewer) of a point in data units. With z up,
// the screen shows x turning to y counter-clockwise from above, as the satellite moves.
function project([x, y, z]) {
  const [dx, dy, dz] = [x - center[0], y - center[1], z - center[2]];
  const across = dx * Math.cos(camera.azimuth) + dy * Math.sin(camera.azimuth);
  const toward = dx * Math.sin(camera.azimuth) - dy * Math.cos(camera.azimuth);
  return {
    x: across,
    y: dz * Math.cos(camera.elevation) - toward * Math.sin(camera.elevation),
    depth: toward * Math.cos(camera.elevation) + dz * Math.sin(camera.elevation),
  };
}

// The box around the path: three axes leave the floor corner farthest from the viewer, and the
// floor and the two walls behind the path carry a faint grid at the tick values
function buildScene() {
  const corners = [0, 1].flatMap((i) => [0, 1].map((j) => [extent[0][i], extent[1][j], extent[2][0]]));
  const back = corners.reduce((a, b) => (project(a).depth < project(b).depth ? a : b));
  const axes = AXIS_COLUMNS.map((name, k) => {
    const [lo, hi] = extent[k];
    const end = back[k] === lo ? hi : lo;
    const at = (v) => project(back.map((c, j) => (j === k ? v : c)));
    // A tick at the shared corner would collide with the other two axes' ticks
    const ticks = tickValues(k)
      .filter((v) => Math.abs(v - back[k]) >= tickSteps[k] / 4)
      .map((v) => ({ label: String(Math.round(v * 1e6) / 1e6), ...at(v) }));
    return { name, origin: at(back[k]), tip: at(end), ticks };
  });
  // A plane of the box is fixed in one axis; its two other axes span a quad with a grid
  const plane = (fixed, value) => {
    const [a, b] = [0, 1, 2].filter((k) => k !== fixed);
    const pt = (u, v) => project([0, 1, 2].map((k) => (k === fixed ? value : k === a ? u : v)));
    const [[aLo, aHi], [bLo, bHi]] = [extent[a], extent[b]];
    return {
      quad: [pt(aLo, bLo), pt(aHi, bLo), pt(aHi, bHi), pt(aLo, bHi)],
      lines: [
        ...tickValues(a).map((u) => [pt(u, bLo), pt(u, bHi)]),
        ...tickValues(b).map((v) => [pt(aLo, v), pt(aHi, v)]),
      ],
    };
  };
  return { axes, planes: [plane(2, extent[2][0]), plane(0, back[0]), plane(1, back[1])], boxCorners: [0, 1].flatMap((i) => [0, 1].flatMap((j) => [0, 1].map((k) => project([extent[0][i], extent[1][j], extent[2][k]])))) };
}

let points = [];
let earth = { x: 0, y: 0, depth: 0 };

// A place beside an anchor (screen px) where a text box touches neither the path nor a taken box
function placeLabel(chart, text, [ax, ay], taken) {
  const { ctx, chartArea: area } = chart;
  ctx.font = "20px sans-serif";
  const [w, h, pad] = [ctx.measureText(text).width, 22, 8];
  const px = points.map((p) => [chart.scales.x.getPixelForValue(p.x), chart.scales.y.getPixelForValue(p.y)]);
  for (const dist of [22, 34, 50, 70]) {
    for (let step = 0; step < 16; step++) {
      const angle = -Math.PI / 4 + (step * Math.PI) / 8;
      const [dx, dy] = [Math.cos(angle), Math.sin(angle)];
      const reach = dist + (Math.abs(dx) * w) / 2 + (Math.abs(dy) * h) / 2;
      const box = { x: ax + dx * reach - w / 2, y: ay + dy * reach - h / 2, w, h };
      const free =
        box.x > area.left && box.y > area.top && box.x + w < area.right && box.y + h < area.bottom &&
        !px.some(([x, y]) => x > box.x - pad && x < box.x + w + pad && y > box.y - pad && y < box.y + h + pad) &&
        !taken.some((o) => box.x < o.x + o.w + pad && box.x + w + pad > o.x && box.y < o.y + o.h + pad && box.y + h + pad > o.y);
      if (free) return { text, ...box };
    }
  }
  return { text, x: ax + 22, y: ay - h / 2, w, h };
}

function layoutScene(chart) {
  const scene = buildScene();
  points = data.map((d) => ({ ...project(AXIS_COLUMNS.map((c) => d[c])), record: d }));
  earth = project([0, 0, 0]);
  const [orbit, start, finish, ...axisSets] = chart.data.datasets;
  orbit.data = points;
  start.data = [points[0]];
  finish.data = [points[points.length - 1]];
  axisSets.forEach((set, k) => (set.data = [scene.axes[k].origin, scene.axes[k].tip]));
  chart.$scene = scene;

  // Equal screen units in both directions, so the 16:9 canvas does not stretch the path
  const frame = [...points, ...scene.boxCorners, ...scene.axes.flatMap((a) => [a.origin, a.tip])];
  const xs = frame.map((p) => p.x);
  const ys = frame.map((p) => p.y);
  const { width, height } = chart.chartArea;
  const unitsPerPx = (1.12 * Math.max((Math.max(...xs) - Math.min(...xs)) / width, (Math.max(...ys) - Math.min(...ys)) / height)) / camera.zoom;
  const [midX, midY] = [(Math.max(...xs) + Math.min(...xs)) / 2, (Math.max(...ys) + Math.min(...ys)) / 2];
  Object.assign(chart.options.scales.x, { min: midX - (unitsPerPx * width) / 2, max: midX + (unitsPerPx * width) / 2 });
  Object.assign(chart.options.scales.y, { min: midY - (unitsPerPx * height) / 2, max: midY + (unitsPerPx * height) / 2 });
  chart.update("none");

  // The Earth's name sits at its center; "Start" and "End" stand beside their marks
  const px = (p) => [chart.scales.x.getPixelForValue(p.x), chart.scales.y.getPixelForValue(p.y)];
  chart.ctx.font = "20px sans-serif";
  const [ex, ey] = px(earth);
  const nameWidth = chart.ctx.measureText("Earth").width;
  const earthName = { text: "Earth", x: ex - nameWidth / 2, y: ey - 11, w: nameWidth, h: 22 };
  const startName = placeLabel(chart, "Start", px(points[0]), [earthName]);
  const endName = placeLabel(chart, "End", px(points[points.length - 1]), [earthName, startName]);
  chart.$names = [earthName, startName, endName];
}

// Box, Earth, axis lines with tick marks and values, names beside the marks, and the color bar
const scenePlugin = {
  id: "scene",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (p) => [scales.x.getPixelForValue(p.x), scales.y.getPixelForValue(p.y)];
    ctx.save();
    for (const { quad, lines } of chart.$scene?.planes ?? []) {
      ctx.beginPath();
      quad.forEach((p, i) => ctx[i ? "lineTo" : "moveTo"](...px(p)));
      ctx.closePath();
      ctx.fillStyle = t.grid;
      ctx.fill();
      ctx.strokeStyle = t.grid;
      ctx.lineWidth = 1;
      ctx.beginPath();
      lines.forEach(([a, b]) => {
        ctx.moveTo(...px(a));
        ctx.lineTo(...px(b));
      });
      ctx.stroke();
    }
    // The Earth to scale: a disk of its radius around the frame's origin
    const [ex, ey] = px(earth);
    const radius = scales.x.getPixelForValue(earth.x + EARTH_RADIUS) - ex;
    ctx.beginPath();
    ctx.arc(ex, ey, radius, 0, 2 * Math.PI);
    ctx.globalAlpha = 0.4;
    ctx.fillStyle = t.palette[2];
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.strokeStyle = t.palette[2];
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (p) => [scales.x.getPixelForValue(p.x), scales.y.getPixelForValue(p.y)];
    const [cx, cy] = px(project([center[0], center[1], extent[2][0]]));
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    for (const axis of chart.$scene?.axes ?? []) {
      const [ox, oy] = px(axis.origin);
      const [tx, ty] = px(axis.tip);
      const len = Math.hypot(tx - ox, ty - oy) || 1;
      const [ux, uy] = [(tx - ox) / len, (ty - oy) / len];
      // Floor axes: away from the floor's center; the altitude axis: to the left
      const isAltitude = axis.name === Z;
      const away = isAltitude ? uy : -uy * ((ox + tx) / 2 - cx) + ux * ((oy + ty) / 2 - cy);
      const outward = away >= 0 ? 1 : -1;
      const [dx, dy] = [-uy * outward, ux * outward];
      ctx.fillStyle = t.inkSoft;
      ctx.font = "18px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (const tick of axis.ticks) {
        const [x, y] = px(tick);
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x + dx * 8, y + dy * 8);
        ctx.stroke();
        ctx.fillText(tick.label, x + dx * 24, y + dy * 24);
      }
      ctx.fillStyle = t.ink;
      ctx.font = "20px sans-serif";
      ctx.textAlign = ux < -0.3 ? "right" : ux > 0.3 ? "left" : "center";
      ctx.textBaseline = uy < -0.3 ? "bottom" : uy > 0.3 ? "top" : "middle";
      ctx.fillText(axis.name, tx + ux * 12, ty + uy * 12);
    }
    ctx.fillStyle = t.ink;
    ctx.font = "20px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (const name of chart.$names ?? []) ctx.fillText(name.text, name.x, name.y + name.h / 2);
    // Color bar: the time ramp of the line, labeled with the elapsed hours it stands for
    const { top, bottom } = chart.chartArea;
    const barX = chart.width - 190;
    const barTop = top + (bottom - top) * 0.2;
    const barBottom = bottom - (bottom - top) * 0.2;
    const gradient = ctx.createLinearGradient(0, barBottom, 0, barTop);
    for (let k = 0; k <= 10; k++) gradient.addColorStop(k / 10, rampAt(t.seqMarks, k / 10));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barTop, 28, barBottom - barTop);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barTop, 28, barBottom - barTop);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "18px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (let v = Math.ceil(timeLow / timeStep) * timeStep; v <= timeHigh + 1e-9; v += timeStep) {
      const y = barBottom - timeRatio(v) * (barBottom - barTop);
      ctx.beginPath();
      ctx.moveTo(barX + 28, y);
      ctx.lineTo(barX + 36, y);
      ctx.stroke();
      ctx.fillText(String(v), barX + 42, y);
    }
    ctx.fillStyle = t.ink;
    ctx.font = "20px sans-serif";
    ctx.textBaseline = "bottom";
    ctx.fillText(ELAPSED, barX, barTop - 16);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// A stretch of the path that runs behind the Earth's disk is hidden by it
const behindEarth = (p) => p.depth < earth.depth && Math.hypot(p.x - earth.x, p.y - earth.y) < EARTH_RADIUS;

const chart = new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "Orbit path",
        data: [],
        borderColor: t.palette[0],
        borderWidth: 3,
        pointRadius: 0,
        pointStyle: "line",
        // A bezier curve through the points; straight segments would also snap the
        // near-vertical sides of each loop to whole pixel columns
        tension: 0.3,
        segment: {
          borderColor: (ctx) => {
            const [a, b] = [points[ctx.p0DataIndex], points[ctx.p1DataIndex]];
            if (behindEarth(a) && behindEarth(b)) return "transparent";
            const time = (data[ctx.p0DataIndex][ELAPSED] + data[ctx.p1DataIndex][ELAPSED]) / 2;
            return rampAt(t.seqMarks, timeRatio(time));
          },
        },
        order: 2,
      },
      {
        label: "Orbit start",
        data: [],
        showLine: false,
        pointRadius: 11,
        pointHoverRadius: 11,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        order: 1,
      },
      {
        label: "Orbit end",
        data: [],
        showLine: false,
        pointRadius: 11,
        pointHoverRadius: 11,
        pointStyle: "triangle",
        pointBackgroundColor: t.palette[4],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        order: 1,
      },
      ...AXIS_COLUMNS.map((name) => ({
        label: name,
        isAxis: true,
        data: [],
        borderColor: t.inkSoft,
        borderWidth: 1.5,
        pointRadius: 0,
        pointHitRadius: 0,
        order: 3,
      })),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 24, bottom: 24, left: 24, right: 210 } },
    parsing: { xAxisKey: "x", yAxisKey: "y" },
    interaction: { mode: "nearest", axis: "xy", intersect: false },
    onResize: (c) => requestAnimationFrame(() => layoutScene(c)),
    plugins: {
      title: {
        display: true,
        text: "Satellite Transfer · line-3d-trajectory · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 18 },
          usePointStyle: true,
          padding: 24,
          // The path's colors are explained by the color bar; a legend sample would show one of them
          filter: (item, chartData) => item.datasetIndex > 0 && !chartData.datasets[item.datasetIndex].isAxis,
        },
      },
      tooltip: {
        // The marks and the path overlap at the ends: one entry, for the nearest record only
        filter: (item, _index, items) => items.find((o) => !o.dataset.isAxis) === item,
        callbacks: {
          title: () => "",
          label: (ctx) => {
            const d = ctx.raw.record;
            return [`${ELAPSED}: ${d[ELAPSED].toFixed(2)}`, ...[X, Y, Z].map((col) => `${col}: ${d[col].toFixed(2)}`)];
          },
        },
      },
    },
    scales: {
      x: { type: "linear", display: false },
      y: { type: "linear", display: false },
    },
  },
  plugins: [scenePlugin],
});
layoutScene(chart);

// Drag rotates the camera (azimuth and elevation), the wheel zooms
let dragFrom = null;
canvas.addEventListener("pointerdown", (e) => {
  dragFrom = { x: e.clientX, y: e.clientY };
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener("pointermove", (e) => {
  if (!dragFrom) return;
  camera.azimuth += (e.clientX - dragFrom.x) * 0.01;
  camera.elevation = Math.min(Math.PI / 2, Math.max(-Math.PI / 2, camera.elevation + (e.clientY - dragFrom.y) * 0.01));
  dragFrom = { x: e.clientX, y: e.clientY };
  layoutScene(chart);
});
canvas.addEventListener("pointerup", () => (dragFrom = null));
canvas.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    camera.zoom = Math.min(5, Math.max(0.4, camera.zoom * Math.exp(-e.deltaY * 0.001)));
    layoutScene(chart);
  },
  { passive: false },
);
