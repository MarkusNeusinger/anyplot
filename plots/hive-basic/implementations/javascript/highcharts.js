// anyplot.ai
// hive-basic: Basic Hive Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group
const WEIGHT = "weight"; // role: weight

// Data: replace this block with your own edges, one object per row.
// A software module dependency network: Interface modules call Utility
// modules, Utility modules call Core, and a few Interface modules call Core
// directly. Only cross-group edges are listed, because a hive plot encodes
// structure between axes.
const data = (() => {
  let seed = 42; // deterministic LCG — Math.random() is not reproducible
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const modules = (group) => Array.from({ length: 10 }, (_, i) => `${group[0]}${i + 1}`);
  const rows = [];
  const connect = (fromGroup, toGroup, count) => {
    const fromNodes = modules(fromGroup);
    const toNodes = modules(toGroup);
    for (let i = 0; i < count; i++) {
      rows.push({
        [SOURCE]: fromNodes[Math.floor(rand() * fromNodes.length)],
        [TARGET]: toNodes[Math.floor(rand() * toNodes.length)],
        [SOURCE_GROUP]: fromGroup,
        [TARGET_GROUP]: toGroup,
        [WEIGHT]: 1 + Math.floor(rand() * 3),
      });
    }
  };
  connect("Interface", "Utility", 24);
  connect("Utility", "Core", 20);
  connect("Interface", "Core", 9);
  return rows;
})();

// Plot: reads only data and the constants above
// Nodes are the distinct values of source and target; a node's degree is the
// number of edges that touch it.
const nodeMap = new Map();
const touch = (name, group) => {
  if (!nodeMap.has(name)) nodeMap.set(name, { name, group, degree: 0 });
  nodeMap.get(name).degree += 1;
};
data.forEach((d) => {
  touch(d[SOURCE], d[SOURCE_GROUP]);
  touch(d[TARGET], d[TARGET_GROUP]);
});
const nodes = [...nodeMap.values()];
const AXES = [...new Set(nodes.map((n) => n.group))].sort();
const maxDegree = Math.max(...nodes.map((n) => n.degree), 1);
const maxWeight = Math.max(...data.map((d) => d[WEIGHT]), 1);

// Edges per axis pair: the busiest pair gets lighter strokes so its
// near-parallel curves stay traceable.
const pairKey = (d) => [d[SOURCE_GROUP], d[TARGET_GROUP]].sort().join("|");
const pairCounts = {};
data.forEach((d) => {
  pairCounts[pairKey(d)] = (pairCounts[pairKey(d)] || 0) + 1;
});
const busiestPairCount = Math.max(...Object.values(pairCounts));

Highcharts.chart("container", {
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [10, 10, 10, 10],
    events: {
      load: function () {
        const chart = this;
        const renderer = chart.renderer;
        const cx = chart.plotLeft + chart.plotWidth / 2;
        const plotCy = chart.plotTop + chart.plotHeight / 2;
        const half = Math.min(chart.plotWidth, chart.plotHeight) / 2;
        const axisLen = half * 0.86; // leave room for axis-name labels
        const labelLen = axisLen + 34;
        const rMin = axisLen * 0.15;
        const rMax = axisLen * 0.98;
        const step = 360 / AXES.length;

        // angle 0 points straight up; axes are evenly spaced around the hub.
        const axisAngleRad = (axisIdx) => ((axisIdx * step - 90) * Math.PI) / 180;

        // The fan is not vertically symmetric, so recenter cy on the
        // vertical bounding box of the axis tips instead of the plot center.
        const sines = AXES.map((_, axisIdx) => Math.sin(axisAngleRad(axisIdx)));
        const verticalBalance = (Math.min(...sines) + Math.max(...sines)) / 2;
        const cy = plotCy - labelLen * verticalBalance;

        const pointAt = (axisIdx, radius) => {
          const rad = axisAngleRad(axisIdx);
          return { x: cx + radius * Math.cos(rad), y: cy + radius * Math.sin(rad) };
        };

        // Axis spokes + labels (label color mirrors its axis's node color,
        // doubling as the legend).
        AXES.forEach((name, axisIdx) => {
          const tip = pointAt(axisIdx, axisLen);
          renderer
            .path(["M", cx, cy, "L", tip.x, tip.y])
            .attr({ stroke: t.inkSoft, "stroke-width": 2, opacity: 0.5 })
            .add();

          const labelPos = pointAt(axisIdx, labelLen);
          const dy = Math.sin(axisAngleRad(axisIdx)) < -0.3 ? -6 : 16;
          renderer
            .text(name, labelPos.x, labelPos.y + dy)
            .attr({ align: "center", zIndex: 5 })
            .css({ color: t.palette[axisIdx % t.palette.length], fontSize: "16px", fontWeight: "600" })
            .add();
        });

        // Node positions: ranked by degree within their own axis so ties never
        // collapse onto one point; higher degree sits farther from the hub.
        const position = {};
        AXES.forEach((axis, axisIdx) => {
          const onAxis = nodes.filter((n) => n.group === axis).sort((a, b) => a.degree - b.degree);
          onAxis.forEach((n, rank) => {
            const radius = onAxis.length > 1 ? rMin + (rank / (onAxis.length - 1)) * (rMax - rMin) : rMin;
            position[n.name] = pointAt(axisIdx, radius);
          });
        });

        // Edges as gentle curves bowed toward the center; width follows weight.
        data.forEach((d) => {
          const p1 = position[d[SOURCE]];
          const p2 = position[d[TARGET]];
          const midX = (p1.x + p2.x) / 2;
          const midY = (p1.y + p2.y) / 2;
          const ctrlX = midX + (cx - midX) * 0.35;
          const ctrlY = midY + (cy - midY) * 0.35;
          const isBusiest = pairCounts[pairKey(d)] === busiestPairCount;
          renderer
            .path(["M", p1.x, p1.y, "Q", ctrlX, ctrlY, p2.x, p2.y])
            .attr({
              stroke: t.inkSoft,
              "stroke-width": (0.6 + 0.9 * (d[WEIGHT] / maxWeight)) * (isBusiest ? 0.8 : 1),
              fill: "none",
              opacity: isBusiest ? 0.22 : 0.32,
            })
            .add();
        });

        // Nodes on top of the edges; radius also follows degree.
        nodes.forEach((n) => {
          const p = position[n.name];
          renderer
            .circle(p.x, p.y, 6 + 5 * (n.degree / maxDegree))
            .attr({
              fill: t.palette[AXES.indexOf(n.group) % t.palette.length],
              stroke: t.pageBg,
              "stroke-width": 1.5,
            })
            .add();
        });
      },
    },
  },
  title: {
    text: "hive-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Distance from the center = node degree · line width = edge weight",
    style: { color: t.inkSoft, fontSize: "16px" },
  },
  credits: { enabled: false },
  plotOptions: { series: { animation: false } },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  tooltip: { enabled: false },
  series: [],
});
