// anyplot.ai
// alluvial-opinion-flow: Opinion Flow Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape

// The core Highcharts bundle has no sankey module, so the diagram is carried by
// stacked core `area` series: each opinion block is a flat band and each flow
// a band whose lower edge eases from the source block to the target block.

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

// Ordered satisfaction levels: steps of the marks ramp, brand green at the
// good pole, the grey midpoint in the middle, matte red at the bad pole.
const rampStops = [t.palette[0], t.divMarks[1][1], t.palette[4]];
const colors = categoryNames.map((_, i) => {
  const pos = nCat > 1 ? (i / (nCat - 1)) * (rampStops.length - 1) : 0;
  const k = Math.min(Math.floor(pos), rampStops.length - 2);
  return Highcharts.color(rampStops[k]).tweenTo(Highcharts.color(rampStops[k + 1]), pos - k);
});

// matrices[w][i][j] = respondents moving from category i (wave w) to j (wave w+1)
const matrices = waveLabels.slice(0, -1).map((label) => {
  const matrix = categoryNames.map(() => categoryNames.map(() => 0));
  data
    .filter((d) => d[WAVE] === label)
    .forEach((d) => {
      matrix[categoryNames.indexOf(d[SOURCE])][categoryNames.indexOf(d[TARGET])] += d[FLOW] ?? 0;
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

// Layout in data units: x counts waves (a block is nodeWidth wide), y counts
// respondents from the bottom, with a small gap between blocks of a column.
const nodeWidth = 0.16;
const nodeGap = respondents * 0.03;
const totalHeight = respondents + nodeGap * (nCat - 1);
const marginTop = 150;
const marginBottom = 80;
const pxPerUnit = (size.height - marginTop - marginBottom) / totalHeight;

// nodes[wave][category] = { top, bottom, total } measured from the top
const nodes = waveTotals.map((totals) => {
  let cursor = 0;
  return totals.map((total) => {
    const node = { top: cursor, bottom: cursor + total, total };
    cursor += total + nodeGap;
    return node;
  });
});

// Slices of a block, one per partner category, in partner order
function subdivide(node, valuesInOrder) {
  let cursor = node.top;
  return valuesInOrder.map((v) => {
    const seg = { top: cursor, bottom: cursor + v };
    cursor += v;
    return seg;
  });
}

const ribbonSteps = 24;
const ease = (s) => s * s * (3 - 2 * s);
const series = [];

// Flows: a transparent base series lifts each ribbon to its lower edge; the
// ribbon series on top of it has the flow count as its thickness.
for (let w = 0; w < nWaves - 1; w++) {
  const matrix = matrices[w];
  const sourceSegs = nodes[w].map((node, i) => subdivide(node, matrix[i]));
  const targetSegs = nodes[w + 1].map((node, j) =>
    subdivide(
      node,
      matrix.map((row) => row[j]),
    ),
  );
  for (let i = 0; i < nCat; i++) {
    for (let j = 0; j < nCat; j++) {
      const count = matrix[i][j];
      if (count <= 0) continue;
      const from = totalHeight - sourceSegs[i][j].bottom;
      const to = totalHeight - targetSegs[j][i].bottom;
      const xs = Array.from({ length: ribbonSteps + 1 }, (_, k) => w + nodeWidth + ((1 - nodeWidth) * k) / ribbonSteps);
      const stable = i === j;
      const dominant = matrix[i][j] > matrix[j][i];
      series.push(
        {
          type: "area",
          stack: `flow-${w}-${i}-${j}`,
          data: xs.map((x, k) => [x, from + (to - from) * ease(k / ribbonSteps)]),
          fillOpacity: 0,
          lineWidth: 0,
          enableMouseTracking: false,
          showInLegend: false,
          zIndex: 1,
        },
        {
          type: "area",
          stack: `flow-${w}-${i}-${j}`,
          name: `${categoryNames[i]} → ${categoryNames[j]} (${waveLabels[w]} → ${waveLabels[w + 1]}): ${count.toLocaleString("en-US")} respondents`,
          data: xs.map((x) => [x, count]),
          color: colors[i],
          // Stable flows strongest, then the dominant direction of each
          // category pair (the net flow), then the counter-flow.
          fillOpacity: stable ? 0.72 : dominant ? 0.5 : 0.2,
          lineWidth: stable ? 0.5 : dominant ? 1.6 : 0.5,
          showInLegend: false,
          zIndex: 1,
        },
      );
    }
  }
}

// Blocks: one base + one band per category and wave, labelled with the count
nodes.forEach((waveNodes, w) => {
  waveNodes.forEach((node, c) => {
    const height = node.bottom - node.top;
    const xs = [w, w + nodeWidth / 2, w + nodeWidth];
    const base = totalHeight - node.bottom;
    series.push(
      {
        type: "area",
        stack: `node-${w}-${c}`,
        data: xs.map((x) => [x, base]),
        fillOpacity: 0,
        lineWidth: 0,
        enableMouseTracking: false,
        showInLegend: false,
        zIndex: 2,
      },
      {
        type: "area",
        stack: `node-${w}-${c}`,
        name: categoryNames[c],
        color: colors[c],
        fillOpacity: 1,
        lineWidth: 0,
        legendSymbol: "rectangle",
        showInLegend: w === 0,
        zIndex: 2,
        tooltip: { pointFormat: `${categoryNames[c]}, ${waveLabels[w]}: <b>${node.total.toLocaleString("en-US")}</b> respondents` },
        data: xs.map((x, k) => ({
          x,
          y: height,
          name: `n = ${node.total.toLocaleString("en-US")}`,
          dataLabels:
            k === 1 && height * pxPerUnit >= 28
              ? { enabled: true, y: (height * pxPerUnit) / 2 + 5 }
              : { enabled: false },
        })),
      },
    );
  });
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop,
    marginBottom,
    marginLeft: 40,
    marginRight: 40,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "alluvial-opinion-flow · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text:
      `Quarterly product-satisfaction survey · n = ${respondents.toLocaleString("en-US")} respondents per wave` +
      `<br><i style="font-size:15px;font-weight:600;color:${t.ink}">Net drift ${waveLabels[0]} → ${waveLabels[nWaves - 1]}: ` +
      `extremes ${signed(extremesPct)}pp · ${categoryNames[mid]} ${signed(midPct)}pp · ` +
      `the stronger direction of each category pair is outlined</i>`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: {
    min: 0,
    max: nWaves - 1 + nodeWidth,
    startOnTick: false,
    endOnTick: false,
    opposite: true,
    lineWidth: 0,
    tickLength: 0,
    tickPositions: waveLabels.map((_, w) => w + nodeWidth / 2),
    labels: {
      formatter() {
        return waveLabels[Math.round(this.value - nodeWidth / 2)];
      },
      style: { color: t.ink, fontSize: "17px", fontWeight: "600" },
    },
  },
  yAxis: {
    min: 0,
    max: totalHeight,
    startOnTick: false,
    endOnTick: false,
    reversedStacks: false,
    visible: false,
  },
  legend: { itemStyle: { color: t.inkSoft, fontSize: "14px" }, itemHoverStyle: { color: t.ink } },
  tooltip: { formatter() { return this.point.series.options.tooltip?.pointFormat ?? this.series.name; } },
  plotOptions: {
    series: {
      animation: false,
      stacking: "normal",
      marker: { enabled: false },
      states: { inactive: { enabled: false } },
      dataLabels: {
        format: "{point.name}",
        align: "center",
        verticalAlign: "top",
        crop: false,
        overflow: "allow",
        style: { color: "contrast", fontSize: "15px", fontWeight: "600", textOutline: "none" },
      },
    },
  },
  series,
});
