// anyplot.ai
// alluvial-basic: Basic Alluvial Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FROM_STEP = "Semester"; // role: time_point
const FROM_TIER = "Tier"; // role: category
const TO_TIER = "Next tier"; // role: value
const STUDENTS = "Students"; // role: flow

// Data: a cohort of 240 students tracked across four semesters as they move
// between performance tiers, one row per tier-to-tier transition. Moves are
// limited to adjacent tiers, and the flows out of one semester and into the
// next add up to the same tier sizes, so the population is conserved.
const data = [
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Honors", [TO_TIER]: "Honors", [STUDENTS]: 27 },
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Honors", [TO_TIER]: "Proficient", [STUDENTS]: 3 },
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Proficient", [TO_TIER]: "Honors", [STUDENTS]: 18 },
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Proficient", [TO_TIER]: "Proficient", [STUDENTS]: 38 },
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Proficient", [TO_TIER]: "Developing", [STUDENTS]: 4 },
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Developing", [TO_TIER]: "Proficient", [STUDENTS]: 29 },
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Developing", [TO_TIER]: "Developing", [STUDENTS]: 45 },
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Developing", [TO_TIER]: "Needs Support", [STUDENTS]: 6 },
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Needs Support", [TO_TIER]: "Developing", [STUDENTS]: 26 },
  { [FROM_STEP]: "Semester 1", [FROM_TIER]: "Needs Support", [TO_TIER]: "Needs Support", [STUDENTS]: 44 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Honors", [TO_TIER]: "Honors", [STUDENTS]: 43 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Honors", [TO_TIER]: "Proficient", [STUDENTS]: 2 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Proficient", [TO_TIER]: "Honors", [STUDENTS]: 22 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Proficient", [TO_TIER]: "Proficient", [STUDENTS]: 45 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Proficient", [TO_TIER]: "Developing", [STUDENTS]: 3 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Developing", [TO_TIER]: "Proficient", [STUDENTS]: 28 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Developing", [TO_TIER]: "Developing", [STUDENTS]: 42 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Developing", [TO_TIER]: "Needs Support", [STUDENTS]: 5 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Needs Support", [TO_TIER]: "Developing", [STUDENTS]: 20 },
  { [FROM_STEP]: "Semester 2", [FROM_TIER]: "Needs Support", [TO_TIER]: "Needs Support", [STUDENTS]: 30 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Honors", [TO_TIER]: "Honors", [STUDENTS]: 64 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Honors", [TO_TIER]: "Proficient", [STUDENTS]: 1 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Proficient", [TO_TIER]: "Honors", [STUDENTS]: 26 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Proficient", [TO_TIER]: "Proficient", [STUDENTS]: 47 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Proficient", [TO_TIER]: "Developing", [STUDENTS]: 2 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Developing", [TO_TIER]: "Proficient", [STUDENTS]: 32 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Developing", [TO_TIER]: "Developing", [STUDENTS]: 30 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Developing", [TO_TIER]: "Needs Support", [STUDENTS]: 3 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Needs Support", [TO_TIER]: "Developing", [STUDENTS]: 18 },
  { [FROM_STEP]: "Semester 3", [FROM_TIER]: "Needs Support", [TO_TIER]: "Needs Support", [STUDENTS]: 17 },
];

// Plot: reads only data and the constants above
const semesters = [...new Set(data.map((d) => d[FROM_STEP]))];
const numColumns = semesters.length + 1;
semesters.push(`Semester ${numColumns}`);
const tierNames = [...new Set(data.map((d) => d[FROM_TIER]))];

// flows[gap][from][to] = students moving from tier `from` to tier `to` across gap
const flows = semesters.slice(0, -1).map((s) =>
  tierNames.map((from) =>
    tierNames.map((to) =>
      data
        .filter((d) => d[FROM_STEP] === s && d[FROM_TIER] === from && d[TO_TIER] === to)
        .reduce((sum, d) => sum + d[STUDENTS], 0),
    ),
  ),
);

// Tier size per semester: flows out of it, and for the last semester flows in.
const tierValues = tierNames.map((_, i) =>
  semesters.map((_, col) =>
    col < numColumns - 1
      ? flows[col][i].reduce((sum, v) => sum + v, 0)
      : flows[col - 1].reduce((sum, row) => sum + row[i], 0),
  ),
);

// Ordered tiers: discrete steps of a green -> grey midpoint -> red ramp (Imprint
// "Ordered Categories"), brand green on the best tier and matte red on the worst.
const rampAt = (stops, v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (v - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const tierRamp = [[0, t.palette[0]], [0.5, t.divMarks[1][1]], [1, t.palette[4]]];
const tierColors = tierNames.map((_, i) => rampAt(tierRamp, i / Math.max(1, tierNames.length - 1)));
const tiers = tierNames.map((name, i) => ({ name, color: tierColors[i], values: tierValues[i] }));

// Label ink with the better contrast on a tier's fill: the page ink color or its opposite.
const luminance = (hex) => {
  const c = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16) / 255);
  return 0.2126 * c[0] ** 2.2 + 0.7152 * c[1] ** 2.2 + 0.0722 * c[2] ** 2.2;
};
const labelInk = (fill) => (luminance(fill) > 0.18 ? "#1A1A17" : "#FAF8F1");

// Hit-test shapes of the bands, rebuilt on every draw, and the hovered label.
const bandShapes = [];
let hover = null;

// --- Flow ribbons: bezier bands for each actual tier-to-tier transition -----
const alluvialFlows = {
  id: "alluvialFlows",
  beforeDatasetsDraw(chart) {
    const { ctx } = chart;
    const numTiers = tiers.length;
    ctx.save();
    ctx.globalAlpha = 0.45;
    bandShapes.length = 0;

    for (let gap = 0; gap < numColumns - 1; gap++) {
      const flowMatrix = flows[gap];

      // Pixel span [top, bottom] of every tier's bar segment on both sides
      // of this gap, read straight from the stacked-bar geometry.
      const leftSpan = [];
      const rightSpan = [];
      for (let tierIdx = 0; tierIdx < numTiers; tierIdx++) {
        const leftBar = chart.getDatasetMeta(tierIdx).data[gap];
        const rightBar = chart.getDatasetMeta(tierIdx).data[gap + 1];
        leftSpan.push([
          Math.min(leftBar.y, leftBar.base),
          Math.max(leftBar.y, leftBar.base),
        ]);
        rightSpan.push([
          Math.min(rightBar.y, rightBar.base),
          Math.max(rightBar.y, rightBar.base),
        ]);
      }

      // Running top-of-next-band cursor within each tier's segment, so
      // multiple sub-bands stack without gaps or overlap.
      const leftCursor = leftSpan.map(([top]) => top);
      const rightCursor = rightSpan.map(([top]) => top);

      // Blocks stack bottom-up (tier 0 lowest), so walking tiers from the top
      // down keeps each block's bands in the vertical order of their other
      // ends and none of them cross inside a block.
      for (let from = numTiers - 1; from >= 0; from--) {
        const rowTotal = flowMatrix[from].reduce((sum, v) => sum + v, 0);
        const leftHeight = leftSpan[from][1] - leftSpan[from][0];

        for (let to = numTiers - 1; to >= 0; to--) {
          const amount = flowMatrix[from][to];
          if (amount === 0) continue;

          const colTotal = flowMatrix.reduce((sum, row) => sum + row[to], 0);
          const rightHeight = rightSpan[to][1] - rightSpan[to][0];

          const lTop = leftCursor[from];
          const lBot = lTop + (amount / rowTotal) * leftHeight;
          const rTop = rightCursor[to];
          const rBot = rTop + (amount / colTotal) * rightHeight;
          leftCursor[from] = lBot;
          rightCursor[to] = rBot;

          const leftBar = chart.getDatasetMeta(from).data[gap];
          const rightBar = chart.getDatasetMeta(to).data[gap + 1];
          const lx = leftBar.x + leftBar.width / 2;
          const rx = rightBar.x - rightBar.width / 2;
          const midX = (lx + rx) / 2;

          ctx.fillStyle = tiers[from].color;
          const shape = new Path2D();
          shape.moveTo(lx, lTop);
          shape.bezierCurveTo(midX, lTop, midX, rTop, rx, rTop);
          shape.lineTo(rx, rBot);
          shape.bezierCurveTo(midX, rBot, midX, lBot, lx, lBot);
          shape.closePath();
          bandShapes.push({
            shape,
            text: `${tiers[from].name} → ${tiers[to].name}: ${amount} students`,
          });
          ctx.beginPath();
          ctx.moveTo(lx, lTop);
          ctx.bezierCurveTo(midX, lTop, midX, rTop, rx, rTop);
          ctx.lineTo(rx, rBot);
          ctx.bezierCurveTo(midX, rBot, midX, lBot, lx, lBot);
          ctx.closePath();
          ctx.fill();
        }
      }
    }
    ctx.restore();
  },
  // Name each block at every column, with its size.
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = "600 14px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    tiers.forEach((tier, i) => {
      ctx.fillStyle = labelInk(tier.color);
      chart.getDatasetMeta(i).data.forEach((bar, col) => {
        ctx.fillText(`${tier.name} · ${tier.values[col]}`, bar.x, (bar.y + bar.base) / 2);
      });
    });
    ctx.restore();
  },
  // Hover: name the block or band under the pointer with its count.
  afterEvent(chart, args) {
    const e = args.event;
    let next = null;
    if (e.type !== "mouseout" && args.inChartArea) {
      tiers.forEach((tier, i) => {
        chart.getDatasetMeta(i).data.forEach((bar, col) => {
          const half = bar.width / 2;
          if (e.x >= bar.x - half && e.x <= bar.x + half && e.y >= Math.min(bar.y, bar.base) && e.y <= Math.max(bar.y, bar.base)) {
            next = { x: e.x, y: e.y, text: `${tier.name}, ${semesters[col]}: ${tier.values[col]} students` };
          }
        });
      });
      if (!next) {
        const band = bandShapes.find((b) => chart.ctx.isPointInPath(b.shape, e.x, e.y));
        if (band) next = { x: e.x, y: e.y, text: band.text };
      }
    }
    if ((next && next.text) !== (hover && hover.text) || (next && hover && (next.x !== hover.x || next.y !== hover.y))) {
      hover = next;
      args.changed = true;
    }
  },
  afterDraw(chart) {
    if (!hover) return;
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.font = "600 16px sans-serif";
    const w = ctx.measureText(hover.text).width + 24;
    const h = 34;
    const x = Math.min(Math.max(hover.x + 14, chartArea.left), chart.width - w - 4);
    const y = Math.max(hover.y - h - 10, 4);
    ctx.fillStyle = t.elevatedBg;
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, 6);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(hover.text, x + 12, y + h / 2);
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels: semesters,
    datasets: tiers.map((tier) => ({
      label: tier.name,
      data: tier.values,
      backgroundColor: tier.color,
      borderColor: t.pageBg,
      borderWidth: 2,
      stack: "cohort",
      barPercentage: 1.0,
      categoryPercentage: 0.4,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "alluvial-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 18, padding: 20 },
        onClick: () => {},
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        stacked: true,
        ticks: { color: t.inkSoft, font: { size: 15 } },
        grid: { display: false },
        border: { color: t.inkSoft },
      },
      y: {
        stacked: true,
        beginAtZero: true,
        suggestedMax: 250,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: "Students (stacked)",
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
  plugins: [alluvialFlows],
});
