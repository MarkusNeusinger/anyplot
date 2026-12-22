// anyplot.ai
// fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const PROBLEM = "High scrap rate on line 3"; // the effect at the head: set this to your problem statement

// Columns: set these to your data's column names
const CATEGORY = "Category"; // role: category
const CAUSE = "Cause"; // role: cause
const SUB_CAUSE = "Sub-cause"; // role: sub_cause

// Data: replace this block with your own records, one object per cause
const data = [
  { [CATEGORY]: "Machine", [CAUSE]: "Worn spindle bearing", [SUB_CAUSE]: "Missed lubrication" },
  { [CATEGORY]: "Machine", [CAUSE]: "Die misalignment", [SUB_CAUSE]: null },
  { [CATEGORY]: "Machine", [CAUSE]: "Coolant pressure drift", [SUB_CAUSE]: "Clogged filter" },
  { [CATEGORY]: "Method", [CAUSE]: "Outdated work instruction", [SUB_CAUSE]: null },
  { [CATEGORY]: "Method", [CAUSE]: "Wrong feed rate", [SUB_CAUSE]: "Recipe not updated" },
  { [CATEGORY]: "Method", [CAUSE]: "Skipped warm-up cycle", [SUB_CAUSE]: null },
  { [CATEGORY]: "Material", [CAUSE]: "Alloy batch variation", [SUB_CAUSE]: "No incoming inspection" },
  { [CATEGORY]: "Material", [CAUSE]: "Coil thickness off spec", [SUB_CAUSE]: null },
  { [CATEGORY]: "Material", [CAUSE]: "Stock stored too long", [SUB_CAUSE]: null },
  { [CATEGORY]: "Man", [CAUSE]: "New night-shift operators", [SUB_CAUSE]: "No mentoring plan" },
  { [CATEGORY]: "Man", [CAUSE]: "Fatigue on long shifts", [SUB_CAUSE]: null },
  { [CATEGORY]: "Man", [CAUSE]: "Inconsistent die setup", [SUB_CAUSE]: null },
  { [CATEGORY]: "Measurement", [CAUSE]: "Uncalibrated caliper", [SUB_CAUSE]: "Calibration overdue" },
  { [CATEGORY]: "Measurement", [CAUSE]: "No gauge R&R study", [SUB_CAUSE]: null },
  { [CATEGORY]: "Measurement", [CAUSE]: "Sampling too infrequent", [SUB_CAUSE]: null },
  { [CATEGORY]: "Environment", [CAUSE]: "Shop temperature swings", [SUB_CAUSE]: "HVAC fault" },
  { [CATEGORY]: "Environment", [CAUSE]: "Dust near the press", [SUB_CAUSE]: null },
  { [CATEGORY]: "Environment", [CAUSE]: "Forklift floor vibration", [SUB_CAUSE]: null },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CATEGORY] != null && d[CAUSE] != null);
const categories = [...new Set(rows.map((d) => String(d[CATEGORY])))];
const causesOf = categories.map((c) => rows.filter((d) => String(d[CATEGORY]) === c));
const maxCauses = Math.max(1, ...causesOf.map((list) => list.length));

// Layout units are CSS pixels of the chart area, so measured text widths fit directly
const FAMILY = Chart.defaults.font.family;
const FONT_CAUSE = `17px ${FAMILY}`;
const FONT_SUB = `italic 15px ${FAMILY}`;
const FONT_CATEGORY = `bold 19px ${FAMILY}`;
const FONT_PROBLEM = `bold 20px ${FAMILY}`;
const measure = document.createElement("canvas").getContext("2d");
const textWidth = (text, font) => {
  measure.font = font;
  return measure.measureText(text).width;
};

const W = window.ANYPLOT_SIZE.width - 48;
const H = window.ANYPLOT_SIZE.height - 100;
const SPINE_Y = H / 2;
const BONE_REACH = SPINE_Y - 48; // height of the longest bone above or below the spine
const LEAN = 0.5; // horizontal run of a bone per unit of height, leaning towards the tail
const ribGap = BONE_REACH / (maxCauses + 1);

// Head box: the problem statement wrapped onto lines of at most ~170 px
const problemLines = PROBLEM.split(" ").reduce((lines, word) => {
  const last = lines[lines.length - 1];
  if (last && textWidth(`${last} ${word}`, FONT_PROBLEM) <= 170) lines[lines.length - 1] = `${last} ${word}`;
  else lines.push(word);
  return lines;
}, []);
const headW = Math.max(...problemLines.map((l) => textWidth(l, FONT_PROBLEM))) + 36;
const LINE_HEIGHT = 27;
const headH = problemLines.length * LINE_HEIGHT + 30;
const headLeft = W - headW - 4;

// Each rib is long enough for its cause above it and its sub-cause below it
const ribLength = (d) =>
  Math.max(textWidth(String(d[CAUSE]), FONT_CAUSE), d[SUB_CAUSE] != null ? textWidth(String(d[SUB_CAUSE]), FONT_SUB) + 40 : 0) +
  18;
const maxRib = Math.max(...rows.map(ribLength));

// Bones meet the spine at even spacing, in opposite pairs, the first pair nearest the tail
const pairs = Math.ceil(categories.length / 2);
const firstJoint = 12 + maxRib + LEAN * BONE_REACH;
const lastJoint = headLeft - 50;
const spacing = pairs > 1 ? (lastJoint - firstJoint) / (pairs - 1) : 0;

const GAP = { x: NaN, y: NaN }; // breaks a line dataset into separate rib segments
const labels = [];
const datasets = [
  {
    data: [
      { x: 6, y: SPINE_Y },
      { x: headLeft, y: SPINE_Y },
    ],
    borderColor: t.ink,
    borderWidth: 6,
  },
  {
    data: [
      { x: headLeft, y: SPINE_Y - headH / 2 },
      { x: headLeft + headW, y: SPINE_Y - headH / 2 },
      { x: headLeft + headW, y: SPINE_Y + headH / 2 },
      { x: headLeft, y: SPINE_Y + headH / 2 },
      { x: headLeft, y: SPINE_Y - headH / 2 },
    ],
    borderColor: t.ink,
    borderWidth: 3,
    backgroundColor: t.elevatedBg,
    fill: "shape",
  },
];
problemLines.forEach((line, i) =>
  labels.push({
    x: headLeft + headW / 2,
    y: SPINE_Y + ((problemLines.length - 1) / 2 - i) * LINE_HEIGHT,
    text: line,
    font: FONT_PROBLEM,
    color: t.ink,
    align: "center",
    baseline: "middle",
  }),
);

categories.forEach((category, i) => {
  const color = t.palette[i];
  const side = i % 2 === 0 ? 1 : -1; // +1 above the spine, -1 below
  const jointX = firstJoint + Math.floor(i / 2) * spacing;
  const causes = causesOf[i];
  const reach = ribGap * (causes.length + 1);
  const boneX = (h) => jointX - LEAN * h;
  datasets.push({
    data: [
      { x: jointX, y: SPINE_Y },
      { x: boneX(reach), y: SPINE_Y + side * reach },
    ],
    borderColor: color,
    borderWidth: 5,
  });
  labels.push({
    x: boneX(reach),
    y: SPINE_Y + side * (reach + 14),
    text: category,
    font: FONT_CATEGORY,
    color: t.ink,
    align: "center",
    baseline: "middle",
  });

  const ribs = [];
  causes.forEach((d, k) => {
    const h = ribGap * (k + 1);
    const y = SPINE_Y + side * h;
    const right = boneX(h);
    const left = right - ribLength(d);
    ribs.push({ x: right, y }, { x: left, y }, GAP);
    labels.push({ x: left + 6, y: y + 5, text: String(d[CAUSE]), font: FONT_CAUSE, color: t.ink, align: "left", baseline: "bottom" });
    if (d[SUB_CAUSE] != null) {
      const subW = textWidth(String(d[SUB_CAUSE]), FONT_SUB);
      const forkX = left + subW + 34;
      ribs.push({ x: forkX, y }, { x: forkX - 12, y: y - 26 }, GAP);
      labels.push({
        x: forkX - 16,
        y: y - 26,
        text: String(d[SUB_CAUSE]),
        font: FONT_SUB,
        color: t.inkSoft,
        align: "right",
        baseline: "middle",
      });
    }
  });
  datasets.push({ data: ribs, borderColor: color, borderWidth: 2.5, spanGaps: false });
});

// Text labels are drawn on top of the line datasets; Chart.js has no text mark of its own
const textLabels = {
  id: "fishboneText",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    labels.forEach((l) => {
      ctx.font = l.font;
      ctx.fillStyle = l.color;
      ctx.textAlign = l.align;
      ctx.textBaseline = l.baseline;
      ctx.fillText(l.text, scales.x.getPixelForValue(l.x), scales.y.getPixelForValue(l.y));
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: datasets.map((ds) => ({ showLine: true, pointRadius: 0, pointHitRadius: 0, ...ds })) },
  plugins: [textLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 20, right: 20, top: 8, bottom: 20 } },
    plugins: {
      title: {
        display: true,
        text: "fishbone-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 8, bottom: 20 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", display: false, min: 0, max: W },
      y: { type: "linear", display: false, min: 0, max: H },
    },
  },
});
