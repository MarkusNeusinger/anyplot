// anyplot.ai
// network-metro-schematic: Schematic Metro Map with Lines and Interchanges
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-24
import { LineChart } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const { width: WIDTH, height: HEIGHT } = window.ANYPLOT_SIZE;

// Constants (CSS px in the 1600 × 900 mount)
const STROKE = 10; // width of a line's stroke
const GAP = 13; // distance between the centres of parallel strokes on shared track
const TICK = 14; // how far a station tick reaches from the stroke's centre
const PILL = 28; // width of an interchange symbol
const RING = 3.5; // outline width of an interchange symbol
const FONT = 15; // station names
const TITLE_H = 54;
const LEGEND_H = 44;
const MARGIN = { top: 14, bottom: 14, left: 24, right: 24 };
const PAD = { x: 120, y: 34 }; // room for the names around the network

// Liang–Barsky: does segment a–b pass through the box?
const segHitsBox = (ax, ay, bx, by, box) => {
  let t0 = 0;
  let t1 = 1;
  const dx = bx - ax;
  const dy = by - ay;
  const edges = [[-dx, ax - box.x0], [dx, box.x1 - ax], [-dy, ay - box.y0], [dy, box.y1 - ay]];
  for (const [p, q] of edges) {
    if (p === 0) {
      if (q < 0) return false;
    } else if (p < 0) {
      t0 = Math.max(t0, q / p);
    } else {
      t1 = Math.min(t1, q / p);
    }
  }
  return t0 <= t1;
};

// Columns: set these to your data's column names
const LINE = "Line"; // role: line
const STOP_ORDER = "Stop order"; // role: stop_order
const STATION = "Station"; // role: station
const X = "Grid x"; // role: x
const Y = "Grid y"; // role: y

// Data: replace this block with your own records, one object per row
const data = (() => {
  const routes = {
    "Harbour Line": [
      ["Westgate", 0, 5], ["Mill Lane", 1.5, 5], ["Tannery", 3, 5], ["Old Market", 4.5, 5],
      ["Cathedral", 6, 5], ["Central", 7.5, 5], ["Exchange", 9, 5], ["Customs House", 10, 4],
      ["Harbour", 11, 3], [null, 12, 2], ["Container Port", 13.5, 2], ["Ferry Terminal", 15, 2],
    ],
    "Airport Line": [
      ["Airport", 2.5, 9], ["Cargo Park", 3.5, 8], ["Northfield", 4.5, 7], ["Parkside", 5.5, 6],
      [null, 6.5, 6], ["Central", 7.5, 5], ["Exchange", 9, 5], ["Customs House", 10, 4],
      ["Riverside", 10, 3], ["Southbank", 10, 2], ["Freight Yard", 10, 1],
    ],
    "University Line": [
      ["University", 7.5, 10], ["Library", 7.5, 9], ["Botanic Garden", 7.5, 8], ["Hillcrest", 7.5, 7],
      ["Town Hall", 7.5, 6], ["Central", 7.5, 5], ["Station Square", 7.5, 4], ["Brewery", 6.5, 3],
      ["Southgate", 5.5, 2], ["Meadowbank", 4.5, 1],
    ],
    "Crosstown Line": [
      ["Northfield", 4.5, 7], ["Linden Road", 4.5, 6], ["Old Market", 4.5, 5], [null, 4.5, 4],
      ["Kiln Street", 5.5, 3], ["Brewery", 6.5, 3], ["Gasworks", 8.25, 3], ["Riverside", 10, 3],
      ["Harbour", 11, 3],
    ],
  };
  return Object.entries(routes).flatMap(([line, stops]) =>
    stops.map(([station, x, y], i) => ({ [LINE]: line, [STOP_ORDER]: i + 1, [STATION]: station, [X]: x, [Y]: y })),
  );
})();

// Plot: reads only data and the constants above
const lineNames = [...new Set(data.map((d) => d[LINE]))];
const routes = lineNames.map((name, li) => ({
  name,
  color: t.palette[li],
  stops: data
    .filter((d) => d[LINE] === name && d[X] != null && d[Y] != null)
    .sort((a, b) => a[STOP_ORDER] - b[STOP_ORDER]),
}));

// Equal x and y scales: one pixel size per grid unit, the network centred in the drawing area
const xs = routes.flatMap((r) => r.stops.map((d) => d[X]));
const ys = routes.flatMap((r) => r.stops.map((d) => d[Y]));
const plotW = WIDTH - MARGIN.left - MARGIN.right;
const plotH = HEIGHT - TITLE_H - LEGEND_H - MARGIN.top - MARGIN.bottom;
const spanX = Math.max(...xs) - Math.min(...xs) || 1;
const spanY = Math.max(...ys) - Math.min(...ys) || 1;
const scale = Math.min((plotW - 2 * PAD.x) / spanX, (plotH - 2 * PAD.y) / spanY);
const midX = (Math.max(...xs) + Math.min(...xs)) / 2;
const midY = (Math.max(...ys) + Math.min(...ys)) / 2;
const domainX = [midX - plotW / 2 / scale, midX + plotW / 2 / scale];
const domainY = [midY - plotH / 2 / scale, midY + plotH / 2 / scale];
const u = (px) => px / scale; // CSS px to grid units

// Which lines run on each piece of track (a track piece is keyed by its two ends, in canonical order)
const trackKey = (a, b) => {
  const [p, q] = [[a[X], a[Y]], [b[X], b[Y]]].sort((m, n) => m[0] - n[0] || m[1] - n[1]);
  return { key: `${p}|${q}`, p, q };
};
const trackLines = {};
routes.forEach((r, li) => {
  r.stops.slice(1).forEach((b, j) => {
    const { key } = trackKey(r.stops[j], b);
    trackLines[key] = [...new Set([...(trackLines[key] ?? []), li])];
  });
});

// Shift each line at right angles to its track piece; join the shifted pieces at their crossing point
routes.forEach((r, li) => {
  const segs = r.stops.slice(1).map((b, j) => {
    const { key, p, q } = trackKey(r.stops[j], b);
    const len = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
    const normal = [-(q[1] - p[1]) / len, (q[0] - p[0]) / len];
    const shared = trackLines[key];
    const off = u(GAP) * (shared.indexOf(li) - (shared.length - 1) / 2);
    const a = r.stops[j];
    return {
      a: [a[X] + normal[0] * off, a[Y] + normal[1] * off],
      b: [b[X] + normal[0] * off, b[Y] + normal[1] * off],
      dir: [(b[X] - a[X]) / len, (b[Y] - a[Y]) / len],
      off,
    };
  });
  r.vertices = r.stops.map((stop, i) => {
    const prev = segs[i - 1];
    const next = segs[i];
    if (!prev) return [next ? next.a : [stop[X], stop[Y]]];
    if (!next) return [prev.b];
    const cross = prev.dir[0] * next.dir[1] - prev.dir[1] * next.dir[0];
    if (Math.abs(cross) < 1e-9) {
      return prev.off === next.off ? [prev.b] : [prev.b, next.a];
    }
    const k = ((next.a[0] - prev.a[0]) * next.dir[1] - (next.a[1] - prev.a[1]) * next.dir[0]) / cross;
    return [[prev.a[0] + prev.dir[0] * k, prev.a[1] + prev.dir[1] * k]];
  });
  r.path = r.vertices.flat();
});

// Stations: interchanges are names served by more than one line
const stations = new Map();
routes.forEach((r, li) => {
  r.stops.forEach((stop, i) => {
    const name = stop[STATION];
    if (!name) return;
    const s = stations.get(name) ?? { name, lines: [], points: [], stops: [] };
    s.lines = [...new Set([...s.lines, li])];
    s.points.push(...r.vertices[i]);
    s.stops.push({ li, i });
    stations.set(name, s);
  });
});
const stationList = [...stations.values()].map((s) => {
  const isInterchange = s.lines.length > 1;
  let ends = [s.points[0], s.points[0]];
  s.points.forEach((p) =>
    s.points.forEach((q) => {
      if (Math.hypot(p[0] - q[0], p[1] - q[1]) > Math.hypot(ends[0][0] - ends[1][0], ends[0][1] - ends[1][1])) {
        ends = [p, q];
      }
    }),
  );
  const reach = u(isInterchange ? PILL / 2 : TICK);
  return {
    ...s,
    isInterchange,
    ends,
    centre: [(ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2],
    halfX: Math.abs(ends[0][0] - ends[1][0]) / 2 + reach,
    halfY: Math.abs(ends[0][1] - ends[1][1]) / 2 + reach,
  };
});

// Station names: try eight places around each station, keep the first that touches no line and no other name
const ctx = document.createElement("canvas").getContext("2d");
// Measure with the mount's font (the one the chart text inherits), not the page body's
const fontFamily = getComputedStyle(document.getElementById("container") ?? document.body).fontFamily;
const obstacles = [
  ...routes.flatMap((r) => r.path.slice(1).map((b, j) => ({ a: r.path[j], b, half: u(STROKE / 2 + 3) }))),
  ...stationList.map((s) => ({ a: s.ends[0], b: s.ends[1], half: u(s.isInterchange ? PILL / 2 : TICK), name: s.name })),
];
const placed = [];
const directions = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]];
[...stationList].sort((a, b) => b.lines.length - a.lines.length).forEach((s) => {
  ctx.font = `${s.isInterchange ? 600 : 400} ${FONT}px ${fontFamily}`;
  const w = u(ctx.measureText(s.name).width);
  const h = u(FONT * 1.15);
  const gapU = u(5);
  const options = directions.map(([dx, dy], rank) => {
    const x0 = dx > 0 ? s.centre[0] + s.halfX + gapU : dx < 0 ? s.centre[0] - s.halfX - gapU - w : s.centre[0] - w / 2;
    const y0 = dy > 0 ? s.centre[1] + s.halfY + gapU : dy < 0 ? s.centre[1] - s.halfY - gapU - h : s.centre[1] - h / 2;
    const box = { x0, y0, x1: x0 + w, y1: y0 + h, side: dx };
    const hits = obstacles.filter(
      (o) =>
        o.name !== s.name &&
        segHitsBox(o.a[0], o.a[1], o.b[0], o.b[1], {
          x0: box.x0 - o.half, y0: box.y0 - o.half, x1: box.x1 + o.half, y1: box.y1 + o.half,
        }),
    ).length;
    const pad = u(10); // keep names apart so each reads with its own station
    const clashes = placed.filter(
      (p) => p.x0 - pad < box.x1 && box.x0 < p.x1 + pad && p.y0 - pad < box.y1 && box.y0 < p.y1 + pad,
    ).length;
    const outside = box.x0 < domainX[0] || box.x1 > domainX[1] || box.y0 < domainY[0] || box.y1 > domainY[1];
    return { box, cost: 100 * (hits + clashes + (outside ? 1 : 0)) + rank };
  });
  const best = options.reduce((m, o) => (o.cost < m.cost ? o : m));
  s.label = best.box;
  placed.push(best.box);
});

// Ticks: a short bar on the name's side of the stroke; a terminus gets a bar across its line end
const ticks = routes.map(() => []);
stationList
  .filter((s) => !s.isInterchange)
  .forEach((s) => {
    const { li, i } = s.stops[0];
    const path = routes[li].vertices;
    const p = path[i][0];
    const before = path[Math.max(0, i - 1)][0];
    const after = path[Math.min(path.length - 1, i + 1)][0];
    const len = Math.hypot(after[0] - before[0], after[1] - before[1]) || 1;
    const n = [-(after[1] - before[1]) / len, (after[0] - before[0]) / len];
    const toLabel = [(s.label.x0 + s.label.x1) / 2 - p[0], (s.label.y0 + s.label.y1) / 2 - p[1]];
    const side = n[0] * toLabel[0] + n[1] * toLabel[1] < 0 ? -1 : 1;
    const isEnd = i === 0 || i === path.length - 1;
    const reach = u(TICK);
    ticks[li].push([
      isEnd ? [p[0] - n[0] * reach, p[1] - n[1] * reach] : p,
      isEnd ? [p[0] + n[0] * reach, p[1] + n[1] * reach] : [p[0] + side * n[0] * reach, p[1] + side * n[1] * reach],
    ]);
  });

// Every polyline goes on one shared x axis; a null between two polylines breaks the stroke
const points = [];
const addPath = (id, path) => {
  path.forEach(([x, y]) => points.push({ x, y, id }));
  points.push({ x: path[path.length - 1][0], y: null, id: null });
};
routes.forEach((r, li) => addPath(`line-${li}`, r.path));
ticks.forEach((list, li) => list.forEach((tick) => addPath(`tick-${li}`, tick)));
stationList.filter((s) => s.isInterchange).forEach((s) => {
  addPath("interchange-ring", s.ends);
  addPath("interchange-fill", s.ends);
});
const seriesOf = (id) => points.map((p) => (p.id === id ? p.y : null));
const series = [
  ...routes.map((r, li) => ({ id: `line-${li}`, label: r.name, color: r.color, data: seriesOf(`line-${li}`) })),
  ...routes.map((r, li) => ({ id: `tick-${li}`, color: r.color, data: seriesOf(`tick-${li}`) })),
  { id: "interchange-ring", color: t.ink, data: seriesOf("interchange-ring") },
  { id: "interchange-fill", color: t.pageBg, data: seriesOf("interchange-fill") },
];

function StationNames() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g>
      {stationList.map((s) => (
        // Anchored at the edge nearest the station, so a wider rendering grows away from it
        <text
          key={s.name}
          x={xScale(s.label.side > 0 ? s.label.x0 : s.label.side < 0 ? s.label.x1 : (s.label.x0 + s.label.x1) / 2)}
          y={yScale((s.label.y0 + s.label.y1) / 2)}
          textAnchor={s.label.side > 0 ? "start" : s.label.side < 0 ? "end" : "middle"}
          dominantBaseline="central"
          fontFamily={fontFamily}
          fontSize={FONT}
          fontWeight={s.isInterchange ? 600 : 400}
          fill={s.isInterchange ? t.ink : t.inkSoft}
        >
          {s.name}
        </text>
      ))}
    </g>
  );
}

const TITLE = "Calder Bay Metro · network-metro-schematic · javascript · muix · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / TITLE.length));

export default function Chart() {
  return (
    <div style={{ width: WIDTH, height: HEIGHT, display: "flex", flexDirection: "column" }}>
      <div
        style={{
          height: TITLE_H,
          lineHeight: `${TITLE_H}px`,
          textAlign: "center",
          fontSize: titleSize,
          fontWeight: 500,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <LineChart
        width={WIDTH}
        height={HEIGHT - TITLE_H - LEGEND_H}
        margin={MARGIN}
        skipAnimation
        series={series.map((s) => ({ ...s, type: "line", curve: "linear", connectNulls: false, showMark: false }))}
        xAxis={[{ id: "grid-x", scaleType: "linear", data: points.map((p) => p.x), min: domainX[0], max: domainX[1], position: "none" }]}
        yAxis={[{ id: "grid-y", scaleType: "linear", min: domainY[0], max: domainY[1], position: "none" }]}
        axisHighlight={{ x: "none", y: "none" }}
        slotProps={{
          legend: { direction: "horizontal", position: { vertical: "top", horizontal: "center" }, sx: { fontSize: 16, color: t.ink } },
          tooltip: { trigger: "none" },
        }}
        sx={{
          "& .MuiLineChart-line": { strokeLinejoin: "round", strokeLinecap: "round" },
          '& .MuiLineChart-line[data-series^="line-"]': { strokeWidth: STROKE },
          '& .MuiLineChart-line[data-series^="tick-"]': { strokeWidth: 5, strokeLinecap: "butt" },
          '& .MuiLineChart-line[data-series="interchange-ring"]': { strokeWidth: PILL },
          '& .MuiLineChart-line[data-series="interchange-fill"]': { strokeWidth: PILL - 2 * RING },
        }}
      >
        <StationNames />
      </LineChart>
    </div>
  );
}
