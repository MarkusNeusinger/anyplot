// anyplot.ai
// hive-basic: Basic Hive Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants: hive geometry that holds for any network
// All lengths are px on a 1200 px wide design canvas; the scales map them 1:1 in x and y.
const DESIGN_SIZE = 1200;
const CENTER_X = 600;
const CENTER_Y = 680; // below the middle: the top axis reaches far up, the lower two only half as far down
const START_ANGLE = 90; // the first axis points up, the others follow clockwise
const AXIS_STEP = 120; // up to three axes sit exactly 120 degrees apart
const R_MIN = 130; // distance of the lowest-degree node on an axis
const R_MAX = 500; // distance of the highest-degree node on an axis
const AXIS_END = 525;
const LABEL_R = 552;
const CURVE_PULL = 110; // distance of an edge's control point from the center
const EDGE_WIDTH_MIN = 1;
const EDGE_WIDTH_MAX = 3;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group
const WEIGHT = "weight"; // role: weight

// Data: replace this block with your own edge list, one object per edge
// A software module dependency network: three module types become the axes.
// A deterministic LCG draws the dependencies, so the plot is the same every run.
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const groups = ["Core", "Utility", "Interface"];
  const modules = groups.flatMap((g) =>
    Array.from({ length: 12 }, (_, i) => ({ id: `${g.toLowerCase()}-${i + 1}`, group: g })),
  );
  const rows = [];
  for (let i = 0; i < modules.length; i++) {
    for (let j = i + 1; j < modules.length; j++) {
      if (modules[i].group === modules[j].group) continue;
      if (rand() < 0.11) {
        rows.push({
          [SOURCE]: modules[i].id,
          [TARGET]: modules[j].id,
          [SOURCE_GROUP]: modules[i].group,
          [TARGET_GROUP]: modules[j].group,
          [WEIGHT]: 1 + Math.floor(rand() * 4),
        });
      }
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Axes: the groups in order of appearance, evenly spaced around the center
const groups = [];
data.forEach((d) => {
  [d[SOURCE_GROUP], d[TARGET_GROUP]].forEach((g) => {
    if (g != null && !groups.includes(g)) groups.push(g);
  });
});
const AXES = groups.map((group, k) => ({
  key: group,
  label: String(group),
  angle: START_ANGLE + (groups.length <= 3 ? AXIS_STEP : 360 / groups.length) * k,
  color: t.palette[k] ?? t.inkSoft, // past eight groups: out of palette, neutral
}));
const axisByKey = new Map(AXES.map((axis) => [axis.key, axis]));

// Nodes: the distinct values of source and target, degree counted from the edges
const nodeById = new Map();
const addNode = (id, group) => {
  if (id == null || group == null) return null;
  if (!nodeById.has(id)) nodeById.set(id, { id, axis: group, degree: 0 });
  return nodeById.get(id);
};
const edges = [];
let withinGroupEdges = 0;
data.forEach((d) => {
  const a = addNode(d[SOURCE], d[SOURCE_GROUP]);
  const b = addNode(d[TARGET], d[TARGET_GROUP]);
  if (!a || !b) return;
  if (a.axis === b.axis) {
    withinGroupEdges += 1; // hive plots draw cross-axis edges only
    return;
  }
  a.degree += 1;
  b.degree += 1;
  edges.push({ a, b, weight: d[WEIGHT] });
});
const nodes = [...nodeById.values()];

const degrees = nodes.map((n) => n.degree);
const minDegree = Math.min(...degrees);
const degreeSpan = Math.max(...degrees) - minDegree || 1;

// Position by degree rank within each axis: several nodes share a degree, and
// raw-value placement would stack them on one spot. Rank keeps the order
// (higher degree = further out) and gives every node its own place.
AXES.forEach((axis) => {
  const axisNodes = nodes
    .filter((n) => n.axis === axis.key)
    .sort((p, q) => p.degree - q.degree || p.id.localeCompare(q.id, undefined, { numeric: true }));
  const rad = (axis.angle * Math.PI) / 180;
  axisNodes.forEach((node, rank) => {
    const radius = R_MIN + (rank / Math.max(1, axisNodes.length - 1)) * (R_MAX - R_MIN);
    node.x = CENTER_X + radius * Math.cos(rad);
    node.y = CENTER_Y - radius * Math.sin(rad);
    node.axisColor = axis.color;
  });
});

const axisGeometry = AXES.map((axis) => {
  const rad = (axis.angle * Math.PI) / 180;
  return {
    ...axis,
    endX: CENTER_X + AXIS_END * Math.cos(rad),
    endY: CENTER_Y - AXIS_END * Math.sin(rad),
    labelX: CENTER_X + LABEL_R * Math.cos(rad),
    labelY: CENTER_Y - LABEL_R * Math.sin(rad),
  };
});

// Edge curves bend toward the center, along the bisector of the two axes
function bisectorControlPoint(angleA, angleB) {
  const diff = ((angleB - angleA + 540) % 360) - 180;
  if (Math.abs(diff) > 179.9) return { x: CENTER_X, y: CENTER_Y };
  const rad = ((angleA + diff / 2) * Math.PI) / 180;
  return { x: CENTER_X + CURVE_PULL * Math.cos(rad), y: CENTER_Y - CURVE_PULL * Math.sin(rad) };
}

const weights = edges.map((e) => e.weight).filter((w) => w != null);
const weightLo = Math.min(...weights);
const weightSpan = Math.max(...weights) - weightLo || 1;
const edgeGeometry = edges.map(({ a, b, weight }) => ({
  a,
  b,
  width:
    weight == null
      ? EDGE_WIDTH_MIN
      : EDGE_WIDTH_MIN + ((weight - weightLo) / weightSpan) * (EDGE_WIDTH_MAX - EDGE_WIDTH_MIN),
  control: bisectorControlPoint(axisByKey.get(a.axis).angle, axisByKey.get(b.axis).angle),
}));

const subtitle = [
  "Distance from center: rank by degree, highest outermost · marker size: degree · edge width: dependency weight",
];
if (withinGroupEdges > 0) {
  subtitle.push(
    `${withinGroupEdges} edge${withinGroupEdges === 1 ? "" : "s"} within one group not drawn, since a hive plot shows edges between axes`,
  );
}

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Custom plugin: draws hive axes and curved edges behind the node markers
const hiveGeometryPlugin = {
  id: "hiveGeometry",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const shown = (axisKey) => chart.isDatasetVisible(AXES.findIndex((axis) => axis.key === axisKey));
    const px = (v) => scales.x.getPixelForValue(v);
    const py = (v) => scales.y.getPixelForValue(v);

    ctx.save();
    ctx.globalAlpha = 0.3;
    edgeGeometry.forEach(({ a, b, control, width }) => {
      if (!shown(a.axis) || !shown(b.axis)) return; // a hidden group takes its edges along
      // Gradient between the two endpoint colors, so an edge favors neither side
      const gradient = ctx.createLinearGradient(px(a.x), py(a.y), px(b.x), py(b.y));
      gradient.addColorStop(0, a.axisColor);
      gradient.addColorStop(1, b.axisColor);
      ctx.lineWidth = width;
      ctx.beginPath();
      ctx.moveTo(px(a.x), py(a.y));
      ctx.quadraticCurveTo(px(control.x), py(control.y), px(b.x), py(b.y));
      ctx.strokeStyle = gradient;
      ctx.stroke();
    });
    ctx.globalAlpha = 1;

    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 2;
    axisGeometry.filter((axis) => shown(axis.key)).forEach((axis) => {
      ctx.beginPath();
      ctx.moveTo(px(CENTER_X), py(CENTER_Y));
      ctx.lineTo(px(axis.endX), py(axis.endY));
      ctx.stroke();
    });

    ctx.fillStyle = t.ink;
    ctx.font = "600 20px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    axisGeometry.filter((axis) => shown(axis.key)).forEach((axis) => {
      ctx.fillText(axis.label, px(axis.labelX), py(axis.labelY));
    });
    ctx.restore();
  },
};

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: AXES.map((axis) => ({
      label: `${axis.label} modules`,
      data: nodes
        .filter((n) => n.axis === axis.key)
        .map((n) => ({ x: n.x, y: n.y, id: n.id, degree: n.degree })),
      backgroundColor: axis.color,
      borderColor: t.pageBg,
      borderWidth: 1.5,
      pointRadius: (pointCtx) => 4 + (((pointCtx.raw?.degree ?? minDegree) - minDegree) / degreeSpan) * 8,
      pointHoverRadius: (pointCtx) => 6 + (((pointCtx.raw?.degree ?? minDegree) - minDegree) / degreeSpan) * 8,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    scales: {
      x: { type: "linear", min: 0, max: DESIGN_SIZE, display: false },
      y: { type: "linear", min: 0, max: DESIGN_SIZE, reverse: true, display: false },
    },
    plugins: {
      title: {
        display: true,
        text: "hive-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 6 },
      },
      subtitle: {
        display: true,
        text: subtitle,
        color: t.inkSoft,
        font: { size: 16 },
        padding: { bottom: 14 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true },
      },
      tooltip: {
        callbacks: {
          label: (tooltipCtx) => `${tooltipCtx.raw.id} · degree ${tooltipCtx.raw.degree}`,
        },
      },
    },
  },
  plugins: [hiveGeometryPlugin],
});

// One design px is one canvas px in both directions, so the axes keep their 120 degrees on screen
const fitScales = () => {
  const unit = chart.width / DESIGN_SIZE;
  const { left, right, top, bottom } = chart.chartArea;
  chart.options.scales.x.min = left / unit;
  chart.options.scales.x.max = right / unit;
  chart.options.scales.y.min = top / unit;
  chart.options.scales.y.max = bottom / unit;
  chart.update();
};
fitScales();
