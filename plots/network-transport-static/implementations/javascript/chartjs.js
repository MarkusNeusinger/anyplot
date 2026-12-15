// anyplot.ai
// network-transport-static: Static Transport Network Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source station";  // role: source
const TARGET = "Target station";  // role: target
const ROUTE_ID = "Route";  // role: route_id
const DEPARTURE = "Departure";  // role: departure_time
const ARRIVAL = "Arrival";  // role: arrival_time
const SOURCE_X = "Source x";  // role: source_x
const SOURCE_Y = "Source y";  // role: source_y
const TARGET_X = "Target x";  // role: target_x
const TARGET_Y = "Target y";  // role: target_y
const ROUTE_TYPE = "Route type";  // role: route_type

// Data: replace this block with your own routes, one object per directed service
const stationXY = {
  "Central Station": [0, 0],
  "North Junction": [-1.5, 2.8],
  "Eastport": [4.2, 0.8],
  "Westfield": [-4.5, 0.6],
  "Southgate": [0.3, -2.6],
  "Lakeview": [1.8, 3.4],
  "Millbrook": [-3.8, -2.3],
  "Harborview": [5.8, -1.8],
  "Riverside": [5.8, -4.9],
  "Hilltop": [4.0, 5.6],
  "Bayside": [10.8, 1.0],
};
const service = (from, to, id, dep, arr, type) => ({
  [SOURCE]: from, [TARGET]: to, [ROUTE_ID]: id, [DEPARTURE]: dep, [ARRIVAL]: arr,
  [SOURCE_X]: stationXY[from][0], [SOURCE_Y]: stationXY[from][1],
  [TARGET_X]: stationXY[to][0], [TARGET_Y]: stationXY[to][1],
  [ROUTE_TYPE]: type,
});
const data = [
  service("Central Station", "Eastport", "RE5", "08:15", "08:50", "Regional Express"),
  service("Eastport", "Central Station", "RE5", "09:05", "09:40", "Regional Express"),
  service("Central Station", "North Junction", "IC1", "08:00", "08:35", "InterCity"),
  service("North Junction", "Central Station", "IC1", "08:50", "09:25", "InterCity"),
  service("Central Station", "Westfield", "RE7", "08:10", "08:40", "Regional Express"),
  service("Westfield", "Central Station", "RE7", "08:55", "09:25", "Regional Express"),
  service("Central Station", "Southgate", "S2", "08:05", "08:25", "Local / S-Bahn"),
  service("Southgate", "Central Station", "S2", "08:35", "08:55", "Local / S-Bahn"),
  service("North Junction", "Lakeview", "S9", "08:40", "09:00", "Local / S-Bahn"),
  service("Lakeview", "North Junction", "S9", "09:10", "09:30", "Local / S-Bahn"),
  service("Eastport", "Harborview", "RE12", "09:00", "09:35", "Regional Express"),
  service("Westfield", "Millbrook", "S4", "08:45", "09:10", "Local / S-Bahn"),
  service("Southgate", "Harborview", "IC3", "08:30", "09:15", "InterCity"),
  service("Millbrook", "Southgate", "S4", "09:15", "09:40", "Local / S-Bahn"),
  service("Eastport", "Lakeview", "S11", "09:10", "09:30", "Local / S-Bahn"),
  service("Southgate", "Riverside", "S6", "08:20", "08:40", "Local / S-Bahn"),
  service("Riverside", "Southgate", "S6", "08:50", "09:10", "Local / S-Bahn"),
  service("Riverside", "Harborview", "RE14", "09:05", "09:35", "Regional Express"),
  service("Lakeview", "Hilltop", "S12", "08:15", "08:35", "Local / S-Bahn"),
  service("Hilltop", "Lakeview", "S12", "08:45", "09:05", "Local / S-Bahn"),
  service("Eastport", "Hilltop", "IC5", "08:25", "08:55", "InterCity"),
  service("Harborview", "Bayside", "RE16", "08:40", "09:00", "Regional Express"),
  service("Bayside", "Harborview", "RE16", "09:10", "09:30", "Regional Express"),
  service("Eastport", "Bayside", "IC7", "08:35", "09:05", "InterCity"),
];

// Plot: reads only data and the constants above
const routes = data.filter((d) => [SOURCE, TARGET, SOURCE_X, SOURCE_Y, TARGET_X, TARGET_Y].every((k) => d[k] != null));

// Stations: the distinct names of source and target, at the coordinates their rows carry
const stations = [];
const stationIndex = new Map();
const addStation = (name, x, y) => {
  if (stationIndex.has(name)) return;
  stationIndex.set(name, stations.length);
  stations.push({ id: stations.length, label: String(name), x, y });
};
routes.forEach((d) => {
  addStation(d[SOURCE], d[SOURCE_X], d[SOURCE_Y]);
  addStation(d[TARGET], d[TARGET_X], d[TARGET_Y]);
});
const edges = routes.map((d) => ({
  source: stationIndex.get(d[SOURCE]),
  target: stationIndex.get(d[TARGET]),
  routeId: d[ROUTE_ID] ?? "",
  departure: d[DEPARTURE] ?? "–",
  arrival: d[ARRIVAL] ?? "–",
  type: d[ROUTE_TYPE] ?? "",
}));

// Route types in order of appearance, one palette position each
const routeTypes = [...new Set(edges.map((e) => e.type))];
const typeColor = new Map(routeTypes.map((type, i) => [type, t.palette[i]]));

// Degree (routes touching a station, either direction) drives node size so
// interchange hubs read as visually larger.
const degree = new Array(stations.length).fill(0);
edges.forEach((e) => {
  degree[e.source] += 1;
  degree[e.target] += 1;
});
const nodeRadius = (id) => 12 + degree[id] * 2.5;

// Station-pair "lanes": when two or more routes connect the same pair of
// stations, each gets its own curve offset so they never overlap on screen.
const pairGroups = new Map();
edges.forEach((e, idx) => {
  const key = [e.source, e.target].sort((a, b) => a - b).join("-");
  if (!pairGroups.has(key)) pairGroups.set(key, []);
  pairGroups.get(key).push(idx);
});
const laneInfo = new Map();
pairGroups.forEach((idxs) => {
  idxs.forEach((idx, lane) => laneInfo.set(idx, { lane, count: idxs.length }));
});

// Data-space scale, expanded to the mount's 16:9 aspect so pixel-per-unit
// is identical on both axes (keeps circles round and arrow angles true)
const xs = stations.map((s) => s.x);
const ys = stations.map((s) => s.y);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const yMin = Math.min(...ys);
const yMax = Math.max(...ys);
const centroid = { x: (xMin + xMax) / 2, y: (yMin + yMax) / 2 };
const padFrac = 1.32;
let xRange = Math.max((xMax - xMin) * padFrac, 1e-6);
let yRange = Math.max((yMax - yMin) * padFrac, 1e-6);
const targetAspect = 16 / 9;
if (xRange / yRange < targetAspect) {
  xRange = yRange * targetAspect;
} else {
  yRange = xRange / targetAspect;
}
const xScaleMin = centroid.x - xRange / 2;
const xScaleMax = centroid.x + xRange / 2;
const yScaleMin = centroid.y - yRange / 2;
const yScaleMax = centroid.y + yRange / 2;

// Perpendicular offset (CSS px) applied per lane when 2+ routes share a
// station pair, so their curves and labels stay clear of each other.
const LANE_OFFSET_PX = 60;
const MOUNT_CSS_WIDTH = 1600;
const LABEL_FONT_PX = 14;
const LABEL_BOX_H = 22;

// Data-space equivalent of LANE_OFFSET_PX, used to place the invisible
// route hit-points near each curve's midpoint.
const dataOffsetUnit = xRange * (LANE_OFFSET_PX / MOUNT_CSS_WIDTH);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Edges: curved, arrowed, colored by route type, drawn under the node markers
// through Chart.js's own plugin hook.
const routeEdgePlugin = {
  id: "transportEdges",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const toPx = (x, y) => ({ x: scales.x.getPixelForValue(x), y: scales.y.getPixelForValue(y) });
    ctx.save();
    ctx.lineWidth = 2.4;

    edges.forEach((route, idx) => {
      const from = stations[route.source];
      const to = stations[route.target];
      const S = toPx(from.x, from.y);
      const T = toPx(to.x, to.y);

      // Perpendicular direction from the canonical (low-id -> high-id) axis of
      // this station pair, so both directions of a bidirectional pair curve
      // to two consistent, opposite sides.
      const lo = stations[Math.min(route.source, route.target)];
      const hi = stations[Math.max(route.source, route.target)];
      const loPx = toPx(lo.x, lo.y);
      const hiPx = toPx(hi.x, hi.y);
      const canonLen = Math.max(Math.hypot(hiPx.x - loPx.x, hiPx.y - loPx.y), 1e-6);
      const perpX = -(hiPx.y - loPx.y) / canonLen;
      const perpY = (hiPx.x - loPx.x) / canonLen;
      // Shared chord angle and direction for the whole station pair, so both
      // lanes of a bidirectional pair render their labels at the same rotation.
      route._pairAngle = Math.atan2(hiPx.y - loPx.y, hiPx.x - loPx.x);
      route._chordDir = { x: (hiPx.x - loPx.x) / canonLen, y: (hiPx.y - loPx.y) / canonLen };

      const { lane, count } = laneInfo.get(idx);
      const offset = count > 1 ? (lane - (count - 1) / 2) * LANE_OFFSET_PX : 0;
      const midX = (S.x + T.x) / 2 + perpX * offset;
      const midY = (S.y + T.y) / 2 + perpY * offset;

      const startLen = Math.max(Math.hypot(midX - S.x, midY - S.y), 1e-6);
      const startDirX = (midX - S.x) / startLen;
      const startDirY = (midY - S.y) / startLen;
      const endLen = Math.max(Math.hypot(T.x - midX, T.y - midY), 1e-6);
      const endDirX = (T.x - midX) / endLen;
      const endDirY = (T.y - midY) / endLen;

      const startX = S.x + startDirX * (nodeRadius(route.source) + 3);
      const startY = S.y + startDirY * (nodeRadius(route.source) + 3);
      const arrowLen = 16;
      const tipX = T.x - endDirX * (nodeRadius(route.target) + 3);
      const tipY = T.y - endDirY * (nodeRadius(route.target) + 3);
      const baseX = tipX - endDirX * arrowLen;
      const baseY = tipY - endDirY * arrowLen;

      const color = typeColor.get(route.type);
      ctx.strokeStyle = color;
      ctx.globalAlpha = 0.82;
      ctx.beginPath();
      ctx.moveTo(startX, startY);
      ctx.quadraticCurveTo(midX, midY, baseX, baseY);
      ctx.stroke();

      // Arrowhead: a filled triangle pointing along the curve's end tangent.
      const arrowHalfWidth = 7;
      const perpArrowX = -endDirY;
      const perpArrowY = endDirX;
      ctx.fillStyle = color;
      ctx.globalAlpha = 0.95;
      ctx.beginPath();
      ctx.moveTo(tipX, tipY);
      ctx.lineTo(baseX + perpArrowX * arrowHalfWidth, baseY + perpArrowY * arrowHalfWidth);
      ctx.lineTo(baseX - perpArrowX * arrowHalfWidth, baseY - perpArrowY * arrowHalfWidth);
      ctx.closePath();
      ctx.fill();

      route._mid = { x: midX, y: midY };
    });
    ctx.restore();
  },
};

// Labels: route id + departure/arrival on every edge, station names anchored
// outward from the network's centroid, drawn on top of everything.
const labelPlugin = {
  id: "transportLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const toPx = (x, y) => ({ x: scales.x.getPixelForValue(x), y: scales.y.getPixelForValue(y) });
    const nodePx = stations.map((s) => toPx(s.x, s.y));
    ctx.save();

    ctx.font = `600 ${LABEL_FONT_PX}px sans-serif`;
    ctx.textBaseline = "middle";
    ctx.textAlign = "center";

    // How far the rotated label box centred at (cx, cy) cuts into the nearest
    // station node (0 when clear).
    const nodePenetration = (cx, cy, angle, halfW, halfH) => {
      const cos = Math.cos(angle);
      const sin = Math.sin(angle);
      return nodePx.reduce((worst, p, i) => {
        const dx = p.x - cx;
        const dy = p.y - cy;
        const lx = dx * cos + dy * sin;
        const ly = -dx * sin + dy * cos;
        const nx = Math.max(-halfW, Math.min(halfW, lx));
        const ny = Math.max(-halfH, Math.min(halfH, ly));
        return Math.max(worst, nodeRadius(i) + 6 - Math.hypot(lx - nx, ly - ny));
      }, 0);
    };

    edges.forEach((route) => {
      let angle = route._pairAngle;
      if (angle > Math.PI / 2 || angle < -Math.PI / 2) angle += Math.PI;
      // Clamp near-vertical labels to a readable max tilt instead of following
      // the chord exactly (a steep edge would otherwise force a head-tilt).
      const maxLabelAngle = Math.PI / 4;
      if (angle > maxLabelAngle) angle = maxLabelAngle;
      if (angle < -maxLabelAngle) angle = -maxLabelAngle;
      const text = `${route.routeId}  ${route.departure}→${route.arrival}`;
      const { width } = ctx.measureText(text);
      const boxW = width + 12;

      // Start at the curve's lane midpoint; when the box would cut into a
      // station node, slide it along the chord to the nearest clear spot.
      let { x, y } = route._mid;
      const { x: ux, y: uy } = route._chordDir;
      const chordLen = Math.hypot(
        nodePx[route.target].x - nodePx[route.source].x,
        nodePx[route.target].y - nodePx[route.source].y,
      );
      let bestPenetration = nodePenetration(x, y, angle, boxW / 2, LABEL_BOX_H / 2);
      const maxShift = chordLen / 2;
      for (let step = 1; bestPenetration > 0 && step * 4 <= maxShift * 2; step += 1) {
        const shift = Math.ceil(step / 2) * 4 * (step % 2 === 1 ? 1 : -1);
        const cx = route._mid.x + ux * shift;
        const cy = route._mid.y + uy * shift;
        const pen = nodePenetration(cx, cy, angle, boxW / 2, LABEL_BOX_H / 2);
        if (pen < bestPenetration) {
          bestPenetration = pen;
          x = cx;
          y = cy;
        }
      }
      // A chord too short for the box between both nodes: lift the box off
      // the edge, perpendicular to the chord, and slide again from there.
      for (let lift = 14; bestPenetration > 0 && lift <= 56; lift += 14) {
        for (const side of [1, -1]) {
          for (let shift = 0; shift <= maxShift; shift += 6) {
            for (const dir of shift === 0 ? [1] : [1, -1]) {
              const cx = route._mid.x - uy * lift * side + ux * shift * dir;
              const cy = route._mid.y + ux * lift * side + uy * shift * dir;
              const pen = nodePenetration(cx, cy, angle, boxW / 2, LABEL_BOX_H / 2);
              if (pen < bestPenetration) {
                bestPenetration = pen;
                x = cx;
                y = cy;
              }
            }
          }
        }
      }

      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(angle);
      ctx.fillStyle = t.pageBg;
      ctx.globalAlpha = 0.88;
      ctx.fillRect(-boxW / 2, -LABEL_BOX_H / 2, boxW, LABEL_BOX_H);
      ctx.globalAlpha = 1;
      ctx.fillStyle = typeColor.get(route.type);
      ctx.fillText(text, 0, 0);
      ctx.restore();
    });

    // Direction each station's own routes leave it in (pixel space), so the
    // outward label can steer clear of them.
    const incidentDirs = new Map(stations.map((s) => [s.id, []]));
    edges.forEach((route) => {
      const a = nodePx[route.source];
      const b = nodePx[route.target];
      const abLen = Math.max(Math.hypot(b.x - a.x, b.y - a.y), 1e-6);
      incidentDirs.get(route.source).push({ x: (b.x - a.x) / abLen, y: (b.y - a.y) / abLen });
      incidentDirs.get(route.target).push({ x: (a.x - b.x) / abLen, y: (a.y - b.y) / abLen });
    });

    const centroidPx = toPx(centroid.x, centroid.y);
    ctx.font = "700 17px sans-serif";
    stations.forEach((station) => {
      const p = nodePx[station.id];
      let dx = p.x - centroidPx.x;
      let dy = p.y - centroidPx.y;
      const len = Math.hypot(dx, dy);
      if (len < 8) {
        dx = 0;
        dy = -1;
      } else {
        dx /= len;
        dy /= len;
        // Among 8 candidate directions (the centroid-outward direction plus
        // 45-degree rotations of it), pick whichever stays furthest from
        // every route leaving this station.
        const candidates = Array.from({ length: 8 }, (_, k) => {
          const theta = (k * Math.PI) / 4;
          const cos = Math.cos(theta);
          const sin = Math.sin(theta);
          return { x: dx * cos - dy * sin, y: dx * sin + dy * cos };
        });
        const neighborDirs = incidentDirs.get(station.id);
        let best = candidates[0];
        let bestWorstAlignment = Infinity;
        candidates.forEach((c) => {
          const worstAlignment = neighborDirs.reduce((m, n) => Math.max(m, c.x * n.x + c.y * n.y), -Infinity);
          if (worstAlignment < bestWorstAlignment) {
            bestWorstAlignment = worstAlignment;
            best = c;
          }
        });
        dx = best.x;
        dy = best.y;
      }
      const offset = nodeRadius(station.id) + 32;
      const labelX = p.x + dx * offset;
      const labelY = p.y + dy * offset;

      ctx.textAlign = Math.abs(dx) < 0.35 ? "center" : dx > 0 ? "left" : "right";
      ctx.textBaseline = Math.abs(dy) < 0.35 ? "middle" : dy > 0 ? "top" : "bottom";
      const { width } = ctx.measureText(station.label);
      const padX = 5;
      let boxX = labelX - padX;
      if (ctx.textAlign === "center") boxX = labelX - width / 2 - padX;
      if (ctx.textAlign === "right") boxX = labelX - width - padX;
      let boxY = labelY - 12;
      if (ctx.textBaseline === "top") boxY = labelY - 2;
      if (ctx.textBaseline === "bottom") boxY = labelY - 22;

      ctx.fillStyle = t.pageBg;
      ctx.globalAlpha = 0.92;
      ctx.fillRect(boxX, boxY, width + padX * 2, 24);
      ctx.globalAlpha = 1;
      ctx.fillStyle = t.ink;
      ctx.fillText(station.label, labelX, labelY);
    });

    ctx.restore();
  },
};

// Datasets: real station markers, plus empty "swatch" datasets so each
// route type gets a legend entry.
const nodeDataset = {
  label: "Stations",
  data: stations.map((s) => ({ x: s.x, y: s.y })),
  backgroundColor: t.ink,
  borderColor: t.pageBg,
  borderWidth: 3,
  pointRadius: stations.map((s) => nodeRadius(s.id)),
  pointHoverRadius: stations.map((s) => nodeRadius(s.id) + 4),
  showLine: false,
};

const legendSwatches = routeTypes.map((type) => ({
  label: type,
  data: [],
  backgroundColor: typeColor.get(type),
  borderColor: typeColor.get(type),
  pointStyle: "line",
  showLine: false,
}));

// Invisible hit-testable points at each route's curve midpoint so hovering
// an edge shows its full route details.
const routeHitDataset = {
  label: "Routes",
  data: edges.map((route, idx) => {
    const from = stations[route.source];
    const to = stations[route.target];
    const lo = stations[Math.min(route.source, route.target)];
    const hi = stations[Math.max(route.source, route.target)];
    const canonLen = Math.max(Math.hypot(hi.x - lo.x, hi.y - lo.y), 1e-6);
    const perpX = -(hi.y - lo.y) / canonLen;
    const perpY = (hi.x - lo.x) / canonLen;
    const { lane, count } = laneInfo.get(idx);
    const offsetMag = count > 1 ? (lane - (count - 1) / 2) * dataOffsetUnit : 0;
    return { x: (from.x + to.x) / 2 + perpX * offsetMag, y: (from.y + to.y) / 2 + perpY * offsetMag };
  }),
  backgroundColor: "rgba(0, 0, 0, 0)",
  borderColor: "rgba(0, 0, 0, 0)",
  pointRadius: 0,
  pointHoverRadius: 0,
  pointHitRadius: 14,
  showLine: false,
};

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...legendSwatches, nodeDataset, routeHitDataset] },
  plugins: [routeEdgePlugin, labelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { top: 10, right: 20, bottom: 10, left: 20 },
    },
    plugins: {
      title: {
        display: true,
        text: "network-transport-static · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "normal" },
        padding: { top: 12, bottom: 16 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          boxWidth: 24,
          filter: (item) => item.text !== "Stations" && item.text !== "Routes",
        },
      },
      tooltip: {
        callbacks: {
          title: (items) => {
            if (!items.length) return "";
            const ds = items[0].chart.data.datasets[items[0].datasetIndex];
            if (ds.label === "Stations") return stations[items[0].dataIndex].label;
            if (ds.label === "Routes") return edges[items[0].dataIndex].routeId;
            return "";
          },
          label: (item) => {
            const ds = item.chart.data.datasets[item.datasetIndex];
            if (ds.label === "Stations") {
              const station = stations[item.dataIndex];
              return `${degree[station.id]} services`;
            }
            if (ds.label === "Routes") {
              const route = edges[item.dataIndex];
              return `${route.departure} → ${route.arrival} (${route.type})`;
            }
            return "";
          },
        },
      },
    },
    scales: {
      x: { display: false, min: xScaleMin, max: xScaleMax },
      y: { display: false, min: yScaleMin, max: yScaleMax },
    },
  },
});
