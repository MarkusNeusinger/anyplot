// anyplot.ai
// hive-basic: Basic Hive Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants: hive geometry that holds for any network
const START_ANGLE = 90; // the first axis points up, the others follow in equal steps
const R_MIN = 3; // position of the lowest-degree node on an axis
const R_MAX = 11.5; // position of the highest-degree node on an axis
const AXIS_END = 12.5;
const LABEL_R = 13.8;
const CURVE_PULL = 2.6; // distance of an edge's control point from the center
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
  angle: START_ANGLE + (360 / groups.length) * k,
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
data.forEach((d) => {
  const a = addNode(d[SOURCE], d[SOURCE_GROUP]);
  const b = addNode(d[TARGET], d[TARGET_GROUP]);
  if (!a || !b || a.axis === b.axis) return; // hive plots draw cross-axis edges only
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
    node.x = radius * Math.cos(rad);
    node.y = radius * Math.sin(rad);
    node.axisColor = axis.color;
  });
});

const axisGeometry = AXES.map((axis) => {
  const rad = (axis.angle * Math.PI) / 180;
  return {
    ...axis,
    endX: AXIS_END * Math.cos(rad),
    endY: AXIS_END * Math.sin(rad),
    labelX: LABEL_R * Math.cos(rad),
    labelY: LABEL_R * Math.sin(rad),
  };
});

// Edge curves bend toward the center, along the bisector of the two axes
function bisectorControlPoint(angleA, angleB) {
  const diff = ((angleB - angleA + 540) % 360) - 180;
  if (Math.abs(diff) > 179.9) return { x: 0, y: 0 };
  const rad = ((angleA + diff / 2) * Math.PI) / 180;
  return { x: CURVE_PULL * Math.cos(rad), y: CURVE_PULL * Math.sin(rad) };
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

// Scale domains follow the geometry: the axes with their labels, plus a margin
const labelYs = axisGeometry.map((axis) => axis.labelY);
const xReach = LABEL_R + 2.2;
const yLow = Math.min(...labelYs) - 2.1;
const yHigh = Math.max(...labelYs) + 1.2;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Custom plugin: draws hive axes and curved edges behind the node markers
const hiveGeometryPlugin = {
  id: "hiveGeometry",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const px = (v) => scales.x.getPixelForValue(v);
    const py = (v) => scales.y.getPixelForValue(v);

    ctx.save();
    ctx.globalAlpha = 0.3;
    edgeGeometry.forEach(({ a, b, control, width }) => {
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
    axisGeometry.forEach((axis) => {
      ctx.beginPath();
      ctx.moveTo(px(0), py(0));
      ctx.lineTo(px(axis.endX), py(axis.endY));
      ctx.stroke();
    });

    ctx.fillStyle = t.ink;
    ctx.font = "600 20px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    axisGeometry.forEach((axis) => {
      ctx.fillText(axis.label, px(axis.labelX), py(axis.labelY));
    });
    ctx.restore();
  },
};

new Chart(canvas, {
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
      x: { type: "linear", min: -xReach, max: xReach, display: false },
      y: { type: "linear", min: yLow, max: yHigh, display: false },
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
        text: "Distance from center and marker size: node degree · edge width: dependency weight",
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
