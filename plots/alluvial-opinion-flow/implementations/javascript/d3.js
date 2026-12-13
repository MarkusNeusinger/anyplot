// anyplot.ai
// alluvial-opinion-flow: Opinion Flow Diagram
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const WAVE = "Wave"; // role: wave
const SOURCE = "Source category"; // role: source_category
const TARGET = "Target category"; // role: target_category
const FLOW = "Respondents"; // role: flow_count
const NEXT_WAVE = "Next wave"; // role: extra
const STATEMENT = "Public transport should get priority over new roads"; // role: extra

// Data: replace this block with your own records, one object per flow
// (the first wave has only outgoing flows, the last only incoming ones)
const data = (() => {
  const rows = [];
  // Quarterly opinion survey, 1000 respondents, 5-point agreement scale.
  const categories = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"];
  const waveLabels = ["Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"];
  // Row-stochastic transition matrices (source category share -> target category).
  // Neutral is the least "sticky" category and the extremes retain a growing
  // share wave over wave, modeling gradual opinion polarization.
  const transitionMatrices = [
    [
      [0.7, 0.22, 0.05, 0.02, 0.01],
      [0.1, 0.62, 0.2, 0.06, 0.02],
      [0.05, 0.2, 0.45, 0.2, 0.1],
      [0.02, 0.06, 0.2, 0.62, 0.1],
      [0.01, 0.02, 0.05, 0.22, 0.7],
    ],
    [
      [0.74, 0.19, 0.04, 0.02, 0.01],
      [0.12, 0.6, 0.18, 0.07, 0.03],
      [0.08, 0.19, 0.38, 0.2, 0.15],
      [0.03, 0.07, 0.18, 0.6, 0.12],
      [0.01, 0.02, 0.04, 0.19, 0.74],
    ],
    [
      [0.76, 0.17, 0.03, 0.02, 0.02],
      [0.13, 0.58, 0.16, 0.08, 0.05],
      [0.1, 0.18, 0.32, 0.2, 0.2],
      [0.05, 0.08, 0.16, 0.58, 0.13],
      [0.02, 0.02, 0.03, 0.17, 0.76],
    ],
  ];
  let totals = [150, 250, 300, 200, 100]; // wave-1 totals, sums to 1000
  for (let w = 0; w < transitionMatrices.length; w++) {
    const nextTotals = new Array(categories.length).fill(0);
    for (let s = 0; s < categories.length; s++) {
      for (let tgt = 0; tgt < categories.length; tgt++) {
        const count = totals[s] * transitionMatrices[w][s][tgt];
        if (count > 0.5) {
          rows.push({
            [WAVE]: waveLabels[w],
            [NEXT_WAVE]: waveLabels[w + 1],
            [SOURCE]: categories[s],
            [TARGET]: categories[tgt],
            [FLOW]: count,
          });
        }
        nextTotals[tgt] += count;
      }
    }
    totals = nextTotals;
  }
  return rows;
})();

// Plot: reads only data and the constants above
const flowRows = data.filter((d) => d[FLOW] != null && d[FLOW] > 0 && d[SOURCE] != null && d[TARGET] != null);
const waveLabels = [...new Set(flowRows.map((d) => d[WAVE]))];
waveLabels.push(flowRows[flowRows.length - 1][NEXT_WAVE]);
const categories = [...new Set([...flowRows.map((d) => d[SOURCE]), ...flowRows.map((d) => d[TARGET])])];
const flowLinks = flowRows.map((d) => ({
  wave: waveLabels.indexOf(d[WAVE]),
  sourceCat: categories.indexOf(d[SOURCE]),
  targetCat: categories.indexOf(d[TARGET]),
  count: d[FLOW],
}));

// Node size per (wave, category): outgoing flow in the first wave, incoming flow after it.
const waveCategoryTotals = waveLabels.map((_, w) =>
  categories.map((_, c) =>
    d3.sum(flowLinks, (f) => (w === 0 ? (f.wave === 0 && f.sourceCat === c ? f.count : 0) : f.wave === w - 1 && f.targetCat === c ? f.count : 0))
  )
);
const respondentTotal = d3.sum(waveCategoryTotals[0]);
const lastTotals = waveCategoryTotals[waveCategoryTotals.length - 1];
const extremeShareStart = (waveCategoryTotals[0][0] + waveCategoryTotals[0][categories.length - 1]) / respondentTotal;
const extremeShareEnd = (lastTotals[0] + lastTotals[categories.length - 1]) / d3.sum(lastTotals);

// --- Layout -------------------------------------------------------------------
const margin = { top: 210, right: 170, bottom: 90, left: 170 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const nodeWidth = 28;
const catPad = Math.min(14, (ih * 0.1) / Math.max(1, categories.length - 1)); // gaps stay a small share of the height with many categories
const columnGap = (iw - nodeWidth) / (waveLabels.length - 1);
const yScale = (ih - catPad * (categories.length - 1)) / respondentTotal;

// Ordered Likert levels: steps of one diverging ramp, brand green on the agree pole,
// the theme's grey midpoint on Neutral, matte red on the disagree pole.
const mid = (categories.length - 1) / 2;
const color = d3
  .scaleLinear()
  .domain([0, mid, categories.length - 1])
  .range([t.palette[0], t.divMarks[1][1], t.palette[4]]);
// Label ink with the better contrast on a fill: page-light or page-dark.
const luminance = (c) => {
  const { r, g, b } = d3.rgb(c);
  const [lr, lg, lb] = [r, g, b].map((v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lr + 0.7152 * lg + 0.0722 * lb;
};
const contrast = (a, b) => (Math.max(luminance(a), luminance(b)) + 0.05) / (Math.min(luminance(a), luminance(b)) + 0.05);
const LABEL_LIGHT = "#FAF8F1";
const LABEL_DARK = "#1A1A17";
const inkOn = (fill) => (contrast(fill, LABEL_LIGHT) >= contrast(fill, LABEL_DARK) ? LABEL_LIGHT : LABEL_DARK);
const categoryAbbrev = categories.map((name) => name.split(" ").map((w) => w[0]).join(""));
const isExtreme = (c) => c === 0 || c === categories.length - 1;

// Nodes: one block per (wave, category), stacked top-to-bottom in scale order.
const nodes = waveCategoryTotals.map((totals, w) => {
  const x0 = margin.left + w * columnGap;
  let y = margin.top;
  return totals.map((value, c) => {
    const nodeHeight = value * yScale;
    const node = { wave: w, cat: c, value, x0, x1: x0 + nodeWidth, y0: y, y1: y + nodeHeight };
    node.outOffset = node.y0;
    node.inOffset = node.y0;
    y += nodeHeight + catPad;
    return node;
  });
});

// Net direction of each category pair per wave: the larger of the two opposing flows.
const pairFlow = new Map(flowLinks.map((f) => [`${f.wave}:${f.sourceCat}>${f.targetCat}`, f.count]));
const isNetFlow = (f) => f.sourceCat !== f.targetCat && f.count >= (pairFlow.get(`${f.wave}:${f.targetCat}>${f.sourceCat}`) ?? 0);

// Stack flow ribbons within each node's span in the order they connect.
const ribbons = flowLinks.map((f) => {
  const sourceNode = nodes[f.wave][f.sourceCat];
  const targetNode = nodes[f.wave + 1][f.targetCat];
  const thickness = f.count * yScale;
  const sy0 = sourceNode.outOffset;
  const sy1 = sy0 + thickness;
  const ty0 = targetNode.inOffset;
  const ty1 = ty0 + thickness;
  sourceNode.outOffset = sy1;
  targetNode.inOffset = ty1;
  return { ...f, x0: sourceNode.x1, x1: targetNode.x0, sy0, sy1, ty0, ty1 };
});

const ribbonPath = (d) => {
  const xm = (d.x0 + d.x1) / 2;
  return `M${d.x0},${d.sy0}C${xm},${d.sy0} ${xm},${d.ty0} ${d.x1},${d.ty0}L${d.x1},${d.ty1}C${xm},${d.ty1} ${xm},${d.sy1} ${d.x0},${d.sy1}Z`;
};

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Title ----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("alluvial-opinion-flow · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 84)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`Survey statement: “${STATEMENT}” · agreement of ${Math.round(respondentTotal)} respondents, quarterly panel`);

// --- Polarization callout (net-flow annotation) --------------------------------
const calloutW = 420;
const calloutX = width - margin.right - calloutW;
svg
  .append("rect")
  .attr("x", calloutX)
  .attr("y", 106)
  .attr("width", calloutW)
  .attr("height", 54)
  .attr("rx", 6)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid);
svg
  .append("text")
  .attr("x", calloutX + 16)
  .attr("y", 128)
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text("Polarization trend");
svg
  .append("text")
  .attr("x", calloutX + 16)
  .attr("y", 148)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(
    `${categories[0]} + ${categories[categories.length - 1]}: ${Math.round(extremeShareStart * 100)}% → ${Math.round(extremeShareEnd * 100)}% of respondents`
  );

// --- Wave column headers -----------------------------------------------------
svg
  .selectAll(".wave-header")
  .data(nodes.map((col, w) => ({ x: col[0].x0 + nodeWidth / 2, label: waveLabels[w] })))
  .join("text")
  .attr("class", "wave-header")
  .attr("x", (d) => d.x)
  .attr("y", margin.top - 30)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => d.label);

// --- Ribbons (flows) ----------------------------------------------------------
// Draw "changed category" ribbons first so the higher-opacity "stable" ribbons
// layer on top, cutting down the crossing clutter around the Neutral band.
const sortedRibbons = ribbons
  .slice()
  .sort((a, b) => (a.sourceCat === a.targetCat ? 1 : 0) - (b.sourceCat === b.targetCat ? 1 : 0));

const STABLE_OPACITY = 0.6;
const NET_OPACITY = 0.4;
const COUNTER_OPACITY = 0.13;
svg
  .selectAll(".ribbon")
  .data(sortedRibbons)
  .join("path")
  .attr("class", "ribbon")
  .attr("d", ribbonPath)
  .attr("fill", (d) => color(d.sourceCat))
  .attr("fill-opacity", (d) => (d.sourceCat === d.targetCat ? STABLE_OPACITY : isNetFlow(d) ? NET_OPACITY : COUNTER_OPACITY))
  .attr("stroke", (d) => (d.sourceCat === d.targetCat && isExtreme(d.sourceCat) ? color(d.sourceCat) : "none"))
  .attr("stroke-width", (d) => (d.sourceCat === d.targetCat && isExtreme(d.sourceCat) ? 1.5 : 0))
  .attr("stroke-opacity", 0.9);

// --- Nodes ----------------------------------------------------------------
const nodeFlat = nodes.flat();
svg
  .selectAll(".node")
  .data(nodeFlat)
  .join("rect")
  .attr("class", "node")
  .attr("x", (d) => d.x0)
  .attr("width", nodeWidth)
  .attr("y", (d) => d.y0)
  .attr("height", (d) => d.y1 - d.y0)
  .attr("fill", (d) => color(d.cat))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// --- Node value labels (respondent counts) -------------------------------
svg
  .selectAll(".node-label")
  .data(nodeFlat.filter((d) => d.y1 - d.y0 >= 22))
  .join("text")
  .attr("class", "node-label")
  .attr("x", (d) => d.x0 + nodeWidth / 2)
  .attr("y", (d) => (d.y0 + d.y1) / 2 + 4)
  .attr("text-anchor", "middle")
  .attr("fill", (d) => inkOn(color(d.cat)))
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text((d) => Math.round(d.value));

// --- Category name labels (first and last wave only) -----------------------
const firstWave = nodes[0];
const lastWave = nodes[nodes.length - 1];
svg
  .selectAll(".label-first")
  .data(firstWave)
  .join("text")
  .attr("class", "label-first")
  .attr("x", (d) => d.x0 - 12)
  .attr("y", (d) => (d.y0 + d.y1) / 2 + 4)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => categories[d.cat]);
svg
  .selectAll(".label-last")
  .data(lastWave)
  .join("text")
  .attr("class", "label-last")
  .attr("x", (d) => d.x1 + 12)
  .attr("y", (d) => (d.y0 + d.y1) / 2 + 4)
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => categories[d.cat]);

// --- Category abbreviation tags (interior waves) -----------------------------
// Q1/Q4 get full names beside the column; interior waves get a compact tag
// above each node so color + vertical position aren't the only identity signal.
const interiorNodes = nodes.slice(1, -1).flat();
svg
  .selectAll(".label-interior")
  .data(interiorNodes)
  .join("text")
  .attr("class", "label-interior")
  .attr("x", (d) => d.x0 + nodeWidth / 2)
  .attr("y", (d) => d.y0 - 6)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .style("font-weight", "600")
  .text((d) => categoryAbbrev[d.cat]);

// --- Stability legend (opacity encoding) --------------------------------------
const legendY = height - 34;
const legendItems = [
  { label: "Stable (same category)", opacity: STABLE_OPACITY },
  { label: "Changed: net direction", opacity: NET_OPACITY },
  { label: "Changed: opposite direction", opacity: COUNTER_OPACITY },
];
const legend = svg
  .selectAll(".legend-item")
  .data(legendItems)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (_, i) => `translate(${width / 2 - 340 + i * 250},${legendY})`);
legend
  .append("rect")
  .attr("width", 28)
  .attr("height", 16)
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", (d) => d.opacity);
legend
  .append("text")
  .attr("x", 36)
  .attr("y", 13)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text((d) => d.label);
