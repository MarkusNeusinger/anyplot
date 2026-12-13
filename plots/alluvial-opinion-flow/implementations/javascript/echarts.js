// anyplot.ai
// alluvial-opinion-flow: Opinion Flow Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Likert levels are ordered categories: five steps of the Imprint diverging
// marks ramp (red pole, grey midpoint) with the brand green as the agree pole.
const LIKERT_STOPS = [t.divMarks[0], t.divMarks[1], [1, t.palette[0]]];
const rampAt = (stops, v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (v - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Columns: set these to your data's column names
const WAVE = "Wave transition"; // role: wave
const SOURCE = "Source category"; // role: source_category
const TARGET = "Target category"; // role: target_category
const COUNT = "Respondents"; // role: flow_count

// Data: quarterly four-day-work-week survey, 1000 respondents. One record per
// wave-to-wave transition; every row sums to the source category's total.
const waveNames = ["Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024"];
const categoryNames = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"];
const transitions = [
  [
    [150, 22, 5, 2, 1],
    [18, 190, 40, 9, 3],
    [6, 50, 130, 44, 10],
    [1, 10, 35, 130, 24],
    [0, 3, 12, 25, 80],
  ],
  [
    [145, 22, 5, 2, 1],
    [20, 200, 40, 11, 4],
    [6, 48, 110, 48, 10],
    [1, 11, 35, 135, 28],
    [0, 3, 10, 25, 80],
  ],
  [
    [150, 16, 4, 1, 1],
    [22, 210, 38, 10, 4],
    [6, 42, 95, 47, 10],
    [1, 10, 32, 150, 28],
    [0, 3, 8, 22, 90],
  ],
];
const data = transitions.flatMap((matrix, gap) =>
  matrix.flatMap((row, s) =>
    row
      .map((count, g) => ({
        [WAVE]: waveNames[gap] + " → " + waveNames[gap + 1],
        [SOURCE]: categoryNames[s],
        [TARGET]: categoryNames[g],
        [COUNT]: count,
      }))
      .filter((d) => d[COUNT] > 0),
  ),
);

// Plot: reads only data and the constants above
// The first category is the agree pole (ramp end 1), the last the disagree pole.
const categoryKeys = [...new Set(data.map((d) => d[SOURCE]))];
const CATEGORIES = categoryKeys.map((key, i) => ({
  key,
  color: rampAt(LIKERT_STOPS, categoryKeys.length > 1 ? 1 - i / (categoryKeys.length - 1) : 1),
}));
const catIndex = (key) => CATEGORIES.findIndex((c) => c.key === key);
// A wave value reads "<from> → <to>"; the waves are the chain of those pairs.
const fromWave = (d) => String(d[WAVE]).split(" → ")[0];
const toWave = (d) => String(d[WAVE]).split(" → ").pop();
const WAVES = [...new Set(data.map(fromWave))];
const lastTo = toWave(data[data.length - 1]);
WAVES.push(lastTo !== WAVES[WAVES.length - 1] ? lastTo : WAVES[WAVES.length - 1] + " (next)");

// Node "name" is the sankey's unique key (referenced by links), so it embeds
// the wave to stay unique; the visible label is rendered via a formatter
// that shows only the category and its respondent total.
const nodeName = (wave, categoryIndex) => wave + "|" + categoryIndex;

// Category totals per wave: first wave from outgoing flows, later ones from
// incoming flows.
const totals = WAVES.map((wave, w) =>
  CATEGORIES.map((cat) =>
    data
      .filter((d) => (w === 0 ? fromWave(d) === wave && d[SOURCE] === cat.key : WAVES[WAVES.indexOf(fromWave(d)) + 1] === wave && d[TARGET] === cat.key))
      .reduce((sum, d) => sum + d[COUNT], 0),
  ),
);

// Net polarization callout: how the neutral middle and the disagree side
// moved from the first wave to the last, computed from the same totals
// driving the diagram.
const firstTotals = totals[0];
const lastTotals = totals[totals.length - 1];
const pctChange = (from, to) => Math.round(((to - from) / from) * 100);
const neutralPct = pctChange(firstTotals[2], lastTotals[2]);
const disagreeSidePct = pctChange(
  firstTotals[3] + firstTotals[4],
  lastTotals[3] + lastTotals[4],
);
const polarizationCallout =
  `Polarization trend: Neutral ${neutralPct}%, ` +
  `Disagree + Strongly Disagree ${disagreeSidePct >= 0 ? "+" : ""}${disagreeSidePct}% (${WAVES[0].split(" ")[0]} → ${WAVES[WAVES.length - 1].split(" ")[0]})`;

const nodes = [];
WAVES.forEach((wave, w) => {
  CATEGORIES.forEach((cat, c) => {
    nodes.push({
      name: nodeName(wave, c),
      category: cat.key,
      total: totals[w][c],
      itemStyle: { color: cat.color, borderColor: t.pageBg, borderWidth: 1 },
      label: {
        position: w === WAVES.length - 1 ? "left" : "right",
        formatter: (params) =>
          params.data.category + "\n" + params.data.total.toLocaleString(),
      },
    });
  });
});

// Net flow of a category pair within one wave transition: the dominant
// direction is drawn stronger than its counter-flow.
const flowOf = (wave, from, to) =>
  data.filter((d) => d[WAVE] === wave && d[SOURCE] === from && d[TARGET] === to).reduce((s, d) => s + d[COUNT], 0);
const links = data.map((d) => {
  const stable = d[SOURCE] === d[TARGET];
  const dominant = flowOf(d[WAVE], d[SOURCE], d[TARGET]) >= flowOf(d[WAVE], d[TARGET], d[SOURCE]);
  return {
    source: nodeName(fromWave(d), catIndex(d[SOURCE])),
    target: nodeName(WAVES[WAVES.indexOf(fromWave(d)) + 1], catIndex(d[TARGET])),
    value: d[COUNT],
    lineStyle: {
      color: CATEGORIES[catIndex(d[SOURCE])].color,
      opacity: stable ? 0.55 : dominant ? 0.3 : 0.06,
      curveness: 0.42,
    },
  };
});

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Column headers (waves), placed above the sankey columns -------------
const SANKEY_MARGIN = 70;
const NODE_WIDTH = 22;
const columnStep = (window.ANYPLOT_SIZE.width - 2 * SANKEY_MARGIN - NODE_WIDTH) / (WAVES.length - 1);
const graphicHeaders = WAVES.map((wave, i) => ({
  type: "text",
  x: SANKEY_MARGIN + NODE_WIDTH / 2 + i * columnStep,
  y: 106,
  style: {
    x: 0,
    y: 0,
    text: wave,
    fill: t.ink,
    fontSize: 18,
    fontWeight: 600,
    textAlign: "center",
  },
}));

// Explicit callout (spec asks to "highlight net flows … to reveal
// polarization trends") so the shrinking-middle / growing-disagreement
// story reads without comparing node totals by eye.
const polarizationAnnotation = {
  type: "text",
  left: "center",
  top: 62,
  style: {
    text: polarizationCallout,
    fill: t.inkSoft,
    fontSize: 15,
    fontWeight: 600,
    align: "center",
  },
};

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Support for a Four-Day Work Week · alluvial-opinion-flow · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  graphic: { elements: [polarizationAnnotation, ...graphicHeaders] },
  series: [
    {
      type: "sankey",
      nodes,
      links,
      top: 140,
      bottom: 50,
      left: SANKEY_MARGIN,
      right: SANKEY_MARGIN,
      nodeWidth: NODE_WIDTH,
      nodeGap: 16,
      nodeAlign: "justify",
      layoutIterations: 0,
      emphasis: { focus: "adjacency" },
      label: {
        color: t.inkSoft,
        fontSize: 15,
        lineHeight: 18,
      },
      lineStyle: { curveness: 0.42 },
    },
  ],
});
