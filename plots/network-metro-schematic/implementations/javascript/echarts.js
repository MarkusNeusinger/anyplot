// anyplot.ai
// network-metro-schematic: Schematic Metro Map with Lines and Interchanges
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 90/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const STROKE = 10; // line stroke width (px)
const TRACK_GAP = 13; // distance between parallel strokes on shared track (px)
const LABEL_SIZE = 15; // station name font size (px)

// Columns: set these to your data's column names
const ROUTE = "Visitor route"; // role: line
const STOP = "Stop order"; // role: stop_order
const GALLERY = "Gallery"; // role: station
const GRID_X = "Grid x"; // role: x
const GRID_Y = "Grid y"; // role: y

// Data: replace this block with your own records, one object per row
const routes = {
  "Egypt & Near East": [
    ["Obelisk Gate", 2, 10], ["Papyrus Room", 4, 10], ["Canopic Jars", 6, 10],
    ["Mesopotamia Hall", 8, 8], ["Great Court", 10, 6], ["Mosaic Court", 12, 6],
    ["Amphora Store", 14, 6], ["Cuneiform Tablets", 16, 4], ["Royal Seals", 18, 2],
  ],
  "Greece & Rome": [
    ["Cycladic Idols", 2, 1], ["Kouros Gallery", 4, 1], [null, 5, 1], ["Black-Figure Vases", 6, 2],
    ["Pottery Hall", 8, 4], ["Great Court", 10, 6], ["Mosaic Court", 12, 6],
    ["Amphora Store", 14, 6], ["Roman Coins", 16, 8], ["Forum Model", 18, 10],
  ],
  Prehistory: [
    ["Ice Age Gallery", 10, 10], ["Cave Art", 10, 8], ["Great Court", 10, 6],
    ["Flint Workshop", 10, 4], ["Burial Mound", 10, 2], ["Stone Circle", 12, 0],
  ],
  "Conservation Labs": [
    ["Dig Simulator", 4, 8], ["Excavation Pit", 6, 6], ["Pottery Hall", 8, 4],
    ["Flint Workshop", 10, 4], ["Conservation Studio", 12, 4], ["X-Ray Lab", 14, 4],
    ["Cuneiform Tablets", 16, 4], ["Archive Stores", 18, 4],
  ],
};
const data = Object.entries(routes).flatMap(([route, stops]) =>
  stops.map(([gallery, x, y], i) => ({ [ROUTE]: route, [STOP]: i + 1, [GALLERY]: gallery, [GRID_X]: x, [GRID_Y]: y })),
);

// Plot: reads only data and the constants above
const chart = echarts.init(document.getElementById("container"));
const W = chart.getWidth();
const H = chart.getHeight();
const box = { left: 40, right: 40, top: 104, bottom: 64 };
const boxW = W - box.left - box.right;
const boxH = H - box.top - box.bottom;

const rows = data.filter((d) => d[ROUTE] != null && Number.isFinite(d[GRID_X]) && Number.isFinite(d[GRID_Y]));
const lineNames = [...new Set(rows.map((d) => d[ROUTE]))];
const xs = rows.map((d) => d[GRID_X]);
const ys = rows.map((d) => d[GRID_Y]);
const [xMin, xMax, yMin, yMax] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
const spanX = Math.max(xMax - xMin, 1e-9);
const spanY = Math.max(yMax - yMin, 1e-9);

// Equal x and y scale: one px-per-unit for both axes, room left for station names at the edges
const scale = Math.min((boxW - 2 * 170) / spanX, (boxH - 2 * 44) / spanY);
const axisX = [(xMin + xMax) / 2 - boxW / (2 * scale), (xMin + xMax) / 2 + boxW / (2 * scale)];
const axisY = [(yMin + yMax) / 2 - boxH / (2 * scale), (yMin + yMax) / 2 + boxH / (2 * scale)];
const gap = TRACK_GAP / scale; // shared-track offset in data units
const toPx = ([x, y]) => [box.left + (x - axisX[0]) * scale, box.top + (axisY[1] - y) * scale];
const ptKey = (x, y) => `${+x.toFixed(6)},${+y.toFixed(6)}`;

// Each line's path in stop order, with repeated points dropped
const paths = lineNames.map((name) =>
  rows
    .filter((d) => d[ROUTE] === name)
    .sort((a, b) => (a[STOP] ?? Infinity) - (b[STOP] ?? Infinity))
    .filter((d, i, arr) => i === 0 || ptKey(d[GRID_X], d[GRID_Y]) !== ptKey(arr[i - 1][GRID_X], arr[i - 1][GRID_Y])),
);

// Shared track: every segment used by several lines gets one slot per line, at right angles to the track
const segKey = (a, b) => {
  const [ka, kb] = [ptKey(a[GRID_X], a[GRID_Y]), ptKey(b[GRID_X], b[GRID_Y])];
  return ka < kb ? [ka + "|" + kb, 1] : [kb + "|" + ka, -1];
};
const segUsers = new Map();
paths.forEach((path, li) => {
  for (let i = 1; i < path.length; i++) {
    const [k] = segKey(path[i - 1], path[i]);
    if (!segUsers.has(k)) segUsers.set(k, []);
    if (!segUsers.get(k).includes(li)) segUsers.get(k).push(li);
  }
});

// Offset each path: every vertex sits where the offset strokes of its two segments meet
const cross = (a, b) => a[0] * b[1] - a[1] * b[0];
const linePoints = paths.map((path, li) => {
  const segs = [];
  for (let i = 1; i < path.length; i++) {
    const p = [path[i - 1][GRID_X], path[i - 1][GRID_Y]];
    const q = [path[i][GRID_X], path[i][GRID_Y]];
    const len = Math.hypot(q[0] - p[0], q[1] - p[1]);
    const dir = [(q[0] - p[0]) / len, (q[1] - p[1]) / len];
    const [k, sign] = segKey(path[i - 1], path[i]);
    const users = segUsers.get(k);
    const shift = sign * (users.indexOf(li) - (users.length - 1) / 2) * gap;
    segs.push({ dir, off: [-dir[1] * shift, dir[0] * shift] });
  }
  return path.map((d, i) => {
    const p = [d[GRID_X], d[GRID_Y]];
    const a = segs[i - 1];
    const b = segs[i];
    if (!a || !b) return [[p[0] + (a ?? b ?? { off: [0, 0] }).off[0], p[1] + (a ?? b ?? { off: [0, 0] }).off[1]]];
    const denom = cross(a.dir, b.dir);
    if (Math.abs(denom) < 1e-9) {
      const same = Math.hypot(a.off[0] - b.off[0], a.off[1] - b.off[1]) < 1e-9;
      return same ? [[p[0] + a.off[0], p[1] + a.off[1]]] : [[p[0] + a.off[0], p[1] + a.off[1]], [p[0] + b.off[0], p[1] + b.off[1]]];
    }
    const s = cross([b.off[0] - a.off[0], b.off[1] - a.off[1]], b.dir) / denom;
    return [[p[0] + a.off[0] + s * a.dir[0], p[1] + a.off[1] + s * a.dir[1]]];
  });
});

// Stations: one entry per position, with every line that stops there
const stations = new Map();
paths.forEach((path, li) =>
  path.forEach((d, i) => {
    if (d[GALLERY] == null || d[GALLERY] === "") return;
    const k = ptKey(d[GRID_X], d[GRID_Y]);
    if (!stations.has(k)) stations.set(k, { name: d[GALLERY], lines: [], pts: [] });
    const st = stations.get(k);
    if (!st.lines.includes(li)) st.lines.push(li);
    st.pts.push(...linePoints[li][i]);
  }),
);
const stationList = [...stations.values()].map((st) => {
  const c = [st.pts.reduce((s, p) => s + p[0], 0) / st.pts.length, st.pts.reduce((s, p) => s + p[1], 0) / st.pts.length];
  const spread = Math.max(...st.pts.map((p) => Math.hypot(p[0] - c[0], p[1] - c[1]))) * scale;
  const interchange = st.lines.length > 1;
  const size = interchange ? 2 * spread + STROKE + 16 : STROKE + 9;
  return { ...st, c, px: toPx(c), size, interchange };
});

// Station names: pick, per station, the side whose label box stays clear of strokes, symbols and other names
const strokesPx = linePoints.flatMap((pts) => {
  const flat = pts.flat().map(toPx);
  return flat.slice(1).map((q, i) => [flat[i], q]);
});
const hitsRect = ([p, q], r) => {
  const n = Math.max(1, Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 3));
  for (let i = 0; i <= n; i++) {
    const x = p[0] + ((q[0] - p[0]) * i) / n;
    const y = p[1] + ((q[1] - p[1]) * i) / n;
    if (x > r[0] && x < r[2] && y > r[1] && y < r[3]) return true;
  }
  return false;
};
const rectsOverlap = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
const circleInRect = ([cx, cy, rad], r) =>
  Math.hypot(cx - Math.max(r[0], Math.min(cx, r[2])), cy - Math.max(r[1], Math.min(cy, r[3]))) < rad;
const angles = [0, 180, -90, 90, -45, -135, 45, 135];
const placed = [];
const symbolsPx = stationList.map((s) => [s.px[0], s.px[1], s.size / 2]);
[...stationList]
  .sort((a, b) => b.lines.length - a.lines.length)
  .forEach((st) => {
    const w = st.name.length * LABEL_SIZE * 0.56;
    const h = LABEL_SIZE * 1.25;
    const options = angles.map((deg, rank) => {
      const [cx, cy] = [Math.cos((deg * Math.PI) / 180), Math.sin((deg * Math.PI) / 180)];
      const dist = st.size / 2 + 6;
      const ax = st.px[0] + cx * dist;
      const ay = st.px[1] + cy * dist;
      const x0 = cx > 0.3 ? ax : cx < -0.3 ? ax - w : ax - w / 2;
      const y0 = cy > 0.3 ? ay : cy < -0.3 ? ay - h : ay - h / 2;
      const rect = [x0, y0, x0 + w, y0 + h];
      const pad = [x0 - STROKE / 2 - 2, y0 - STROKE / 2 - 2, x0 + w + STROKE / 2 + 2, y0 + h + STROKE / 2 + 2];
      let cost = rank * 0.01;
      cost += 10 * strokesPx.filter((s) => hitsRect(s, pad)).length;
      cost += 10 * placed.filter((r) => rectsOverlap(r, pad)).length;
      cost += 5 * symbolsPx.filter((c) => (c[0] !== st.px[0] || c[1] !== st.px[1]) && circleInRect(c, rect)).length;
      if (rect[0] < 0 || rect[2] > W || rect[1] < box.top - 30 || rect[3] > H - box.bottom + 10) cost += 100;
      return { cost, rect, cx, cy, dist };
    });
    const best = options.reduce((m, o) => (o.cost < m.cost ? o : m));
    placed.push(best.rect);
    st.label = {
      position: [st.size / 2 + best.cx * best.dist, st.size / 2 + best.cy * best.dist],
      align: best.cx > 0.3 ? "left" : best.cx < -0.3 ? "right" : "center",
      verticalAlign: best.cy > 0.3 ? "top" : best.cy < -0.3 ? "bottom" : "middle",
    };
  });

const hiddenAxis = { type: "value", show: false, splitLine: { show: false } };
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: "network-metro-schematic · javascript · echarts · anyplot.ai",
    subtext: `Museum of Ancient Worlds · ${lineNames.length} visitor routes, ${stationList.length} galleries`,
    left: "center",
    top: 18,
    itemGap: 8,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  legend: {
    data: lineNames,
    bottom: 18,
    left: "center",
    itemWidth: 44,
    itemHeight: 10,
    itemGap: 36,
    icon: "roundRect",
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: { trigger: "item", backgroundColor: t.elevatedBg, borderColor: t.grid, textStyle: { color: t.ink } },
  grid: { left: box.left, right: box.right, top: box.top, bottom: box.bottom },
  xAxis: { ...hiddenAxis, min: axisX[0], max: axisX[1] },
  yAxis: { ...hiddenAxis, min: axisY[0], max: axisY[1] },
  series: [
    ...lineNames.map((name, li) => ({
      type: "line",
      name,
      data: linePoints[li].flat(),
      symbol: "none",
      z: 2,
      color: t.palette[li],
      lineStyle: { width: STROKE, color: t.palette[li], cap: "round", join: "round" },
      emphasis: { disabled: true },
      tooltip: { show: false },
    })),
    {
      type: "scatter",
      name: GALLERY,
      z: 3,
      data: stationList.map((st) => ({
        name: st.name,
        value: st.c,
        symbol: "circle",
        symbolSize: st.size,
        itemStyle: st.interchange
          ? { color: t.pageBg, borderColor: t.ink, borderWidth: 3.5, opacity: 1 }
          : { color: t.palette[st.lines[0]], borderColor: t.pageBg, borderWidth: 2.5, opacity: 1 },
        label: {
          show: true,
          formatter: st.name,
          color: t.ink,
          fontSize: LABEL_SIZE,
          fontWeight: st.interchange ? 700 : 400,
          ...st.label,
        },
      })),
      tooltip: {
        formatter: (p) => {
          const st = stationList[p.dataIndex];
          return `<b>${st.name}</b><br/>${st.lines.map((li) => lineNames[li]).join("<br/>")}`;
        },
      },
    },
  ],
});
