// anyplot.ai
// line-reaction-coordinate: Reaction Coordinate Energy Diagram
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COORD = "Reaction Coordinate";  // role: reaction_coordinate
const ENERGY = "Potential Energy (kJ/mol)";  // role: energy

// Data: replace this block with your own records, one object per row
// Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol
const data = Array.from({ length: 201 }, (_, i) => {
  const x = i / 200;
  const edge = Math.exp(-0.5 * Math.pow(0.5 / 0.15, 2));
  const bump = (Math.exp(-0.5 * Math.pow((x - 0.5) / 0.15, 2)) - edge) / (1 - edge);
  return { [COORD]: x, [ENERGY]: Math.round((50 - 30 * x + 85 * bump) * 1000) / 1000 };
});

// Plot: reads only data and the constants above
const xs = data.map((d) => d[COORD]);
const ys = data.map((d) => d[ENERGY]).filter((v) => v != null);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const span = xMax - xMin;
const reactantE = data[0][ENERGY];
const productE = data[data.length - 1][ENERGY];
const peak = data.reduce((best, d) => (d[ENERGY] > best[ENERGY] ? d : best), data[0]);
const peakE = peak[ENERGY];
const eaValue = peakE - reactantE;
const dhValue = productE - reactantE;
const fmt = (v) => (v < 0 ? "−" : "") + Math.abs(Math.round(v));

// Arrow positions as fractions of the coordinate range
const EA_X = xMin + 0.34 * span;
const DH_X = xMin + 0.91 * span;

// Dashed horizontal reference lines at the reactant and product levels, reaching their arrows
const reactantRef = [{ x: xMin, y: reactantE }, { x: DH_X, y: reactantE }];
const productRef = [{ x: xMin + 0.72 * span, y: productE }, { x: xMax, y: productE }];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const bgPlugin = {
  id: "bg",
  beforeDraw(chart) {
    const { ctx, width, height } = chart;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, width, height);
    ctx.restore();
  },
};

function arrowHead(ctx, fromX, fromY, toX, toY, size) {
  const angle = Math.atan2(toY - fromY, toX - fromX);
  ctx.beginPath();
  ctx.moveTo(toX, toY);
  ctx.lineTo(toX - size * Math.cos(angle - Math.PI / 6), toY - size * Math.sin(angle - Math.PI / 6));
  ctx.lineTo(toX - size * Math.cos(angle + Math.PI / 6), toY - size * Math.sin(angle + Math.PI / 6));
  ctx.closePath();
  ctx.fill();
}

// State labels plus Ea and ΔH double-headed arrows, drawn on the chart's own scales
const annotPlugin = {
  id: "annot",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const xS = chart.scales.x;
    const yS = chart.scales.y;
    const px = (xv, yv) => ({ x: xS.getPixelForValue(xv), y: yS.getPixelForValue(yv) });

    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.strokeStyle = t.ink;

    ctx.font = "bold 18px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    const rPos = px(xMin + 0.06 * span, reactantE);
    ctx.fillText("Reactants", rPos.x, rPos.y - 14);
    const tsPos = px(peak[COORD], peakE);
    ctx.fillText("Transition State ‡", tsPos.x, tsPos.y - 14);
    const pPos = px(xMin + 0.82 * span, productE);
    ctx.textBaseline = "top";
    ctx.fillText("Products", pPos.x, pPos.y + 14);

    // Ea: reactant level to transition state peak
    const eaBot = px(EA_X, reactantE);
    const eaTop = px(EA_X, peakE);
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(eaBot.x, eaBot.y);
    ctx.lineTo(eaTop.x, eaTop.y);
    ctx.stroke();
    arrowHead(ctx, eaBot.x, eaBot.y, eaTop.x, eaTop.y, 9);
    arrowHead(ctx, eaTop.x, eaTop.y, eaBot.x, eaBot.y, 9);
    const eaMid = px(EA_X, reactantE + 0.85 * eaValue);
    ctx.font = "italic 18px sans-serif";
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.fillText(`Ea = ${fmt(eaValue)} kJ/mol`, eaMid.x - 10, eaMid.y);

    // ΔH: reactant level to product level
    const dhTop = px(DH_X, reactantE);
    const dhBot = px(DH_X, productE);
    ctx.beginPath();
    ctx.moveTo(dhTop.x, dhTop.y);
    ctx.lineTo(dhBot.x, dhBot.y);
    ctx.stroke();
    arrowHead(ctx, dhBot.x, dhBot.y, dhTop.x, dhTop.y, 9);
    arrowHead(ctx, dhTop.x, dhTop.y, dhBot.x, dhBot.y, 9);
    const dhMid = px(DH_X, (reactantE + productE) / 2);
    ctx.textAlign = "left";
    ctx.fillText(`ΔH = ${fmt(dhValue)} kJ/mol`, dhMid.x + 10, dhMid.y);

    ctx.restore();
  },
};

const refStyle = {
  borderColor: t.inkSoft,
  backgroundColor: "transparent",
  borderWidth: 1.5,
  borderDash: [10, 6],
  tension: 0,
  pointRadius: 0,
  pointHoverRadius: 0,
  fill: false,
};

new Chart(canvas, {
  type: "line",
  plugins: [bgPlugin, annotPlugin],
  data: {
    datasets: [
      {
        label: ENERGY,
        data: data.map((d) => ({ x: d[COORD], y: d[ENERGY] })),
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        borderWidth: 3,
        tension: 0.3,
        pointRadius: 0,
        pointHoverRadius: 0,
        fill: false,
      },
      { label: "Reactant level", data: reactantRef, ...refStyle },
      { label: "Product level", data: productRef, ...refStyle },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 20, right: 170, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "line-reaction-coordinate · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        title: { display: true, text: COORD, color: t.ink, font: { size: 18 }, padding: { top: 8 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 6 },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        min: 0,
        max: Math.ceil((Math.max(...ys) * 1.1) / 20) * 20,
        title: { display: true, text: ENERGY, color: t.ink, font: { size: 18 }, padding: { bottom: 8 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
});
