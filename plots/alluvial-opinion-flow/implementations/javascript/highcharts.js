// anyplot.ai
// alluvial-opinion-flow: Opinion Flow Diagram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

//# anyplot-orientation: landscape

// The core Highcharts bundle has no sankey/alluvial module vendored (see
// prompts/library/highcharts.md — only modules/* are excluded, chart.renderer
// is core). Nodes and flow ribbons below are drawn natively with the SVG
// renderer, the same low-level API Highcharts itself uses for its module
// series types.

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const WAVE = "Wave"; // role: wave
const NEXT_WAVE = "Next wave"; // role: extra
const SOURCE = "Opinion in wave"; // role: source_category
const TARGET = "Opinion in next wave"; // role: target_category
const FLOW = "Respondents"; // role: flow_count

// Data: quarterly product-satisfaction survey, 1,000 respondents, one row per
// transition between two neighboring waves. Replace this block with your own
// records. Deterministic, no fetch, no RNG: a Gaussian kernel keeps most
// respondents near their previous category (the stable mass), with a drift
// toward the two extremes that grows each wave.
const data = (() => {
  const rows = [];
  const waves = ["Q1 2026", "Q2 2026", "Q3 2026", "Q4 2026"];
  const categories = ["Very Satisfied", "Satisfied", "Neutral", "Dissatisfied", "Very Dissatisfied"];
  let totals = [120, 230, 340, 220, 90];
  for (let w = 0; w < waves.length - 1; w++) {
    const sigma = 1.0 + w * 0.2;
    const nextTotals = new Array(categories.length).fill(0);
    categories.forEach((source, i) => {
      const weights = categories.map((_, j) => {
        const wt = Math.exp(-((j - i) ** 2) / (2 * sigma * sigma));
        return j !== i && (j === 0 || j === categories.length - 1) ? wt * (1 + w * 0.35) : wt;
      });
      const weightSum = weights.reduce((a, b) => a + b, 0);
      const counts = weights.map((wt) => Math.round((wt / weightSum) * totals[i]));
      counts[i] = Math.max(0, counts[i] + totals[i] - counts.reduce((a, b) => a + b, 0));
      counts.forEach((count, j) => {
        nextTotals[j] += count;
        if (count > 0) {
          rows.push({
            [WAVE]: waves[w],
            [NEXT_WAVE]: waves[w + 1],
            [SOURCE]: source,
            [TARGET]: categories[j],
            [FLOW]: count,
          });
        }
      });
    });
    totals = nextTotals;
  }
  return rows;
})();

// Plot: reads only data and the constants above
const waveLabels = [...new Set(data.map((d) => d[WAVE]))];
waveLabels.push(data[data.length - 1][NEXT_WAVE]);
const categoryNames = [...new Set(data.map((d) => d[SOURCE]))];
const nWaves = waveLabels.length;
const nCat = categoryNames.length;
// Each category keeps one Imprint color across waves: the first and last take
// the semantic green/red pair, the middle ones the next canonical slots.
const colors = categoryNames.map((_, i) => t.palette[i % t.palette.length]);

// matrices[w][i][j] = respondents moving from category i (wave w) to j (wave w+1)
const matrices = waveLabels.slice(0, -1).map((label) => {
  const matrix = categoryNames.map(() => categoryNames.map(() => 0));
  data
    .filter((d) => d[WAVE] === label)
    .forEach((d) => {
      matrix[categoryNames.indexOf(d[SOURCE])][categoryNames.indexOf(d[TARGET])] += d[FLOW];
    });
  return matrix;
});
const waveTotals = waveLabels.map((_, w) =>
  categoryNames.map((_c, c) =>
    w < nWaves - 1
      ? matrices[w][c].reduce((a, b) => a + b, 0)
      : matrices[w - 1].reduce((sum, row) => sum + row[c], 0),
  ),
);
const respondents = waveTotals[0].reduce((a, b) => a + b, 0);

// Net-flow summary (first -> last wave): percentage points shifted into the
// two extreme categories versus into the middle one.
const firstWave = waveTotals[0];
const lastWave = waveTotals[nWaves - 1];
const mid = Math.floor(nCat / 2);
const extremesPct = Math.round(
  ((lastWave[0] + lastWave[nCat - 1] - (firstWave[0] + firstWave[nCat - 1])) / respondents) * 100,
);
const midPct = Math.round(((lastWave[mid] - firstWave[mid]) / respondents) * 100);
const signed = (v) => `${v > 0 ? "+" : ""}${v}`;

// Layout
const marginX = 140;
const plotTop = 190;
const plotBottom = size.height - 110;
const nodeWidth = 100;
const nodeGap = 10;
const usableHeight = plotBottom - plotTop - nodeGap * (nCat - 1);
const pxPerRespondent = usableHeight / respondents;
const colX = (w) => marginX + (w * (size.width - 2 * marginX)) / (nWaves - 1);

// nodes[wave][category] = { y0, y1, total }
const nodes = waveTotals.map((totals) => {
  let cursor = plotTop;
  return totals.map((total) => {
    const h = total * pxPerRespondent;
    const node = { y0: cursor, y1: cursor + h, total };
    cursor += h + nodeGap;
    return node;
  });
});

function subdivide(node, valuesInOrder) {
  const total = valuesInOrder.reduce((a, b) => a + b, 0);
  const height = node.y1 - node.y0;
  let cursor = node.y0;
  return valuesInOrder.map((v) => {
    const h = total > 0 ? (v / total) * height : 0;
    const seg = { y0: cursor, y1: cursor + h };
    cursor += h;
    return seg;
  });
}

function luminance(hex) {
  const [r, g, b] = hex
    .replace("#", "")
    .match(/.{2}/g)
    .map((c) => parseInt(c, 16) / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function contrastText(hex) {
  return luminance(hex) > 0.45 ? "#1A1A17" : "#F0EFE8";
}

// Chart (empty series — axes hidden, everything drawn via the renderer)
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "alluvial-opinion-flow · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Quarterly product-satisfaction survey · n = ${respondents.toLocaleString("en-US")} respondents per wave`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Net-flow callout (explicit polarization-trend highlight)
chart.renderer
  .text(
    `Net drift ${waveLabels[0]} → ${waveLabels[nWaves - 1]}: extremes ${signed(extremesPct)}pp · ${categoryNames[mid]} ${signed(midPct)}pp`,
    size.width / 2,
    plotTop - 62,
  )
  .attr({ align: "center" })
  .css({ color: t.ink, fontSize: "13px", fontWeight: "600", fontStyle: "italic" })
  .add();

// Column headers
waveLabels.forEach((label, w) => {
  chart.renderer
    .text(label, colX(w) + nodeWidth / 2, plotTop - 35)
    .attr({ align: "center" })
    .css({ color: t.ink, fontSize: "17px", fontWeight: "600" })
    .add();
});

// Flow ribbons (drawn first so node blocks sit on top)
for (let w = 0; w < nWaves - 1; w++) {
  const matrix = matrices[w];
  const sourceSegs = nodes[w].map((node, i) => subdivide(node, matrix[i]));
  const targetSegs = nodes[w + 1].map((node, j) =>
    subdivide(
      node,
      matrix.map((row) => row[j]),
    ),
  );

  const x0 = colX(w) + nodeWidth;
  const x1 = colX(w + 1);
  const xMid = (x0 + x1) / 2;

  for (let i = 0; i < nCat; i++) {
    for (let j = 0; j < nCat; j++) {
      if (matrix[i][j] <= 0) continue;
      const s = sourceSegs[i][j];
      const d = targetSegs[j][i];
      const stable = i === j;
      const path = [
        "M", x0, s.y0,
        "C", xMid, s.y0, xMid, d.y0, x1, d.y0,
        "L", x1, d.y1,
        "C", xMid, d.y1, xMid, s.y1, x0, s.y1,
        "Z",
      ];
      chart.renderer
        .path(path)
        .attr({
          fill: colors[i],
          opacity: stable ? 0.6 : 0.42,
          stroke: colors[i],
          "stroke-width": 0.5,
          "stroke-opacity": stable ? 0.6 : 0.55,
        })
        .add();
    }
  }
}

// Nodes + respondent-count labels
nodes.forEach((waveNodes, w) => {
  const x = colX(w);
  waveNodes.forEach((node, c) => {
    chart.renderer
      .rect(x, node.y0, nodeWidth, node.y1 - node.y0, 2)
      .attr({ fill: colors[c], opacity: 0.95 })
      .add();

    if (node.y1 - node.y0 >= 28) {
      chart.renderer
        .text(`n = ${node.total.toLocaleString("en-US")}`, x + nodeWidth / 2, (node.y0 + node.y1) / 2 + 5)
        .attr({ align: "center" })
        .css({ color: contrastText(colors[c]), fontSize: "15px", fontWeight: "600" })
        .add();
    }
  });
});

// Category legend (measured and centered under the plot)
const legendY = size.height - 50;
const swatchSize = 16;
const swatchTextGap = 8;
const itemGap = 28;
const legendEntries = categoryNames.map((name, idx) => {
  const label = chart.renderer.text(name, 0, legendY).css({ color: t.inkSoft, fontSize: "14px" }).add();
  return { idx, label, width: label.getBBox().width };
});
const legendWidth =
  legendEntries.reduce((sum, e) => sum + swatchSize + swatchTextGap + e.width, 0) + itemGap * (legendEntries.length - 1);
let cursorX = (size.width - legendWidth) / 2;
legendEntries.forEach((e) => {
  chart.renderer
    .rect(cursorX, legendY - swatchSize + 3, swatchSize, swatchSize, 3)
    .attr({ fill: colors[e.idx] })
    .add();
  e.label.attr({ x: cursorX + swatchSize + swatchTextGap, y: legendY });
  cursorX += swatchSize + swatchTextGap + e.width + itemGap;
});
