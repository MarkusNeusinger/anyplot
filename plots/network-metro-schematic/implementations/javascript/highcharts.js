// anyplot.ai
// network-metro-schematic: Schematic Metro Map with Lines and Interchanges
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: sizes in CSS px of the mount
const MARGIN = [76, 30, 64, 30]; // top, right, bottom, left
const STROKE = 9; // width of a line's stroke
const TICK = 8; // how far a station tick reaches beyond the stroke
const RING = 3; // outline width of an interchange symbol
const LABEL_SIZE = 14;
const ROOM_X = 120; // room kept left and right of the network for station names
const ROOM_Y = 44; // room kept above and below it
const DIRECTIONS = [
  [1, 0], [-1, 0], [0, 1], [0, -1],
  [Math.SQRT1_2, Math.SQRT1_2], [-Math.SQRT1_2, Math.SQRT1_2],
  [Math.SQRT1_2, -Math.SQRT1_2], [-Math.SQRT1_2, -Math.SQRT1_2],
];

// Columns: set these to your data's column names
const LINE = "Project line"; // role: line
const STOP_ORDER = "Step"; // role: stop_order
const STATION = "Task"; // role: station
const X = "Grid x"; // role: x
const Y = "Grid y"; // role: y

// Data: replace this block with your own records, one object per row
const data = [
  ["Kitchen", 1, "Measure Up", 1, 6],
  ["Kitchen", 2, "Order Units", 3, 6],
  ["Kitchen", 3, "Strip Out", 5, 6],
  ["Kitchen", 4, "Plumbing Run", 7, 6],
  ["Kitchen", 5, "Rewiring", 9, 6],
  ["Kitchen", 6, "Plastering", 11, 6],
  ["Kitchen", 7, "Fit Units", 13, 6],
  ["Kitchen", 8, "Worktops", 15, 6],
  ["Kitchen", 9, null, 16, 6],
  ["Kitchen", 10, "Splashback", 17, 5],
  ["Bathroom", 1, "Choose Tiles", 4, 9],
  ["Bathroom", 2, "Remove Bath", 5.5, 7.5],
  ["Bathroom", 3, "Plumbing Run", 7, 6],
  ["Bathroom", 4, "Rewiring", 9, 6],
  ["Bathroom", 5, "Waterproofing", 10.5, 4.5],
  ["Bathroom", 6, "Lay Tiles", 12, 3],
  ["Bathroom", 7, "Fit Shower", 14, 3],
  ["Bathroom", 8, "Grout & Seal", 16, 3],
  ["Living Room", 1, "Move Furniture", 9, 10],
  ["Living Room", 2, "Strip Wallpaper", 9, 8],
  ["Living Room", 3, "Rewiring", 9, 6],
  ["Living Room", 4, "Plastering", 11, 6],
  ["Living Room", 5, "Paint Walls", 12.5, 7.5],
  ["Living Room", 6, "Fit Shelves", 14, 9],
  ["Living Room", 7, "Sand Floors", 16, 9],
  ["Living Room", 8, "Hang Curtains", 18, 9],
  ["Loft Conversion", 1, "Planning Permit", 2, 3],
  ["Loft Conversion", 2, "Steel Beams", 4, 3],
  ["Loft Conversion", 3, "Floor Joists", 6, 3],
  ["Loft Conversion", 4, "Insulation", 7.5, 4.5],
  ["Loft Conversion", 5, "Rewiring", 9, 6],
  ["Loft Conversion", 6, "Dormer Frame", 10.5, 7.5],
  ["Loft Conversion", 7, "Roof Windows", 12, 9],
  ["Loft Conversion", 8, "Loft Stairs", 13.5, 10.5],
].map(([line, step, task, x, y]) => ({ [LINE]: line, [STOP_ORDER]: step, [STATION]: task, [X]: x, [Y]: y }));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[LINE] != null && Number.isFinite(d[X]) && Number.isFinite(d[Y]));
const lines = [...new Set(rows.map((d) => d[LINE]))];
const paths = lines.map((line) => rows.filter((d) => d[LINE] === line).sort((a, b) => a[STOP_ORDER] - b[STOP_ORDER]));

// Equal x and y scales: one px-per-unit factor fitted into the plot area
const plotW = window.ANYPLOT_SIZE.width - MARGIN[1] - MARGIN[3];
const plotH = window.ANYPLOT_SIZE.height - MARGIN[0] - MARGIN[2];
const xs = rows.map((d) => d[X]);
const ys = rows.map((d) => d[Y]);
const [xLo, xHi, yLo, yHi] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
const scale = Math.min((plotW - 2 * ROOM_X) / (xHi - xLo || 1), (plotH - 2 * ROOM_Y) / (yHi - yLo || 1));
const [xMid, yMid] = [(xLo + xHi) / 2, (yLo + yHi) / 2];
const toPx = ([x, y]) => [plotW / 2 + (x - xMid) * scale, plotH / 2 - (y - yMid) * scale];
const gap = (STROKE + 3) / scale; // distance between parallel strokes, in grid units

// Shared track: every undirected segment lists the lines that run on it
const segKey = (a, b) => [[a[X], a[Y]], [b[X], b[Y]]].sort((p, q) => p[0] - q[0] || p[1] - q[1]).join("|");
const track = new Map();
paths.forEach((path, li) =>
  path.slice(1).forEach((b, j) => {
    const a = path[j];
    const [[px, py], [qx, qy]] = [[a[X], a[Y]], [b[X], b[Y]]].sort((p, q) => p[0] - q[0] || p[1] - q[1]);
    const len = Math.hypot(qx - px, qy - py);
    if (len === 0) return;
    const k = segKey(a, b);
    if (!track.has(k)) track.set(k, { lines: [], n: [-(qy - py) / len, (qx - px) / len] });
    if (!track.get(k).lines.includes(li)) track.get(k).lines.push(li);
  }),
);

// Each line's vertices shifted at right angles to its track, mitred at bends
const shifted = paths.map((path, li) => {
  const segs = path.slice(1).map((b, j) => {
    const s = track.get(segKey(path[j], b));
    if (!s) return null;
    const o = (s.lines.indexOf(li) - (s.lines.length - 1) / 2) * gap;
    return { o, n: s.n, v: [o * s.n[0], o * s.n[1]] };
  });
  return path.map((d, j) => {
    const p = [d[X], d[Y]];
    const [a, b] = [segs[j - 1], segs[j]];
    if (!a || !b) {
      const v = (a || b)?.v ?? [0, 0];
      return { row: d, pts: [[p[0] + v[0], p[1] + v[1]]] };
    }
    const det = a.n[0] * b.n[1] - a.n[1] * b.n[0];
    if (Math.abs(det) < 1e-9) {
      const same = Math.hypot(a.v[0] - b.v[0], a.v[1] - b.v[1]) < 1e-9;
      const pts = same ? [a.v] : [a.v, b.v];
      return { row: d, pts: pts.map((v) => [p[0] + v[0], p[1] + v[1]]) };
    }
    const dx = (a.o * b.n[1] - b.o * a.n[1]) / det;
    const dy = (a.n[0] * b.o - b.n[0] * a.o) / det;
    return { row: d, pts: [[p[0] + dx, p[1] + dy]] };
  });
});

// Stations: every position a station takes on its lines, and its track direction there
const stations = new Map();
shifted.forEach((verts, li) =>
  verts.forEach((vert, j) => {
    const name = vert.row[STATION];
    if (name == null || name === "") return;
    const prev = verts[j - 1]?.row ?? vert.row;
    const next = verts[j + 1]?.row ?? vert.row;
    const [ux, uy] = [next[X] - prev[X], next[Y] - prev[Y]];
    const ul = Math.hypot(ux, uy) || 1;
    if (!stations.has(name)) stations.set(name, { name, lines: [], pts: [], dir: [ux / ul, uy / ul], line: li });
    const st = stations.get(name);
    if (!st.lines.includes(li)) st.lines.push(li);
    vert.pts.forEach((q) => st.pts.push(q));
  }),
);
const stationList = [...stations.values()].map((st) => {
  const pairs = st.pts.flatMap((p, i) => st.pts.slice(i + 1).map((q) => [p, q]));
  const [a, b] = pairs.reduce((best, pq) => (Math.hypot(pq[0][0] - pq[1][0], pq[0][1] - pq[1][1]) > Math.hypot(best[0][0] - best[1][0], best[0][1] - best[1][1]) ? pq : best), [st.pts[0], st.pts[0]]);
  const span = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const centre = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  return { ...st, ends: [a, b], centre, half: (span / 2) * scale, axis: span > 0 ? [(b[0] - a[0]) / span, (b[1] - a[1]) / span] : [0, 1], interchange: st.lines.length > 1 };
});

// Station names: each takes the side of its station that keeps clear of the strokes and of other names
const obstacles = shifted.flatMap((verts) => {
  const pts = verts.flatMap((v) => v.pts).map(toPx);
  return pts.slice(1).flatMap((q, j) => {
    const p = pts[j];
    const steps = Math.max(1, Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 3));
    return Array.from({ length: steps + 1 }, (_, k) => [p[0] + ((q[0] - p[0]) * k) / steps, p[1] + ((q[1] - p[1]) * k) / steps]);
  });
});
const placed = [];
const order = [...stationList].sort((a, b) => b.lines.length - a.lines.length);
order.forEach((st) => {
  const c = toPx(st.centre);
  const w = st.name.length * LABEL_SIZE * (st.interchange ? 0.6 : 0.55);
  const h = LABEL_SIZE * 1.25;
  const capR = (STROKE + 8) / 2 + RING;
  const options = DIRECTIONS.map(([dx, dy]) => {
    const r = (st.interchange ? capR + Math.abs(dx * st.axis[0] + dy * st.axis[1]) * st.half : STROKE / 2 + TICK) + 5;
    const [ax, ay] = [c[0] + dx * r, c[1] - dy * r];
    const left = dx > 0.3 ? ax : dx < -0.3 ? ax - w : ax - w / 2;
    const top = dy > 0.3 ? ay - h : dy < -0.3 ? ay : ay - h / 2;
    const box = [left, top, left + w, top + h];
    const pad = STROKE / 2 + 2;
    const hits = obstacles.filter(([x, y]) => x > box[0] - pad && x < box[2] + pad && y > box[1] - pad && y < box[3] + pad).length;
    const clash = placed.filter((o) => box[0] < o[2] && box[2] > o[0] && box[1] < o[3] && box[3] > o[1]).length;
    const near = stationList.filter((o) => o !== st && ((p) => p[0] > box[0] - 10 && p[0] < box[2] + 10 && p[1] > box[1] - 10 && p[1] < box[3] + 10)(toPx(o.centre))).length;
    const outside = box[0] < -MARGIN[3] || box[2] > plotW + MARGIN[1] || box[1] < 0 || box[3] > plotH ? 1 : 0;
    const score = 50 * hits + 1000 * clash + 300 * near + 2000 * outside + (dx !== 0 && dy !== 0 ? 1 : dy !== 0 ? 0.5 : 0);
    return { dx, dy, r, box, score };
  });
  const best = options.reduce((a, b) => (b.score < a.score ? b : a));
  placed.push(best.box);
  st.label = best;
});

// Ticks for single-line stations, on the side of their name
const ticksByLine = lines.map((_, li) =>
  stationList
    .filter((st) => !st.interchange && st.line === li)
    .flatMap((st) => {
      const perp = [-st.dir[1], st.dir[0]];
      const side = perp[0] * st.label.dx + perp[1] * st.label.dy < 0 ? -1 : 1;
      const reach = (STROKE / 2 + TICK) / scale;
      return [st.centre, [st.centre[0] + side * perp[0] * reach, st.centre[1] + side * perp[1] * reach], null];
    }),
);

// Interchanges: one capsule per station spanning every line through it
const capsules = stationList.filter((st) => st.interchange).flatMap((st) => [st.ends[0], [st.ends[1][0] + 1e-4, st.ends[1][1]], null]);

const title = "House Renovation Plan · network-metro-schematic · javascript · highcharts · anyplot.ai";
const base = { type: "scatter", marker: { enabled: false }, enableMouseTracking: false, linecap: "round", showInLegend: false };
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, margin: MARGIN, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: title,
    style: { color: t.ink, fontSize: `${Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)))}px`, fontWeight: "600" },
  },
  xAxis: { visible: false, min: xMid - plotW / 2 / scale, max: xMid + plotW / 2 / scale, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  yAxis: { visible: false, min: yMid - plotH / 2 / scale, max: yMid + plotH / 2 / scale, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  legend: {
    title: { text: LINE, style: { color: t.ink, fontSize: "15px", fontWeight: "600" } },
    align: "center", verticalAlign: "bottom", layout: "horizontal",
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "400" }, itemHoverStyle: { color: t.ink },
    symbolWidth: 44, itemDistance: 36,
  },
  tooltip: { headerFormat: "", backgroundColor: t.elevatedBg, style: { color: t.ink, fontSize: "14px" } },
  plotOptions: { series: { animation: false, states: { inactive: { enabled: false } } } },
  series: [
    ...lines.flatMap((line, li) => [
      { ...base, name: line, color: t.palette[li], lineWidth: STROKE, showInLegend: true, zIndex: 1, data: shifted[li].flatMap((v) => v.pts) },
      { ...base, linkedTo: ":previous", color: t.palette[li], lineWidth: STROKE * 0.6, linecap: "butt", zIndex: 2, data: ticksByLine[li] },
    ]),
    { ...base, name: "Interchange ring", color: t.ink, lineWidth: STROKE + 8 + 2 * RING, zIndex: 3, data: capsules },
    { ...base, name: "Interchange fill", color: t.pageBg, lineWidth: STROKE + 8, zIndex: 4, data: capsules },
    {
      type: "scatter",
      name: STATION,
      showInLegend: false,
      zIndex: 5,
      color: "transparent",
      marker: { radius: 9, fillColor: "transparent", lineWidth: 0, states: { hover: { enabled: false } } },
      tooltip: { pointFormat: `<b>{point.name}</b><br/>${LINE}: {point.lineNames}` },
      data: stationList.map((st) => ({
        x: st.centre[0],
        y: st.centre[1],
        name: st.name,
        lineNames: st.lines.map((li) => lines[li]).join(", "),
        dataLabels: {
          enabled: true,
          format: st.name,
          align: st.label.dx > 0.3 ? "left" : st.label.dx < -0.3 ? "right" : "center",
          verticalAlign: st.label.dy > 0.3 ? "bottom" : st.label.dy < -0.3 ? "top" : "middle",
          x: st.label.dx * st.label.r,
          y: -st.label.dy * st.label.r,
          style: { color: st.interchange ? t.ink : t.inkSoft, fontSize: `${LABEL_SIZE}px`, fontWeight: st.interchange ? "700" : "400", textOutline: `3px ${t.pageBg}` },
        },
      })),
      dataLabels: { allowOverlap: true, crop: false, overflow: "allow", padding: 0, defer: false },
    },
  ],
});
