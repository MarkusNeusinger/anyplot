// anyplot.ai
// alluvial-opinion-flow: Opinion Flow Diagram
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 92/100 | Created: 2026-12-21
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: opacity tiers that set stable respondents apart from changers
const ALPHA_STABLE = 0.78; // stayed in the same category
const ALPHA_NET = 0.42; // changers in the dominant direction of a category pair
const ALPHA_COUNTER = t.theme === "dark" ? 0.26 : 0.14; // the smaller flow running back against it; the dark page needs more to stay traceable

// Columns: set these to your data's column names
const WAVE = "Survey wave"; // role: wave
const NEXT_WAVE = "Next survey wave"; // role: extra
const SOURCE = "Satisfaction in wave"; // role: source_category
const TARGET = "Satisfaction in next wave"; // role: target_category
const RESPONDENTS = "Respondents"; // role: flow_count

// Data: replace this block with your own records, one object per row
// A 1,000-member panel rates a fitness app each quarter; rows = from-level, columns = to-level
const panelWaves = ["Wave 1 · Q1", "Wave 2 · Q2", "Wave 3 · Q3", "Wave 4 · Q4"];
const levels = ["Very satisfied", "Satisfied", "Neutral", "Dissatisfied", "Very dissatisfied"];
const transitions = [
  [[112, 18, 6, 3, 1], [34, 180, 30, 12, 4], [26, 52, 150, 50, 22], [3, 14, 20, 125, 28], [1, 2, 5, 14, 88]],
  [[150, 18, 4, 3, 1], [36, 190, 25, 12, 3], [24, 34, 110, 30, 13], [2, 12, 14, 146, 30], [1, 2, 4, 12, 124]],
  [[184, 20, 5, 3, 1], [38, 182, 20, 12, 4], [20, 26, 78, 21, 12], [2, 10, 10, 152, 29], [1, 2, 3, 10, 155]],
];
const data = transitions.flatMap((matrix, w) =>
  matrix.flatMap((row, s) =>
    row.map((count, k) => ({
      [WAVE]: panelWaves[w],
      [NEXT_WAVE]: panelWaves[w + 1],
      [SOURCE]: levels[s],
      [TARGET]: levels[k],
      [RESPONDENTS]: count,
    })),
  ),
);

// Plot: reads only data and the constants above
const rows = data.filter(
  (d) => d[WAVE] != null && d[NEXT_WAVE] != null && d[SOURCE] != null && d[TARGET] != null && d[RESPONDENTS] > 0,
);
const waves = [...new Set(rows.flatMap((d) => [d[WAVE], d[NEXT_WAVE]]))];
const categories = [...new Set(rows.flatMap((d) => [d[SOURCE], d[TARGET]]))];

// Ordered categories: steps of the Imprint diverging marks ramp, first category on the blue pole
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const colorOf = categories.map((_, i) => rampAt(t.divMarks, categories.length > 1 ? 1 - i / (categories.length - 1) : 0.5));
const rgba = (hex, a) => `rgba(${[0, 1, 2].map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16)).join(",")},${a})`;
const luminance = (hex) => {
  const lin = [0, 1, 2].map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};
const contrast = (a, b) => (Math.max(luminance(a), luminance(b)) + 0.05) / (Math.min(luminance(a), luminance(b)) + 0.05);
const labelInk = (fill) => [t.ink, t.pageBg].reduce((best, c) => (contrast(c, fill) > contrast(best, fill) ? c : best));

// Node sizes: respondents per category and wave (inflow or outflow, whichever is larger)
const sumWhere = (pred) => rows.filter(pred).reduce((s, d) => s + d[RESPONDENTS], 0);
const nodeTotals = waves.map((w) =>
  categories.map((c) => Math.max(sumWhere((d) => d[WAVE] === w && d[SOURCE] === c), sumWhere((d) => d[NEXT_WAVE] === w && d[TARGET] === c))),
);
const columnMax = Math.max(...nodeTotals.map((col) => col.reduce((s, v) => s + v, 0)));
const gap = columnMax * 0.028;
const nodeWidth = 0.075;
const nodeTop = nodeTotals.map((col) => col.map((_, c) => col.slice(0, c).reduce((s, v) => s + v, 0) + c * gap));
const yMax = Math.max(...nodeTop.map((col, w) => col[col.length - 1] + nodeTotals[w][col.length - 1]));

// Flow ribbons: closed polygons between neighbouring columns, stacked inside each node
const outCursor = nodeTop.map((col) => [...col]);
const inCursor = nodeTop.map((col) => [...col]);
const ease = (u) => u * u * (3 - 2 * u);
const steps = Array.from({ length: 41 }, (_, i) => i / 40);
const flowCount = (w, s, k) => sumWhere((d) => d[WAVE] === waves[w] && d[SOURCE] === categories[s] && d[TARGET] === categories[k]);
const ribbons = [];
const gapSummaries = [];
waves.slice(0, -1).forEach((_, w) => {
  let stayed = 0;
  let moved = 0;
  let net = 0;
  categories.forEach((_, s) => {
    categories.forEach((_, k) => {
      const count = flowCount(w, s, k);
      if (count <= 0) return;
      const back = flowCount(w, k, s);
      const tier = s === k ? "stable" : count >= back ? "net" : "counter";
      if (s === k) stayed += count;
      else {
        moved += count;
        net += count * Math.sign(s - k);
      }
      const y0 = outCursor[w][s];
      const y1 = inCursor[w + 1][k];
      outCursor[w][s] += count;
      inCursor[w + 1][k] += count;
      const x0 = w + nodeWidth / 2;
      const x1 = w + 1 - nodeWidth / 2;
      const top = steps.map((u) => ({ x: x0 + (x1 - x0) * u, y: y0 + (y1 - y0) * ease(u) }));
      const bottom = steps.map((u) => ({ x: x0 + (x1 - x0) * u, y: y0 + count + (y1 - y0) * ease(u) })).reverse();
      ribbons.push({
        label: `${waves[w]} → ${waves[w + 1]}: ${categories[s]} → ${categories[k]}, ${count} respondents`,
        data: [...top, ...bottom],
        showLine: true,
        fill: "shape",
        tension: 0,
        pointRadius: 0,
        pointHitRadius: 4,
        borderWidth: 0,
        backgroundColor: rgba(colorOf[s], { stable: ALPHA_STABLE, net: ALPHA_NET, counter: ALPHA_COUNTER }[tier]),
        order: { stable: 2, net: 3, counter: 4 }[tier],
        isFlow: true,
      });
    });
  });
  const lean = net === 0 ? "no net lean" : `net ${net > 0 ? "+" : "−"}${Math.abs(net)} toward ${net > 0 ? categories[0] : categories[categories.length - 1]}`;
  const extremeShare = (col) => {
    const total = nodeTotals[col].reduce((sum, v) => sum + v, 0);
    return Math.round((100 * (nodeTotals[col][0] + nodeTotals[col][categories.length - 1])) / total);
  };
  const polar = categories.length > 2 ? `both extremes ${extremeShare(w)}% → ${extremeShare(w + 1)}%` : lean;
  gapSummaries.push(`Stayed ${Math.round((100 * stayed) / (stayed + moved))}% · changed ${moved} · ${polar}`);
});

// Category blocks: one closed rectangle per category and wave, drawn over the ribbons
const nodes = categories.map((c, i) => ({
  label: c,
  data: waves.flatMap((_, w) => {
    const [x0, x1, y0, y1] = [w - nodeWidth / 2, w + nodeWidth / 2, nodeTop[w][i], nodeTop[w][i] + nodeTotals[w][i]];
    return nodeTotals[w][i] > 0 ? [{ x: x0, y: y0 }, { x: x1, y: y0 }, { x: x1, y: y1 }, { x: x0, y: y1 }, { x: x0, y: y0 }, { x: NaN, y: NaN }] : [];
  }),
  showLine: true,
  spanGaps: false,
  fill: "shape",
  tension: 0,
  pointRadius: 0,
  pointHitRadius: 0,
  borderWidth: 1.5,
  borderColor: t.pageBg,
  backgroundColor: colorOf[i],
  order: 1,
}));

// Node counts and per-transition summaries: text beside the library's marks
const flowLabels = {
  id: "flowLabels",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "600 14px sans-serif";
    nodeTotals.forEach((col, w) =>
      col.forEach((n, i) => {
        const yTop = scales.y.getPixelForValue(nodeTop[w][i]);
        const yBot = scales.y.getPixelForValue(nodeTop[w][i] + n);
        if (n <= 0 || Math.abs(yBot - yTop) < 16) return;
        ctx.fillStyle = labelInk(colorOf[i]);
        ctx.fillText(String(n), scales.x.getPixelForValue(w), (yTop + yBot) / 2);
      }),
    );
    ctx.font = "15px sans-serif";
    ctx.fillStyle = t.inkSoft;
    gapSummaries.forEach((text, w) => ctx.fillText(text, scales.x.getPixelForValue(w + 0.5), chartArea.bottom + 26));
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...nodes, ...ribbons] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 24, right: 24, bottom: 44 } },
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      title: {
        display: true,
        text: "alluvial-opinion-flow · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 8, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: [
          `Fitness app satisfaction across ${waves.length} quarterly panel waves · ribbon width = ${RESPONDENTS.toLowerCase()} making each transition`,
          "Solid ribbons stayed at their level · mid-tone ribbons carry the net direction of change · faint ribbons are the smaller counter-flow",
        ],
        color: t.inkSoft,
        font: { size: 16 },
        padding: { bottom: 10 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 15 },
          boxWidth: 22,
          boxHeight: 14,
          padding: 18,
          generateLabels: () =>
            categories.map((c, i) => ({ text: c, fillStyle: colorOf[i], strokeStyle: colorOf[i], lineWidth: 0, fontColor: t.ink, datasetIndex: i })),
        },
        onClick: () => {},
      },
      tooltip: {
        filter: (item) => item.dataset.isFlow === true,
        callbacks: { title: () => "", label: (item) => item.dataset.label },
      },
    },
    scales: {
      x: {
        type: "linear",
        position: "top",
        min: -nodeWidth / 2 - 0.02,
        max: waves.length - 1 + nodeWidth / 2 + 0.02,
        afterBuildTicks: (axis) => {
          axis.ticks = waves.map((_, i) => ({ value: i }));
        },
        ticks: { color: t.ink, font: { size: 16, weight: "600" }, callback: (v) => waves[v] ?? "", padding: 6 },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "linear",
        reverse: true,
        min: 0,
        max: yMax,
        display: false,
      },
    },
  },
  plugins: [flowLabels],
});
