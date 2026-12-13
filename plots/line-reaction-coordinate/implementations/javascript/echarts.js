// anyplot.ai
// line-reaction-coordinate: Reaction Coordinate Energy Diagram
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COORD = "Reaction coordinate (arbitrary units)"; // role: reaction_coordinate
const ENERGY = "Potential energy (kJ/mol)"; // role: energy

// Data: single-step exothermic reaction, reactants 50 -> transition state ~120 -> products 20 kJ/mol
const N = 300;
const data = Array.from({ length: N }, (_, i) => {
  const x = i / (N - 1);
  const sig = 1 / (1 + Math.exp(-15 * (x - 0.55)));
  const baseline = 50 * (1 - sig) + 20 * sig;
  const bump = 80 * Math.exp(-(((x - 0.5) / 0.13) ** 2));
  return { [COORD]: x, [ENERGY]: baseline + bump };
});

// Plot: reads only data and the constants above
const energies = data.map((d) => d[ENERGY]);
const eReact = Math.round(energies[0]);
const eProd = Math.round(energies[energies.length - 1]);
const ePeak = Math.max(...energies);
const dH = eProd - eReact;
const dHText = `ΔH = ${dH < 0 ? "−" : "+"}${Math.abs(dH)} kJ/mol`;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-reaction-coordinate · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "500" },
  },
  grid: { left: 120, right: 80, top: 88, bottom: 80 },
  xAxis: {
    type: "value",
    name: COORD,
    nameLocation: "middle",
    nameGap: 38,
    nameTextStyle: { color: t.inkSoft, fontSize: 15 },
    min: 0,
    max: 1,
    axisLabel: { show: false },
    axisTick: { show: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: ENERGY,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.inkSoft, fontSize: 15 },
    min: 0,
    max: Math.ceil((ePeak * 7) / 60) * 10,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  series: [
    {
      type: "line",
      data: data.map((d) => [d[COORD], d[ENERGY]]),
      smooth: false,
      symbol: "none",
      lineStyle: { color: t.palette[0], width: 4 },
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        label: { show: false },
        data: [
          [
            { coord: [0.0, eReact], lineStyle: { type: "dashed", color: t.inkSoft, width: 1.5, opacity: 0.7 } },
            { coord: [0.30, eReact] },
          ],
          [
            { coord: [0.68, eProd], lineStyle: { type: "dashed", color: t.inkSoft, width: 1.5, opacity: 0.7 } },
            { coord: [1.0, eProd] },
          ],
        ],
      },
    },
  ],
});

// Pixel positions for annotation elements (CSS px on the 1600×900 mount)
const toP = (xy) => chart.convertToPixel({ gridIndex: 0 }, xy);

const [, yTs]    = toP([0, ePeak]);
const [, yReact] = toP([0, eReact]);
const [, yProd]  = toP([0, eProd]);
const [eaX]      = toP([0.28, 0]);
const [dhX]      = toP([0.80, 0]);
const [tsX]      = toP([0.50, 0]);
const [rX]       = toP([0.12, 0]);
const [pX]       = toP([0.88, 0]);

const AH = 9;  // arrowhead height in CSS px

chart.setOption({
  graphic: {
    elements: [
      // --- Species labels ---
      {
        type: "text",
        x: rX,
        y: yReact - 36,
        style: { text: "Reactants", fill: t.ink, fontSize: 15, fontWeight: "bold", align: "center" },
      },
      {
        type: "text",
        x: tsX,
        y: yTs - 44,
        style: { text: "Transition State", fill: t.ink, fontSize: 15, fontWeight: "bold", align: "center" },
      },
      {
        type: "text",
        x: pX,
        y: yProd - 36,
        style: { text: "Products", fill: t.ink, fontSize: 15, fontWeight: "bold", align: "center" },
      },

      // --- Eₐ double-headed arrow (reactant level → TS peak) ---
      {
        type: "line",
        shape: { x1: eaX, y1: yReact, x2: eaX, y2: yTs },
        style: { stroke: t.inkSoft, lineWidth: 1.5 },
      },
      // top arrowhead pointing up (toward TS)
      {
        type: "polygon",
        shape: { points: [[eaX, yTs], [eaX - 5, yTs + AH], [eaX + 5, yTs + AH]] },
        style: { fill: t.inkSoft },
      },
      // bottom arrowhead pointing down (toward reactants)
      {
        type: "polygon",
        shape: { points: [[eaX, yReact], [eaX - 5, yReact - AH], [eaX + 5, yReact - AH]] },
        style: { fill: t.inkSoft },
      },
      {
        type: "text",
        x: eaX + 10,
        y: (yReact + yTs) / 2 - 10,
        style: { text: "Eₐ", fill: t.inkSoft, fontSize: 15 },
      },

      // --- ΔH double-headed arrow (product level → reactant level) ---
      {
        type: "line",
        shape: { x1: dhX, y1: yProd, x2: dhX, y2: yReact },
        style: { stroke: t.inkSoft, lineWidth: 1.5 },
      },
      // top arrowhead pointing up (toward reactant level)
      {
        type: "polygon",
        shape: { points: [[dhX, yReact], [dhX - 5, yReact + AH], [dhX + 5, yReact + AH]] },
        style: { fill: t.inkSoft },
      },
      // bottom arrowhead pointing down (toward product level)
      {
        type: "polygon",
        shape: { points: [[dhX, yProd], [dhX - 5, yProd - AH], [dhX + 5, yProd - AH]] },
        style: { fill: t.inkSoft },
      },
      {
        type: "text",
        x: dhX + 10,
        y: (yProd + yReact) / 2 - 10,
        style: { text: dHText, fill: t.inkSoft, fontSize: 14 },
      },
    ],
  },
});
