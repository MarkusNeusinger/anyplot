// anyplot.ai
// network-metro-schematic: Schematic Metro Map with Lines and Interchanges
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2026-12-24
const t = window.ANYPLOT_TOKENS;

// Constants
const STROKE_PX = 9; // width of a line's stroke in CSS px
const TRACK_GAP = 0.14; // distance between parallel strokes on shared track, as a share of the grid step
const TICK_PX = 12; // half-length of a station tick, so it reaches beyond the stroke
const LABEL_PX = 15; // station name font size

// Columns: set these to your data's column names
const LINE = "Line"; // role: line
const STOP_ORDER = "Stop order"; // role: stop_order
const STATION = "Station"; // role: station
const X = "Grid x"; // role: x
const Y = "Grid y"; // role: y

// Data: replace this block with your own records, one object per row
const data = [
  ["Civic Line", [["Westgate", 0, 7], ["Water Works", 3, 7], ["Market Hall", 6, 7], ["Old Town", 9, 7],
    ["Courthouse", 12, 7], ["City Hall", 15, 7], ["Central Library", 18, 7], ["Museum Quarter", 21, 7],
    ["Fire Station", 24, 7], ["Sports Hall", 26, 9], ["Eastfield", 29, 9]]],
  ["Harbor Line", [["Registry Office", 2, 11], [null, 5, 11], ["Post Office", 7, 9], ["Old Town", 9, 7],
    ["Courthouse", 12, 7], ["City Hall", 15, 7], ["Job Center", 17, 5], ["Fish Market", 19, 3],
    ["Shipyard", 22, 3], ["Ferry Terminal", 25, 3]]],
  ["Hospital Line", [["Northgate", 13, 15], ["General Hospital", 15, 13], ["Police HQ", 15, 10],
    ["City Hall", 15, 7], ["Town Square", 15, 4], ["Recycling Depot", 15, 1]]],
  ["University Line", [["Southside", 6, 1], ["Community College", 8, 3], ["Botanic Garden", 10, 5],
    ["Courthouse", 12, 7], ["Police HQ", 15, 10], ["University Campus", 17, 12], ["Student Village", 20, 12],
    ["Science Park", 23, 12]]],
].flatMap(([line, stops]) =>
  stops.map(([station, x, y], i) => ({ [LINE]: line, [STOP_ORDER]: i + 1, [STATION]: station, [X]: x, [Y]: y })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[LINE] != null && Number.isFinite(d[X]) && Number.isFinite(d[Y]));
const lineNames = [...new Set(rows.map((d) => d[LINE]))];
const paths = lineNames.map((name) =>
  rows
    .filter((d) => d[LINE] === name)
    .sort((a, b) => (a[STOP_ORDER] ?? Infinity) - (b[STOP_ORDER] ?? Infinity))
    .filter((d, i, arr) => i === 0 || d[X] !== arr[i - 1][X] || d[Y] !== arr[i - 1][Y]),
);

// Grid step: the shortest x or y move between two consecutive rows of a line
const moves = paths.flatMap((p) =>
  p.slice(1).map((d, i) => Math.max(Math.abs(d[X] - p[i][X]), Math.abs(d[Y] - p[i][Y]))),
);
const step = moves.length ? Math.min(...moves) : 1;
const gap = TRACK_GAP * step;

// Shared track: which lines run along each segment (keyed by its sorted end points)
const segKey = (a, b) =>
  [[a[X], a[Y]], [b[X], b[Y]]].sort((u, v) => u[0] - v[0] || u[1] - v[1]).join(">");
const segLines = new Map();
paths.forEach((p, li) =>
  p.slice(1).forEach((d, i) => {
    const key = segKey(p[i], d);
    segLines.set(key, [...new Set([...(segLines.get(key) ?? []), li])]);
  }),
);

// Each segment shifts at right angles to the track by its line's slot among the lines sharing it
const segmentsOf = (p, li) =>
  p.slice(1).map((d, i) => {
    const [a, b] = [p[i], d];
    const sharers = segLines.get(segKey(a, b));
    const shift = (sharers.indexOf(li) - (sharers.length - 1) / 2) * gap;
    const [lo, hi] = [[a[X], a[Y]], [b[X], b[Y]]].sort((u, v) => u[0] - v[0] || u[1] - v[1]);
    const len = Math.hypot(hi[0] - lo[0], hi[1] - lo[1]);
    const normal = [-(hi[1] - lo[1]) / len, (hi[0] - lo[0]) / len];
    return { a: [a[X], a[Y]], b: [b[X], b[Y]], off: [normal[0] * shift, normal[1] * shift] };
  });

// The offset strokes of two neighbouring segments meet where their shifted lines cross
const joinAt = (s1, s2) => {
  const p1 = [s1.b[0] + s1.off[0], s1.b[1] + s1.off[1]];
  const p2 = [s2.a[0] + s2.off[0], s2.a[1] + s2.off[1]];
  const d1 = [s1.b[0] - s1.a[0], s1.b[1] - s1.a[1]];
  const d2 = [s2.b[0] - s2.a[0], s2.b[1] - s2.a[1]];
  const cross = d1[0] * d2[1] - d1[1] * d2[0];
  if (Math.abs(cross) < 1e-9) return Math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < 1e-9 ? [p1] : [p1, p2];
  const u = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / cross;
  return [[p1[0] + u * d1[0], p1[1] + u * d1[1]]];
};

const unit = (v) => {
  const len = Math.hypot(v[0], v[1]) || 1;
  return [v[0] / len, v[1] / len];
};

// Per line: the drawn polyline, plus each stop's position and track direction on it
const lineGeometry = paths.map((p, li) => {
  const segs = segmentsOf(p, li);
  const vertices = p.map((d, k) => {
    if (!segs.length) return [[d[X], d[Y]]];
    if (k === 0) return [[segs[0].a[0] + segs[0].off[0], segs[0].a[1] + segs[0].off[1]]];
    if (k === segs.length) return [[segs[k - 1].b[0] + segs[k - 1].off[0], segs[k - 1].b[1] + segs[k - 1].off[1]]];
    return joinAt(segs[k - 1], segs[k]);
  });
  const stops = p.map((d, k) => {
    const pts = vertices[k];
    const near = [segs[k - 1], segs[k]].filter(Boolean).map((s) => unit([s.b[0] - s.a[0], s.b[1] - s.a[1]]));
    const dir = near.length ? unit([near.reduce((s, v) => s + v[0], 0), near.reduce((s, v) => s + v[1], 0)]) : [1, 0];
    return {
      name: d[STATION],
      pos: [pts.reduce((s, q) => s + q[0], 0) / pts.length, pts.reduce((s, q) => s + q[1], 0) / pts.length],
      dir,
    };
  });
  return { polyline: vertices.flat(), stops };
});

// Stations: a name on more than one line is an interchange
const stations = new Map();
lineGeometry.forEach((g, li) =>
  g.stops
    .filter((s) => s.name != null)
    .forEach((s) => {
      const entry = stations.get(s.name) ?? { name: s.name, lines: new Set(), anchors: [], dir: s.dir, li };
      entry.lines.add(li);
      entry.anchors.push(s.pos);
      stations.set(s.name, entry);
    }),
);
const interchanges = [...stations.values()]
  .filter((s) => s.lines.size > 1)
  .map((s) => {
    const center = [
      s.anchors.reduce((a, q) => a + q[0], 0) / s.anchors.length,
      s.anchors.reduce((a, q) => a + q[1], 0) / s.anchors.length,
    ];
    const span = Math.max(...s.anchors.map((q) => Math.hypot(q[0] - center[0], q[1] - center[1])));
    return { x: center[0], y: center[1], span, station: s.name, lines: [...s.lines].map((i) => lineNames[i]) };
  });
const plainStops = [...stations.values()].filter((s) => s.lines.size === 1);

// Data extent, padded so the outermost names fit
const xs = rows.map((d) => d[X]);
const ys = rows.map((d) => d[Y]);
const [x0, x1] = [Math.min(...xs) - 1.2 * step, Math.max(...xs) + 1.2 * step];
const [y0, y1] = [Math.min(...ys) - 0.8 * step, Math.max(...ys) + 0.8 * step];
const pxPerUnit = (chart) =>
  chart.chartArea && chart.scales.x ? chart.chartArea.width / (chart.scales.x.max - chart.scales.x.min) : 0;

const overlaps = (r, q) => r.x0 < q.x1 && q.x0 < r.x1 && r.y0 < q.y1 && q.y0 < r.y1;
const segmentHitsRect = ([ax, ay, bx, by], r) => {
  let [lo, hi] = [0, 1];
  for (const [p, q] of [[ax - bx, ax - r.x0], [bx - ax, r.x1 - ax], [ay - by, ay - r.y0], [by - ay, r.y1 - ay]]) {
    if (p === 0 && q < 0) return false;
    if (p < 0) lo = Math.max(lo, q / p);
    if (p > 0) hi = Math.min(hi, q / p);
  }
  return lo <= hi;
};

// Station names: each takes the first free spot around its station, clear of strokes, marks and other names
const stationLabels = {
  id: "stationLabels",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: area } = chart;
    const { x: sx, y: sy } = chart.scales;
    const ppu = pxPerUnit(chart);
    const toPx = ([x, y]) => [sx.getPixelForValue(x), sy.getPixelForValue(y)];
    const pad = STROKE_PX / 2 + 3;
    const strokes = lineGeometry.flatMap((g) =>
      g.polyline.slice(1).map((q, i) => [...toPx(g.polyline[i]), ...toPx(q)]),
    );
    const marks = [
      ...interchanges.map((s) => ({ name: s.station, at: toPx([s.x, s.y]), r: s.span * ppu + STROKE_PX + 2, bold: true })),
      ...plainStops.map((s) => ({ name: s.name, at: toPx(s.anchors[0]), r: TICK_PX + 2, bold: false })),
    ];
    const markBoxes = marks.map((m) => ({ x0: m.at[0] - m.r, x1: m.at[0] + m.r, y0: m.at[1] - m.r, y1: m.at[1] + m.r }));
    const placed = [];
    ctx.save();
    ctx.textBaseline = "middle";
    ctx.fillStyle = t.ink;
    marks.forEach((m) => {
      ctx.font = `${m.bold ? 700 : 400} ${LABEL_PX}px ${Chart.defaults.font.family}`;
      const w = ctx.measureText(m.name).width;
      const h = LABEL_PX + 2;
      const d = m.r + 4;
      // Eight directions at growing distances; the label's nearest corner or edge sits on the ring of radius R
      const dirs = [[1, 0], [-1, 0], [0, -1], [0, 1], [1, -1], [-1, -1], [1, 1], [-1, 1]];
      const spots = [0, 10, 24].flatMap((extra) =>
        dirs.map(([ux, uy]) => {
          const R = (d + extra) / (ux && uy ? Math.SQRT2 : 1);
          const [ax, ay] = [m.at[0] + ux * R, m.at[1] + uy * R];
          const x0 = ux > 0 ? ax : ux < 0 ? ax - w : ax - w / 2;
          const y0 = uy > 0 ? ay : uy < 0 ? ay - h : ay - h / 2;
          return { x0, x1: x0 + w, y0, y1: y0 + h };
        }),
      );
      const cost = (r, i) => {
        const grown = { x0: r.x0 - pad, x1: r.x1 + pad, y0: r.y0 - pad, y1: r.y1 + pad };
        const outside = r.x0 < area.left || r.x1 > area.right || r.y0 < area.top || r.y1 > area.bottom;
        return (
          100 * strokes.filter((s) => segmentHitsRect(s, grown)).length +
          100 * placed.filter((q) => overlaps(grown, q)).length +
          100 * markBoxes.filter((q, k) => marks[k] !== m && overlaps(r, q)).length +
          100 * outside +
          i
        );
      };
      const best = spots.reduce((b, r, i) => (cost(r, i) < cost(b, spots.indexOf(b)) ? r : b), spots[0]);
      placed.push(best);
      ctx.fillText(m.name, best.x0, (best.y0 + best.y1) / 2);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const lineDatasets = lineGeometry.map((g, li) => ({
  type: "scatter",
  label: lineNames[li],
  data: g.polyline.map(([x, y]) => ({ x, y })),
  showLine: true,
  borderColor: t.palette[li],
  backgroundColor: t.palette[li],
  borderWidth: STROKE_PX,
  borderJoinStyle: "round",
  borderCapStyle: "round",
  pointRadius: 0,
  pointHitRadius: 0,
  order: 3,
}));
const tickDatasets = lineNames.map((name, li) => {
  const own = plainStops.filter((s) => s.li === li);
  return {
    type: "scatter",
    label: `${name} stations`,
    data: own.map((s) => ({ x: s.anchors[0][0], y: s.anchors[0][1], station: s.name, lines: [name] })),
    pointStyle: "line",
    pointRadius: TICK_PX,
    pointHoverRadius: TICK_PX,
    pointBorderWidth: 5,
    pointHoverBorderWidth: 5,
    borderColor: t.palette[li],
    pointRotation: own.map((s) => (Math.atan2(-s.dir[1], s.dir[0]) * 180) / Math.PI + 90),
    order: 2,
  };
});
const interchangeDataset = {
  type: "scatter",
  label: "Interchange",
  data: interchanges,
  pointStyle: "circle",
  pointRadius: (ctx) => (interchanges[ctx.dataIndex]?.span ?? 0) * pxPerUnit(ctx.chart) + STROKE_PX,
  pointHoverRadius: (ctx) => (interchanges[ctx.dataIndex]?.span ?? 0) * pxPerUnit(ctx.chart) + STROKE_PX,
  pointBackgroundColor: t.pageBg,
  pointBorderColor: t.ink,
  pointBorderWidth: 3.5,
  pointHoverBorderWidth: 3.5,
  order: 1,
};

const chart = new Chart(canvas, {
  data: { datasets: [...lineDatasets, ...tickDatasets, interchangeDataset] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 16, right: 16, bottom: 12 } },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "network-metro-schematic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 12, bottom: 8 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyle: "line",
          pointStyleWidth: 44,
          padding: 22,
          filter: (item) => item.datasetIndex < lineNames.length,
        },
      },
      tooltip: {
        filter: (item) => item.datasetIndex >= lineNames.length,
        callbacks: {
          title: (items) => items[0].raw.station,
          label: (item) => item.raw.lines.join(" · "),
        },
      },
    },
    scales: {
      x: { type: "linear", display: false, min: x0, max: x1 },
      y: { type: "linear", display: false, min: y0, max: y1 },
    },
  },
  plugins: [stationLabels],
});

// Equal x and y scales: widen the shorter range to the plot area's shape, so 45-degree segments stay at 45 degrees
const area = chart.chartArea;
const ppu = Math.min(area.width / (x1 - x0), area.height / (y1 - y0));
const [cx, cy] = [(x0 + x1) / 2, (y0 + y1) / 2];
Object.assign(chart.options.scales.x, { min: cx - area.width / 2 / ppu, max: cx + area.width / 2 / ppu });
Object.assign(chart.options.scales.y, { min: cy - area.height / 2 / ppu, max: cy + area.height / 2 / ppu });
chart.update();
