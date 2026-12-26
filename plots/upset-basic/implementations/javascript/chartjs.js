// anyplot.ai
// upset-basic: UpSet Plot for Multi-Set Intersection Analysis
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ELEMENT = "Gene";  // role: element
const SETS = ["RNA-seq", "ChIP-seq", "ATAC-seq", "Proteomics", "Methylation"];  // role: set_

// Data: replace this block with your own records, one object per element with
// a true/false field per set. Five differential-expression experiments run on
// the same 400-gene panel; a latent per-gene "regulatory activity" score drives
// correlated membership (Methylation is enriched in low-activity regions).
let seed = 42;
function lcgRandom() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
const data = Array.from({ length: 400 }, (_, i) => {
  const activity = lcgRandom();
  const noise = SETS.map(() => lcgRandom());
  const member = [
    activity * 0.75 + noise[0] * 0.25 > 0.55,
    activity * 0.7 + noise[1] * 0.3 > 0.58,
    activity * 0.55 + noise[2] * 0.45 > 0.55,
    activity * 0.65 + noise[3] * 0.35 > 0.6,
    (1 - activity) * 0.7 + noise[4] * 0.3 > 0.62,
  ];
  return { [ELEMENT]: `G${String(i + 1).padStart(4, "0")}`, ...Object.fromEntries(SETS.map((name, k) => [name, member[k]])) };
});

// Plot: reads only data and the constants above
// Sets ordered by total membership, descending: this fixes the row order
// shared by the left bar chart and the dot matrix.
const setTotalsRaw = SETS.map((name) => data.filter((d) => d[name]).length);
const setOrder = SETS.map((_, si) => si).sort((a, b) => setTotalsRaw[b] - setTotalsRaw[a]);
const orderedSetNames = setOrder.map((si) => SETS[si]);
const setTotals = setOrder.map((si) => setTotalsRaw[si]);

// Exclusive intersections (an element counts only for the exact combination of
// sets it belongs to), sorted by size descending, the spec's default order.
const comboCounts = new Map();
for (const d of data) {
  const key = orderedSetNames.map((name) => (d[name] ? 1 : 0)).join("");
  if (key === "0".repeat(SETS.length)) continue;
  comboCounts.set(key, (comboCounts.get(key) || 0) + 1);
}
const MAX_INTERSECTIONS = 12;
const topCombos = [...comboCounts.entries()]
  .sort((a, b) => b[1] - a[1])
  .slice(0, MAX_INTERSECTIONS);
const colLabels = topCombos.map((_, i) => `c${i}`);
const colCounts = topCombos.map(([, count]) => count);
const colDegrees = topCombos.map(([key]) => key.split("").filter((c) => c === "1").length);
const maxDegree = Math.max(...colDegrees);
const minDegree = Math.min(...colDegrees);

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Bar color per intersection encodes degree (sets involved): one step of the
// Imprint sequential marks ramp per degree.
const degreeShare = (d) => (maxDegree === minDegree ? 0 : (d - minDegree) / (maxDegree - minDegree));
const colColors = colDegrees.map((d) => rampAt(t.seqMarks, degreeShare(d)));

// Hover text: the sets of an intersection joined by " & " and its element count.
// The internal column keys (c0, c1, ...) only place the dots and never show.
const colSetNames = topCombos.map(([key]) => orderedSetNames.filter((_, ri) => key[ri] === "1").join(" & "));
const countText = (ci) => `${colCounts[ci]} ${ELEMENT.toLowerCase()}s`;
const columnTooltip = {
  filter: (item, idx) => idx === 0,
  callbacks: {
    title: (items) => colSetNames[items[0].parsed.x ?? items[0].dataIndex],
    label: (item) => countText(item.parsed.x ?? item.dataIndex),
  },
};

// Matrix dot data: member dots (dark), non-member dots (faint), and one
// connector segment per multi-set intersection spanning its member rows.
const memberDots = [];
const otherDots = [];
const connectors = [];
topCombos.forEach(([key], ci) => {
  const bits = key.split("").map((c) => c === "1");
  const memberRows = [];
  bits.forEach((isMember, ri) => {
    const point = { x: colLabels[ci], y: orderedSetNames[ri] };
    if (isMember) {
      memberDots.push(point);
      memberRows.push(ri);
    } else {
      otherDots.push(point);
    }
  });
  if (memberRows.length >= 2) {
    const top = Math.min(...memberRows);
    const bottom = Math.max(...memberRows);
    connectors.push({
      x: colLabels[ci],
      top: orderedSetNames[top],
      bottom: orderedSetNames[bottom],
    });
  }
});
const connectorDatasets = connectors.map((c) => ({
  type: "line",
  data: [
    { x: c.x, y: c.top },
    { x: c.x, y: c.bottom },
  ],
  showLine: true,
  borderColor: t.ink,
  borderWidth: 4,
  pointRadius: 0,
  order: 1,
}));

// --- Layout ------------------------------------------------------------------
// Fixed reserves (CSS px) shared between the visible bar-chart axes and the
// hidden matching axes of the matrix, so all three panels line up pixel-for-
// pixel (same technique as the scatter-marginal chartjs implementation).
const TITLE_SIZE = 60;
const Y_AXIS_RESERVE = 110; // top bar chart's count axis (+ title) width
const X_AXIS_RESERVE = 90; // left bar chart's count axis (+ title) height
const LEFT_LABEL_WIDTH = 260; // set-name column width
const TOP_BAR_HEIGHT = 340;

const container = document.getElementById("container");
container.style.display = "grid";
container.style.gridTemplateColumns = `${LEFT_LABEL_WIDTH}px 1fr`;
container.style.gridTemplateRows = `${TITLE_SIZE}px ${TOP_BAR_HEIGHT}px 1fr`;
container.style.fontFamily = "inherit";

const titleCell = document.createElement("div");
titleCell.style.gridColumn = "1 / span 2";
titleCell.style.display = "flex";
titleCell.style.alignItems = "center";
titleCell.style.justifyContent = "center";
titleCell.style.color = t.ink;
titleCell.style.fontSize = "26px";
titleCell.style.fontWeight = "600";
titleCell.textContent = "upset-basic · javascript · chartjs · anyplot.ai";
container.appendChild(titleCell);

const cornerCell = document.createElement("div");
const topCell = document.createElement("div");
const leftCell = document.createElement("div");
const matrixCell = document.createElement("div");
[cornerCell, topCell, leftCell, matrixCell].forEach((cell) => {
  cell.style.position = "relative";
  cell.style.width = "100%";
  cell.style.height = "100%";
});
container.appendChild(cornerCell);
container.appendChild(topCell);
container.appendChild(leftCell);
container.appendChild(matrixCell);

// Mini legend explaining the intersection-bar degree gradient, placed in the
// otherwise-empty corner cell above the set-name column.
cornerCell.style.display = "flex";
cornerCell.style.flexDirection = "column";
cornerCell.style.justifyContent = "center";
cornerCell.style.alignItems = "stretch";
cornerCell.style.boxSizing = "border-box";
cornerCell.style.padding = "0 20px";

const legendCaption = document.createElement("div");
legendCaption.style.color = t.inkSoft;
legendCaption.style.fontSize = "14px";
legendCaption.style.textAlign = "center";
legendCaption.style.marginBottom = "8px";
legendCaption.textContent = "Bar color = intersection degree";
cornerCell.appendChild(legendCaption);

const legendRow = document.createElement("div");
legendRow.style.display = "flex";
legendRow.style.alignItems = "center";
legendRow.style.gap = "6px";

const minDegreeLabel = document.createElement("span");
minDegreeLabel.style.color = t.inkSoft;
minDegreeLabel.style.fontSize = "14px";
minDegreeLabel.textContent = String(minDegree);

const gradientSwatch = document.createElement("div");
gradientSwatch.style.flex = "1";
gradientSwatch.style.height = "10px";
gradientSwatch.style.borderRadius = "5px";
gradientSwatch.style.background = `linear-gradient(to right, ${t.seqMarks.map(([p, c]) => `${c} ${p * 100}%`).join(", ")})`;

const maxDegreeLabel = document.createElement("span");
maxDegreeLabel.style.color = t.inkSoft;
maxDegreeLabel.style.fontSize = "14px";
maxDegreeLabel.textContent = String(maxDegree);

legendRow.appendChild(minDegreeLabel);
legendRow.appendChild(gradientSwatch);
legendRow.appendChild(maxDegreeLabel);
cornerCell.appendChild(legendRow);

const legendSub = document.createElement("div");
legendSub.style.color = t.inkSoft;
legendSub.style.fontSize = "14px";
legendSub.style.textAlign = "center";
legendSub.style.marginTop = "4px";
legendSub.textContent = "sets combined";
cornerCell.appendChild(legendSub);

function makeCanvas(cell) {
  const canvas = document.createElement("canvas");
  cell.appendChild(canvas);
  return canvas;
}

// --- Top: intersection cardinality -----------------------------------------

new Chart(makeCanvas(topCell), {
  type: "bar",
  data: {
    labels: colLabels,
    datasets: [
      {
        data: colCounts,
        backgroundColor: colColors,
        borderWidth: 0,
        barPercentage: 0.7,
        categoryPercentage: 0.9,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { autoPadding: false },
    interaction: { mode: "index", intersect: false },
    plugins: { legend: { display: false }, tooltip: { ...columnTooltip, filter: () => true } },
    scales: {
      x: {
        type: "category",
        offset: true,
        display: true,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
        afterFit: (scale) => {
          scale.height = 0;
        },
      },
      y: {
        type: "linear",
        beginAtZero: true,
        title: { display: true, text: "Intersection Size", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        afterFit: (scale) => {
          scale.width = Y_AXIS_RESERVE;
        },
      },
    },
  },
});

// --- Left: individual set size ----------------------------------------------
new Chart(makeCanvas(leftCell), {
  type: "bar",
  data: {
    labels: orderedSetNames,
    datasets: [
      {
        data: setTotals,
        backgroundColor: t.palette[0],
        borderWidth: 0,
        barPercentage: 0.7,
        categoryPercentage: 0.9,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { autoPadding: false },
    plugins: { legend: { display: false } },
    scales: {
      x: {
        type: "linear",
        beginAtZero: true,
        reverse: true,
        title: { display: true, text: "Set Size", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        afterFit: (scale) => {
          scale.height = X_AXIS_RESERVE;
        },
      },
      y: {
        type: "category",
        offset: true,
        position: "right",
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});

// Set-name labels drawn as plain DOM text next to the (reversed) horizontal
// bars — keeps the label column width independent of Chart.js's own category
// axis so it never competes for the shared LEFT_LABEL_WIDTH reserve.
const labelLayer = document.createElement("div");
labelLayer.style.position = "absolute";
labelLayer.style.inset = "0";
labelLayer.style.display = "flex";
labelLayer.style.flexDirection = "column";
labelLayer.style.pointerEvents = "none";
labelLayer.style.paddingBottom = `${X_AXIS_RESERVE}px`;
orderedSetNames.forEach((name) => {
  const row = document.createElement("div");
  row.style.flex = "1";
  row.style.display = "flex";
  row.style.alignItems = "center";
  row.style.justifyContent = "flex-end";
  row.style.paddingRight = "12px";
  row.style.color = t.ink;
  row.style.fontSize = "15px";
  row.textContent = name;
  labelLayer.appendChild(row);
});
leftCell.appendChild(labelLayer);

// --- Matrix: set-membership dots + connectors -------------------------------
new Chart(makeCanvas(matrixCell), {
  type: "scatter",
  data: {
    datasets: [
      ...connectorDatasets,
      {
        type: "scatter",
        label: "Not in intersection",
        data: otherDots,
        backgroundColor: t.inkSoft,
        pointRadius: 7,
        pointStyle: "circle",
        order: 2,
      },
      {
        type: "scatter",
        label: "In intersection",
        data: memberDots,
        backgroundColor: t.ink,
        pointRadius: 10,
        pointStyle: "circle",
        order: 3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { autoPadding: false },
    interaction: { mode: "x", intersect: false },
    plugins: { legend: { display: false }, tooltip: columnTooltip },
    scales: {
      x: {
        type: "category",
        labels: colLabels,
        offset: true,
        display: true,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
        afterFit: (scale) => {
          scale.height = X_AXIS_RESERVE;
        },
      },
      y: {
        type: "category",
        labels: orderedSetNames,
        offset: true,
        display: true,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
        afterFit: (scale) => {
          scale.width = Y_AXIS_RESERVE;
        },
      },
    },
  },
});
