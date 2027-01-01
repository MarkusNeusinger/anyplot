// anyplot.ai
// heatmap-adjacency: Network Adjacency Matrix Heatmap
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source node"; // role: source
const TARGET = "Target node"; // role: target
const WEIGHT = "Connection weight"; // role: weight
const GROUP = "Source group"; // role: extra

// Data: replace this block with your own records, one object per node pair (n x n),
// ordered by group so the groups form blocks along the diagonal; no edge is null
const data = (() => {
  const rows = [];
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const teams = [
    { name: "Design", size: 7 },
    { name: "Engineering", size: 9 },
    { name: "Marketing", size: 6 },
  ];
  const nodes = teams.flatMap((team) =>
    Array.from({ length: team.size }, (_, i) => ({ label: `${team.name[0]}${i + 1}`, group: team.name })),
  );
  // Symmetric weighted graph: same-team pairs connect more often and more strongly
  const weights = nodes.map(() => nodes.map(() => null));
  for (let i = 0; i < nodes.length; i++) {
    for (let j = i + 1; j < nodes.length; j++) {
      const same = nodes[i].group === nodes[j].group;
      if (rand() < (same ? 0.85 : 0.22)) {
        weights[i][j] = weights[j][i] = (same ? 0.5 : 0.1) + rand() * (same ? 0.5 : 0.25);
      }
    }
  }
  nodes.forEach((source, i) =>
    nodes.forEach((target, j) =>
      rows.push({ [SOURCE]: source.label, [TARGET]: target.label, [WEIGHT]: weights[i][j], [GROUP]: source.group }),
    ),
  );
  return rows;
})();

// Plot: reads only data and the constants above
const labels = [...new Set(data.map((d) => d[SOURCE]))];
const groups = [...new Set(data.map((d) => d[GROUP]))];
const groupOf = new Map(data.map((d) => [d[SOURCE], d[GROUP]]));
const groupBoundaries = labels.map((_, i) => i).filter((i) => i > 0 && groupOf.get(labels[i]) !== groupOf.get(labels[i - 1]));
const edges = data.filter((d) => d[WEIGHT] != null && d[SOURCE] !== d[TARGET]);
const weightValues = edges.map((d) => d[WEIGHT]);
const lo = Math.min(...weightValues);
const hi = Math.max(...weightValues);
const nodeCount = labels.length;

// the color at v (0..1) along the [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js has no color bar, so a small plugin draws it; the cells are the dataset's own square points
const colorbarPlugin = {
  id: "colorbarPlugin",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barWidth = 26;
    const barX = chartArea.right + 46;
    const barTop = chartArea.top;
    const barHeight = chartArea.height;

    const gradient = ctx.createLinearGradient(0, barTop + barHeight, 0, barTop);
    t.seqFields.forEach(([position, hex]) => gradient.addColorStop(position, hex));

    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barTop, barWidth, barHeight);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barTop, barWidth, barHeight);

    // round ticks across the weight range, placed by their position on the ramp
    const rawStep = (hi - lo) / 4;
    const magnitude = 10 ** Math.floor(Math.log10(rawStep));
    const step = [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= rawStep);
    const ticks = [];
    for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) ticks.push(v);
    ctx.strokeStyle = t.inkSoft;
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ticks.forEach((v) => {
      const ty = barTop + barHeight * (1 - (v - lo) / (hi - lo));
      ctx.beginPath();
      ctx.moveTo(barX + barWidth, ty);
      ctx.lineTo(barX + barWidth + 5, ty);
      ctx.stroke();
      ctx.fillText(v.toFixed(2), barX + barWidth + 9, ty);
    });

    ctx.translate(barX + barWidth + 62, barTop + barHeight / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = t.ink;
    ctx.font = "15px sans-serif";
    ctx.fillText(WEIGHT, 0, 0);
    ctx.restore();
  },
};

// Frame and group dividers that expose the block-diagonal structure
const frameDividers = {
  id: "frameDividers",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    const { left, right, top, bottom } = chartArea;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(left, top, right - left, bottom - top);
    ctx.strokeStyle = t.ink;
    ctx.globalAlpha = 0.35;
    ctx.lineWidth = 2;
    groupBoundaries.forEach((index) => {
      const frac = index / nodeCount;
      const bx = left + frac * (right - left);
      const by = top + frac * (bottom - top);
      ctx.beginPath();
      ctx.moveTo(bx, top);
      ctx.lineTo(bx, bottom);
      ctx.moveTo(left, by);
      ctx.lineTo(right, by);
      ctx.stroke();
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: WEIGHT,
        data: edges.map((d) => ({ x: d[TARGET], y: d[SOURCE] })),
        pointStyle: "rect",
        // a rect point has half-side 0.7071 * radius; fill the cell minus a 2 px gap
        pointRadius: (c) => (Math.min(c.chart.scales.x.width, c.chart.scales.y.height) / nodeCount - 2) / 2 / Math.SQRT1_2,
        pointHoverRadius: 0,
        pointHitRadius: (c) => Math.min(c.chart.scales.x.width, c.chart.scales.y.height) / nodeCount / 2,
        backgroundColor: edges.map((d) => rampAt(t.seqFields, (d[WEIGHT] - lo) / (hi - lo))),
        borderWidth: 0,
      },
    ],
  },
  plugins: [frameDividers, colorbarPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 150, bottom: 6 } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-adjacency · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "Groups: " + groups.map((g) => `${g[0]} = ${g}`).join(" · "),
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 16 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (c) => {
            const d = edges[c.dataIndex];
            return `${d[SOURCE]} → ${d[TARGET]}: ${WEIGHT} ${d[WEIGHT].toFixed(2)}`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "category",
        labels,
        position: "top",
        offset: true,
        grid: { display: false },
        border: { display: false },
        // rotated labels are anchored at the top of their text line; shift by half a line so each is centered on its column
        ticks: { color: t.inkSoft, font: { size: 14 }, autoSkip: false, maxRotation: 90, minRotation: 90, labelOffset: 14 * 1.2 },
        title: { display: true, text: TARGET, color: t.ink, font: { size: 14 } },
      },
      y: {
        type: "category",
        labels,
        reverse: false,
        offset: true,
        grid: { display: false },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 14 }, autoSkip: false },
        title: { display: true, text: SOURCE, color: t.ink, font: { size: 14 } },
      },
    },
  },
});
