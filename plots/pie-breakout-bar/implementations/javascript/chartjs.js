// anyplot.ai
// pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;
const INK_DARK = "#1A1A17";
const INK_LIGHT = "#F0EFE8";
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63"; // Imprint `muted` anchor

// Constants: how many of the smallest categories move to the bar, and the merged slice's name
const N_BAR = 4;
const OTHER_LABEL = "Other";

// Columns: set these to your data's column names
const SPECIES = "Prey species"; // role: category
const ITEMS = "Prey items"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [SPECIES]: "Field vole", [ITEMS]: 512 },
  { [SPECIES]: "Common shrew", [ITEMS]: 284 },
  { [SPECIES]: "Wood mouse", [ITEMS]: 141 },
  { [SPECIES]: "Pygmy shrew", [ITEMS]: 47 },
  { [SPECIES]: "Bank vole", [ITEMS]: 38 },
  { [SPECIES]: "Water shrew", [ITEMS]: 22 },
  { [SPECIES]: "Small birds", [ITEMS]: 13 },
];

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => Number.isFinite(d[ITEMS]) && d[ITEMS] > 0)
  .sort((a, b) => b[ITEMS] - a[ITEMS]);
// the pie keeps at most seven slices, so the merged slice still has an Imprint colour of its own
let cut = Math.max(1, Math.min(rows.length - N_BAR, t.palette.length - 1));
while (cut > 1 && rows[cut - 1][ITEMS] === rows[cut][ITEMS]) cut -= 1; // a tie with the last moved one moves too
const pieRows = rows.slice(0, cut);
const barRows = rows.slice(cut); // largest first: the top segment
const total = rows.reduce((s, d) => s + d[ITEMS], 0);
const otherValue = barRows.reduce((s, d) => s + d[ITEMS], 0);
const pct = (v) => `${((100 * v) / total).toFixed(1)}%`;
const otherDeg = (360 * otherValue) / total;

// Shades of the merged slice's hue: mixed toward black at the top, toward white at the bottom
const otherColor = t.palette[pieRows.length];
const mix = (hex, target, f) =>
  "#" +
  [0, 1, 2]
    .map((k) => {
      const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
      return Math.round(c + (target - c) * f).toString(16).padStart(2, "0");
    })
    .join("");
const shade = (i, n) => {
  const s = n > 1 ? -0.42 + (0.8 * i) / (n - 1) : 0;
  return s < 0 ? mix(otherColor, 0, -s) : mix(otherColor, 255, s);
};
const barColors = barRows.map((_, i) => shade(i, barRows.length));

// The ink of the two theme inks that contrasts more with a fill
const lum = (hex) => {
  const ch = [0, 1, 2].map((k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
};
const inkOn = (fill) => ((lum(fill) + 0.05) / (lum(INK_DARK) + 0.05) > (lum(INK_LIGHT) + 0.05) / (lum(fill) + 0.05) ? INK_DARK : INK_LIGHT);

// Layout: the chart area is a square holding the pie; the bar sits in the right padding
const TOP = 96;
const BOTTOM = 40;
const side = size.height - TOP - BOTTOM;
const LEFT = Math.round(size.width * 0.11);
const BORDER = 2.5; // page-colored slice border (centered on the edge), plus a margin to reach the colored corner
const EXPLODE = 56; // Chart.js `offset`; an arc moves out by a quarter of it
const barFrac = Math.min(0.92, Math.max(0.8, 1.15 * Math.sin((otherDeg * Math.PI) / 360))); // bar height / pie diameter
const yHalf = otherValue / barFrac / 2;
const BAR_X = 1.5; // bar centre, in pie-area widths from its left edge

const pieLabels = [OTHER_LABEL, ...pieRows.map((d) => d[SPECIES])];
const pieValues = [otherValue, ...pieRows.map((d) => d[ITEMS])];
const pieColors = [otherColor, ...pieRows.map((_, i) => t.palette[i])];

// Connector lines and the labels on slices and segments
const annotate = {
  id: "breakoutAnnotate",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const arcs = chart.getDatasetMeta(0).data;
    const merged = arcs[0];
    const { x: cx, y: cy, outerRadius, startAngle, endAngle } = merged.getProps(["x", "y", "outerRadius", "startAngle", "endAngle"], true);
    const mid = (startAngle + endAngle) / 2;
    const pull = EXPLODE / 4;
    const r = outerRadius + pull * (1 - Math.sin(Math.min(Math.PI, endAngle - startAngle))); // as ArcElement draws it
    const ox = cx + pull * Math.cos(mid);
    const oy = cy + pull * Math.sin(mid);
    const segs = barRows.map((_, i) => chart.getDatasetMeta(i + 1).data[0]);
    const barTop = Math.min(...segs.map((s) => Math.min(s.y, s.base)));
    const barBottom = Math.max(...segs.map((s) => Math.max(s.y, s.base)));
    const barLeft = segs[0].x - segs[0].width / 2;
    const barRight = segs[0].x + segs[0].width / 2;

    ctx.save();
    ctx.strokeStyle = MUTED;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    // start inside the slice's colored corner: the page-colored border strips cover the geometric corner
    const rIn = r - BORDER;
    const aIn = BORDER / rIn;
    ctx.moveTo(ox + rIn * Math.cos(startAngle + aIn), oy + rIn * Math.sin(startAngle + aIn));
    ctx.lineTo(barLeft, barTop);
    ctx.moveTo(ox + rIn * Math.cos(endAngle - aIn), oy + rIn * Math.sin(endAngle - aIn));
    ctx.lineTo(barLeft, barBottom);
    ctx.stroke();

    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    arcs.forEach((arc, i) => {
      const a = (arc.startAngle + arc.endAngle) / 2;
      const shift = i === 0 ? pull : 0;
      const rr = arc.outerRadius * (i === 0 ? 0.68 : 0.62) + shift;
      const lx = cx + rr * Math.cos(a);
      const ly = cy + rr * Math.sin(a);
      ctx.fillStyle = inkOn(pieColors[i]);
      ctx.font = "600 19px sans-serif";
      ctx.fillText(pieLabels[i], lx, ly - 12);
      ctx.font = "17px sans-serif";
      ctx.fillText(pct(pieValues[i]), lx, ly + 12);
    });

    segs.forEach((s, i) => {
      const yMid = (s.y + s.base) / 2;
      const h = Math.abs(s.base - s.y);
      const text = `${barRows[i][SPECIES]} ${pct(barRows[i][ITEMS])}`;
      ctx.font = "600 16px sans-serif";
      if (h >= 26 && ctx.measureText(text).width <= s.width - 12) {
        ctx.textAlign = "center";
        ctx.fillStyle = inkOn(barColors[i]);
        ctx.fillText(text, s.x, yMid);
      } else {
        ctx.strokeStyle = MUTED;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(barRight + 4, yMid);
        ctx.lineTo(barRight + 22, yMid);
        ctx.stroke();
        ctx.textAlign = "left";
        ctx.fillStyle = t.ink;
        ctx.fillText(text, barRight + 28, yMid);
      }
    });
    ctx.restore();
  },
};

// Title and subtitle span the whole canvas, so they stand over pie and bar together
const centerHeading = {
  id: "centerHeading",
  afterLayout(chart) {
    chart.boxes
      .filter((b) => b.position === "top" && b.options && b.options.text)
      .forEach((b) => {
        b.left = 0;
        b.right = chart.width;
      });
  },
};

// The bar sits right of the chart area, where Chart.js ignores the pointer: hit-test it here
const barHover = {
  id: "barHover",
  afterEvent(chart, args) {
    if (args.inChartArea) return;
    const { x, y } = args.event;
    const hit = barRows
      .map((_, i) => ({ datasetIndex: i + 1, index: 0 }))
      .filter((a) => args.event.type !== "mouseout" && chart.getDatasetMeta(a.datasetIndex).data[0].inRange(x, y));
    const before = chart.tooltip.getActiveElements().map((a) => a.datasetIndex).join();
    if (before === hit.map((a) => a.datasetIndex).join()) return;
    chart.tooltip.setActiveElements(hit, { x, y });
    chart.setActiveElements(hit);
    chart.update();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels: pieLabels,
    datasets: [
      {
        type: "pie",
        label: ITEMS,
        data: pieValues,
        backgroundColor: pieColors,
        borderColor: t.pageBg,
        borderWidth: 2,
        offset: pieValues.map((_, i) => (i === 0 ? EXPLODE : 0)),
        rotation: 90 - otherDeg / 2,
      },
      ...barRows.map((d, i) => ({
        label: d[SPECIES],
        data: [{ x: BAR_X, y: d[ITEMS] }],
        backgroundColor: barColors[i],
        borderColor: t.pageBg,
        borderWidth: { top: i === 0 ? 0 : 1.5, bottom: 0, left: 0, right: 0 }, // no strip above the top corner the line ends at
        borderSkipped: false,
        barThickness: Math.round(size.width * 0.14),
        stack: "breakout",
        clip: false,
        weight: 0, // the pie counts every dataset as a ring; the bar segments take no share of its radius
        order: barRows.length - i, // keep the stack largest-on-top
      })),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, bottom: BOTTOM, left: LEFT, right: size.width - LEFT - side } },
    scales: {
      x: { type: "linear", display: false, min: 0, max: 1 },
      y: { display: false, stacked: true, min: otherValue / 2 - yHalf, max: otherValue / 2 + yHalf },
    },
    plugins: {
      legend: { display: false },
      title: {
        display: true,
        text: "Barn Owl Diet · pie-breakout-bar · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 18, bottom: 6 },
      },
      subtitle: {
        display: true,
        text: `Share of ${total} ${ITEMS.toLowerCase()} by ${SPECIES.toLowerCase()}; the ${barRows.length} rarest are broken out into the bar`,
        color: t.inkSoft,
        font: { size: 16 },
        padding: { bottom: 12 },
      },
      tooltip: {
        callbacks: {
          title: (items) => (items[0].dataset.type === "pie" ? items[0].label : items[0].dataset.label),
          label: (c) => (c.dataset.type === "pie" ? `${c.raw} (${pct(c.raw)})` : `${c.raw.y} (${pct(c.raw.y)})`),
        },
      },
    },
  },
  plugins: [annotate, centerHeading, barHover],
});
