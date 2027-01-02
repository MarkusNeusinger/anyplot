// anyplot.ai
// violin-grouped-swarm: Grouped Violin Plot with Swarm Overlay
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TASK = "Task type"; // role: category
const ROLE = "Developer role"; // role: group
const MINUTES = "Completion time (minutes)"; // role: value

// Data: replace this block with your own records, one object per row
const makeLcg = (seed) => {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
};
const rand = makeLcg(42);
const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
const meanStdByCell = {
  Debugging: { Junior: [42, 12], Senior: [25, 8] },
  "Feature Dev": { Junior: [65, 18], Senior: [40, 12] },
  "Code Review": { Junior: [20, 6], Senior: [12, 4] },
};
const data = Object.entries(meanStdByCell).flatMap(([task, byRole]) =>
  Object.entries(byRole).flatMap(([role, [mean, std]]) =>
    Array.from({ length: 35 }, () => ({ [TASK]: task, [ROLE]: role, [MINUTES]: Math.max(1, mean + std * gaussian()) })),
  ),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[TASK]))];
const groups = [...new Set(data.map((d) => d[ROLE]))];

// Layout: category centers on x, groups dodged around each center
const categoryUnit = 5;
const groupSpacing = 1.7;
const violinHalfWidth = 0.75;
const categoryCenters = categories.map((_, i) => i * categoryUnit);
const groupOffsets = groups.map((_, gi) => (gi - (groups.length - 1) / 2) * groupSpacing);
const xMin = categoryCenters[0] - categoryUnit / 2;
const xMax = categoryCenters[categoryCenters.length - 1] + categoryUnit / 2;

// Approximate beeswarm: bin each cell's values, spread points within a bin
// symmetrically around the violin center so overlapping points fan out.
function computeSwarmOffsets(values, halfWidth) {
  const n = values.length;
  const order = values.map((_, i) => i).sort((a, b) => values[a] - values[b]);
  const cellMin = values[order[0]];
  const range = Math.max(values[order[n - 1]] - cellMin, 1e-6);
  const nBins = Math.max(6, Math.min(16, Math.round(n / 3)));
  const bins = Array.from({ length: nBins }, () => []);
  order.forEach((origIdx) => {
    const b = Math.floor(((values[origIdx] - cellMin) / range) * nBins);
    bins[Math.min(nBins - 1, Math.max(0, b))].push(origIdx);
  });
  const offsets = new Array(n).fill(0);
  bins.forEach((binIndices) => {
    const count = binIndices.length;
    if (count <= 1) return;
    const step = Math.min(halfWidth * 0.32, (halfWidth * 1.6) / count);
    binIndices.forEach((origIdx, k) => {
      const centered = k - (count - 1) / 2;
      offsets[origIdx] = Math.max(-halfWidth * 0.92, Math.min(halfWidth * 0.92, centered * step));
    });
  });
  return offsets;
}

const hexToRgba = (hex, alpha) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${alpha})`;

// One violin (KDE curve) + swarm points per category-group cell
const cells = [];
const swarmPointsByGroup = groups.map(() => []);

categories.forEach((cat, ci) => {
  groups.forEach((grp, gi) => {
    const values = data.filter((d) => d[TASK] === cat && d[ROLE] === grp && d[MINUTES] != null).map((d) => d[MINUTES]);
    if (values.length === 0) return;
    const centerX = categoryCenters[ci] + groupOffsets[gi];
    const offsets = computeSwarmOffsets(values, violinHalfWidth);
    values.forEach((v, i) => swarmPointsByGroup[gi].push({ x: centerX + offsets[i], y: v, task: cat }));

    const n = values.length;
    const cellMean = values.reduce((a, b) => a + b, 0) / n;
    const cellStd = Math.sqrt(values.reduce((a, b) => a + (b - cellMean) ** 2, 0) / n);
    const bandwidth = Math.max(1.06 * cellStd * n ** -0.2, 1e-3);
    const lo = Math.max(0, Math.min(...values) - bandwidth * 2);
    const hi = Math.max(...values) + bandwidth * 2;
    const samples = 50;
    const curve = [];
    for (let s = 0; s <= samples; s += 1) {
      const yv = lo + ((hi - lo) * s) / samples;
      let density = 0;
      for (const v of values) {
        const u = (yv - v) / bandwidth;
        density += Math.exp(-0.5 * u * u);
      }
      curve.push({ y: yv, density: density / (n * bandwidth * Math.sqrt(2 * Math.PI)) });
    }
    const maxDensity = Math.max(...curve.map((c) => c.density));
    curve.forEach((c) => {
      c.width = (c.density / maxDensity) * violinHalfWidth;
    });
    curve[0].width = 0;
    curve[curve.length - 1].width = 0;

    cells.push({ groupIndex: gi, color: t.palette[gi], centerX, curve, cellLo: lo, cellHi: hi });
  });
});

const yMin = Math.max(0, Math.min(...cells.map((c) => c.cellLo)) - 2);
const yMax = Math.ceil((Math.max(...cells.map((c) => c.cellHi)) * 1.05) / 10) * 10;

// Violin layer: drawn behind the swarm points via a plugin hook
const violinPlugin = {
  id: "violinLayer",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    cells.forEach((cell) => {
      if (!chart.isDatasetVisible(cell.groupIndex)) return;
      ctx.beginPath();
      cell.curve.forEach((pt, i) => {
        const px = scales.x.getPixelForValue(cell.centerX - pt.width);
        const py = scales.y.getPixelForValue(pt.y);
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      for (let i = cell.curve.length - 1; i >= 0; i -= 1) {
        const pt = cell.curve[i];
        ctx.lineTo(scales.x.getPixelForValue(cell.centerX + pt.width), scales.y.getPixelForValue(pt.y));
      }
      ctx.closePath();
      ctx.fillStyle = hexToRgba(cell.color, 0.45);
      ctx.fill();
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = hexToRgba(cell.color, 0.95);
      ctx.stroke();
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Title: shrink gently when the descriptive prefix pushes the length up
const title = "Task Completion Time by Role · violin-grouped-swarm · javascript · chartjs · anyplot.ai";
const titleFontSize = title.length > 67 ? Math.max(20, Math.round(22 * Math.sqrt(67 / title.length))) : 22;

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: groups.map((g, gi) => ({
      label: g,
      data: swarmPointsByGroup[gi],
      backgroundColor: t.palette[gi],
      borderColor: t.pageBg,
      borderWidth: 1,
      radius: 3.6,
      hoverRadius: 3.6,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize, weight: "500" } },
      subtitle: {
        display: true,
        text: "Senior engineers finish every task type faster and more consistently than juniors",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 12 },
      },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (item) => `${item.raw.task}, ${item.dataset.label}: ${item.raw.y.toFixed(1)} minutes`,
        },
      },
      legend: {
        position: "top",
        align: "end",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, pointStyle: "circle" },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        afterBuildTicks: (scale) => {
          scale.ticks = categoryCenters.map((v) => ({ value: v }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => {
            const idx = categoryCenters.findIndex((c) => Math.abs(c - value) < 0.01);
            return idx >= 0 ? categories[idx] : "";
          },
        },
        grid: { display: false },
        title: { display: true, text: TASK, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: yMin,
        max: yMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: MINUTES, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [violinPlugin],
});
