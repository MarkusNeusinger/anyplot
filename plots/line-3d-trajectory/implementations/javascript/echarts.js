// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: one trajectory point per row, in sequence order
const X = "x (convection rate)"; // role: x
const Y = "y (horizontal ΔT)"; // role: y
const Z = "z (vertical ΔT)"; // role: z
const TIME = "time t"; // role: color

// Constants: Lorenz system (sigma, rho, beta), RK4 step, tick spacing
const SIGMA = 10;
const RHO = 28;
const BETA = 8 / 3;
const DT = 0.006;
const STEPS = 6000;
const DOWNSAMPLE = 3;
const TICK_STEP = 10;
const TIME_TICKS = 4;

// Data: Lorenz attractor integrated with RK4, one record per kept step
const data = (() => {
  const lorenz = (x, y, z) => [SIGMA * (y - x), x * (RHO - z) - y, x * y - BETA * z];
  const step = (x, y, z) => {
    const [k1x, k1y, k1z] = lorenz(x, y, z);
    const [k2x, k2y, k2z] = lorenz(x + (DT / 2) * k1x, y + (DT / 2) * k1y, z + (DT / 2) * k1z);
    const [k3x, k3y, k3z] = lorenz(x + (DT / 2) * k2x, y + (DT / 2) * k2y, z + (DT / 2) * k2z);
    const [k4x, k4y, k4z] = lorenz(x + DT * k3x, y + DT * k3y, z + DT * k3z);
    return [
      x + (DT / 6) * (k1x + 2 * k2x + 2 * k3x + k4x),
      y + (DT / 6) * (k1y + 2 * k2y + 2 * k3y + k4y),
      z + (DT / 6) * (k1z + 2 * k2z + 2 * k3z + k4z),
    ];
  };
  const raw = [[0.1, 0, 0]];
  for (let i = 1; i <= STEPS; i += 1) raw.push(step(...raw[i - 1]));
  return raw
    .map(([x, y, z], i) => ({ [X]: x, [Y]: y, [Z]: z, [TIME]: i * DT }))
    .filter((_, i) => i % DOWNSAMPLE === 0);
})();

// Plot: reads only data and the constants above
const points = data.map((d) => [d[X], d[Y], d[Z]]);
const timeMax = Math.max(...data.map((d) => d[TIME]));

// Axis box: data extents rounded outward to the tick step
const lo = [X, Y, Z].map((k) => Math.floor(Math.min(...data.map((d) => d[k])) / TICK_STEP) * TICK_STEP);
const hi = [X, Y, Z].map((k) => Math.ceil(Math.max(...data.map((d) => d[k])) / TICK_STEP) * TICK_STEP);
const center = lo.map((v, k) => (v + hi[k]) / 2);
const half = Math.max(...lo.map((v, k) => (hi[k] - v) / 2));
const corners = [lo, hi].flatMap((a) => [lo, hi].flatMap((b) => [lo, hi].map((c) => [a[0], b[1], c[2]])));
const axisNames = [X, Y, Z];

// Continuous time takes the marks ramp of the theme
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const segmentColors = data.map((d) => rampAt(t.seqMarks, d[TIME] / timeMax));

// Camera: orthographic projection from azimuth and elevation, fitted to the axis box
const MARGIN = { top: 70, bottom: 100, side: 170 };
const view = { az: (-48 * Math.PI) / 180, el: (16 * Math.PI) / 180, zoom: 1 };
let frame = [];

const rawProject = ([x, y, z]) => {
  const [xn, yn, zn] = [(x - center[0]) / half, (y - center[1]) / half, (z - center[2]) / half];
  const [sa, ca, se, ce] = [Math.sin(view.az), Math.cos(view.az), Math.sin(view.el), Math.cos(view.el)];
  return {
    sx: -xn * sa + yn * ca,
    sy: -xn * ca * se - yn * sa * se + zn * ce,
    depth: xn * ce * ca + yn * ce * sa + zn * se,
  };
};
const project = (p) => {
  const r = rawProject(p);
  return { px: view.ox + r.sx * view.scale, py: view.oy - r.sy * view.scale, depth: r.depth };
};

// Unit vector on the screen, perpendicular to an edge and pointing away from the box center
const outward = (edge, base) => {
  const [a, b, c, o] = [project(edge[0]), project(edge[1]), project(base), project(center)];
  const len = Math.hypot(b.px - a.px, b.py - a.py) || 1;
  const n = [-(b.py - a.py) / len, (b.px - a.px) / len];
  const sign = n[0] * (c.px - o.px) + n[1] * (c.py - o.py) < 0 ? -1 : 1;
  return [n[0] * sign, n[1] * sign];
};

// Fit the box to the canvas, order the segments back to front, and pick the three axis edges
const updateView = () => {
  const raws = corners.map(rawProject);
  const sxs = raws.map((r) => r.sx);
  const sys = raws.map((r) => r.sy);
  const boxW = Math.max(...sxs) - Math.min(...sxs);
  const boxH = Math.max(...sys) - Math.min(...sys);
  const drawW = size.width - 2 * MARGIN.side;
  const drawH = size.height - MARGIN.top - MARGIN.bottom;
  view.scale = view.zoom * Math.min(drawW / boxW, drawH / boxH);
  view.ox = size.width / 2 - ((Math.max(...sxs) + Math.min(...sxs)) / 2) * view.scale;
  view.oy = MARGIN.top + drawH / 2 + ((Math.max(...sys) + Math.min(...sys)) / 2) * view.scale;
  view.depthMin = Math.min(...raws.map((r) => r.depth));
  view.depthMax = Math.max(...raws.map((r) => r.depth));

  const mids = points.slice(1).map((p, i) => (project(p).depth + project(points[i]).depth) / 2);
  view.order = mids.map((_, i) => i).sort((i, j) => mids[i] - mids[j]);

  // X and Y run along the floor edges lowest on the screen, Z up the leftmost floor corner
  const edgesX = [lo[1], hi[1]].map((v) => [[lo[0], v, lo[2]], [hi[0], v, lo[2]]]);
  const edgesY = [lo[0], hi[0]].map((v) => [[v, lo[1], lo[2]], [v, hi[1], lo[2]]]);
  const lowest = (edges) =>
    edges.reduce((best, e) => {
      const m = (edge) => (rawProject(edge[0]).sy + rawProject(edge[1]).sy) / 2;
      return m(e) < m(best) ? e : best;
    });
  const edgeX = lowest(edgesX);
  const edgeY = lowest(edgesY);
  const floor = [[lo[0], lo[1]], [lo[0], hi[1]], [hi[0], lo[1]], [hi[0], hi[1]]];
  const [zx, zy] = floor.reduce((best, c) => (rawProject([...c, lo[2]]).sx < rawProject([...best, lo[2]]).sx ? c : best));
  const edgeZ = [[zx, zy, lo[2]], [zx, zy, hi[2]]];

  frame = [];
  [edgeX, edgeY, edgeZ].forEach((edge, k) => {
    frame.push({ kind: "line", edge });
    const mid = edge[0].map((v, j) => (v + edge[1][j]) / 2);
    frame.push({ kind: "title", edge, at: mid, text: axisNames[k] });
    for (let v = Math.ceil(lo[k] / TICK_STEP) * TICK_STEP; v <= hi[k]; v += TICK_STEP) {
      const at = edge[0].map((c, j) => (j === k ? v : c));
      // the corner shared with the X axis keeps the X label only
      if (k === 1 && edgeX.some((end) => end.every((c, j) => c === at[j]))) continue;
      frame.push({ kind: "tick", edge, at, text: String(v) });
    }
  });
};
updateView();

// Time key: a ramp bar with ticks, in pixels beside the drawing
const KEY = { w: 260, h: 14, x: 30, y: 70 };
const keyElements = [
  { type: "text", style: { text: TIME, x: KEY.x, y: KEY.y - 26, fill: t.ink, fontSize: 16, fontWeight: "bold", align: "left", verticalAlign: "middle" }, silent: true },
  {
    type: "rect",
    shape: { x: KEY.x, y: KEY.y, width: KEY.w, height: KEY.h },
    style: { fill: { type: "linear", x: 0, y: 0, x2: 1, y2: 0, colorStops: t.seqMarks.map(([offset, color]) => ({ offset, color })) } },
    silent: true,
  },
  ...Array.from({ length: TIME_TICKS + 1 }, (_, k) => ({
    type: "text",
    style: {
      text: ((timeMax * k) / TIME_TICKS).toFixed(0),
      x: KEY.x + (KEY.w * k) / TIME_TICKS,
      y: KEY.y + KEY.h + 20,
      fill: t.inkSoft,
      fontSize: 15,
      align: "center",
      verticalAlign: "middle",
    },
    silent: true,
  })),
];

const renderPath = (params, api) => {
  const i = api.value(0);
  const [a, b] = [project(points[i]), project(points[i + 1])];
  const near = ((a.depth + b.depth) / 2 - view.depthMin) / (view.depthMax - view.depthMin);
  return {
    type: "line",
    shape: { x1: a.px, y1: a.py, x2: b.px, y2: b.py },
    style: { stroke: segmentColors[i], lineWidth: 2.2, lineCap: "round", opacity: 0.4 + 0.55 * near },
    silent: true,
  };
};

const renderFrame = (params, api) => {
  const item = frame[api.value(0)];
  if (item.kind === "line") {
    const [a, b] = item.edge.map(project);
    return { type: "line", shape: { x1: a.px, y1: a.py, x2: b.px, y2: b.py }, style: { stroke: t.inkSoft, lineWidth: 2.4 }, silent: true };
  }
  const [dx, dy] = outward(item.edge, item.at);
  const base = project(item.at);
  if (item.kind === "title") {
    return {
      type: "text",
      style: { text: item.text, x: base.px + dx * 90, y: base.py + dy * 90, fill: t.ink, fontSize: 19, fontWeight: "bold", align: "center", verticalAlign: "middle" },
      silent: true,
    };
  }
  return {
    type: "group",
    silent: true,
    children: [
      { type: "line", shape: { x1: base.px, y1: base.py, x2: base.px + dx * 10, y2: base.py + dy * 10 }, style: { stroke: t.inkSoft, lineWidth: 2.4 } },
      { type: "text", style: { text: item.text, x: base.px + dx * 36, y: base.py + dy * 36, fill: t.inkSoft, fontSize: 16, align: "center", verticalAlign: "middle" } },
    ],
  };
};

const chart = echarts.init(document.getElementById("container"));
const seriesData = () => [
  { id: "path", data: view.order.map((i) => [i]) },
  { id: "frame", data: frame.map((_, i) => [i]) },
];
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "line-3d-trajectory · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  graphic: { elements: keyElements },
  series: seriesData().map((s, k) => ({ ...s, type: "custom", coordinateSystem: "none", renderItem: k === 0 ? renderPath : renderFrame, silent: true })),
});
chart.on("finished", () => {
  window.__anyplotReady = true;
});

// Drag to rotate, wheel to zoom: only the camera changes, the series re-read it
const container = document.getElementById("container");
let dragging = false;
let last = [0, 0];
let pending = false;
const refresh = () => {
  if (pending) return;
  pending = true;
  requestAnimationFrame(() => {
    pending = false;
    updateView();
    chart.setOption({ series: seriesData() });
  });
};
container.style.cursor = "grab";
container.addEventListener("mousedown", (e) => {
  dragging = true;
  last = [e.clientX, e.clientY];
  container.style.cursor = "grabbing";
});
window.addEventListener("mousemove", (e) => {
  if (!dragging) return;
  view.az += (e.clientX - last[0]) * 0.006;
  view.el = Math.max(-1.45, Math.min(1.45, view.el - (e.clientY - last[1]) * 0.006));
  last = [e.clientX, e.clientY];
  refresh();
});
window.addEventListener("mouseup", () => {
  dragging = false;
  container.style.cursor = "grab";
});
container.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    view.zoom = Math.max(0.5, Math.min(4, view.zoom * Math.exp(-e.deltaY * 0.001)));
    refresh();
  },
  { passive: false }
);
