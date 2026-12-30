// anyplot.ai
// scatter-matrix: Scatter Plot Matrix
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-30
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Seeded generator and normal draw used by the Data block
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
function randNormal(rand, mean, std) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}

// Columns: set these to your data's column names
const FARM = "Farm"; // role: group
const VARIABLES = ["Diameter (mm)", "Weight (g)", "Sugar (°Bx)", "Firmness (N)"]; // role: variable_
const [DIAMETER, WEIGHT, SUGAR, FIRMNESS] = VARIABLES;

// Data: replace this block with your own records, one object per row
// Invented apple harvest, 50 apples from each of three farms: weight grows
// with the cube of the diameter, and within each farm firmness falls as the
// sugar content rises.
const rand = makeLcg(42);
// Redraw until the value falls inside its limits, so no point piles on a bound
const drawIn = (draw, lo, hi) => {
  let v;
  do v = draw();
  while (v < lo || v > hi);
  return v;
};
const farmParams = [
  { name: "Hillside Farm", diameter: 67, sugar: 11.5, firmBase: 90 },
  { name: "Riverside Farm", diameter: 76, sugar: 13, firmBase: 86 },
  { name: "Old Mill Farm", diameter: 85, sugar: 14.5, firmBase: 82 },
];
const data = farmParams.flatMap((p) =>
  Array.from({ length: 50 }, () => {
    const diameter = drawIn(() => randNormal(rand, p.diameter, 5), 60, 92);
    const sugar = drawIn(() => randNormal(rand, p.sugar, 1.1), 10, 16);
    return {
      [FARM]: p.name,
      [DIAMETER]: diameter,
      [WEIGHT]: drawIn(() => 0.000395 * diameter ** 3 * (1 + randNormal(rand, 0, 0.04)), 80, 320),
      [SUGAR]: sugar,
      [FIRMNESS]: drawIn(() => p.firmBase - 5 * (sugar - 10) + randNormal(rand, 0, 2.5), 50, 92),
    };
  }),
);

// Plot: reads only data and the constants above
const farmSpecs = [...new Set(data.map((d) => d[FARM]))].map((name, i) => ({
  name,
  color: t.palette[i],
}));
const variables = VARIABLES.map((label) => ({ key: label, label }));
const N = variables.length;
const NUM_BINS = 10;

// Round tick values and a shared domain per variable: used as the X range when
// the variable sits in a column and as the Y range when it sits in a row.
const domainByKey = {};
for (const v of variables) {
  const values = data.map((d) => d[v.key]);
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const raw = (hi - lo) / 4.5;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw);
  const pad = (hi - lo) * 0.08;
  const min = lo - pad;
  const max = hi + pad;
  const ticks = [];
  for (let k = Math.ceil(min / step); k * step <= max; k++) ticks.push(k * step);
  domainByKey[v.key] = { min, max, ticks };
}

// Scale options for one variable: shared domain, round whole-number ticks and a
// fixed axis size, so every frame in a column or row lines up.
function varScale(key, show, size, horizontal) {
  const { min, max, ticks } = domainByKey[key];
  return {
    type: "linear",
    min,
    max,
    afterBuildTicks: (s) => {
      s.ticks = ticks.map((value) => ({ value }));
    },
    afterFit: (s) => {
      if (horizontal) s.height = size;
      else s.width = size;
    },
    ticks: {
      display: show,
      color: t.inkSoft,
      font: { size: 14 },
      padding: 6,
      callback: (v) => String(Number.isInteger(v) ? v : +v.toFixed(1)),
    },
    grid: { color: t.grid, drawTicks: false },
    border: { display: false },
  };
}

// Chart.js-specific technique: a registered plugin (beforeDraw hook) that
// paints an accent stroke directly onto a chart's chartArea. Applied only to
// the weight/diameter cells, the strongest pairwise relationship in the
// dataset.
const FOCUS_PAIR = new Set([DIAMETER, WEIGHT]);
const focusAccentPlugin = {
  id: "focusAccent",
  beforeDraw(chart, _args, opts) {
    if (!opts?.active) return;
    const { ctx, chartArea } = chart;
    if (!chartArea) return;
    ctx.save();
    ctx.strokeStyle = opts.color;
    ctx.lineWidth = 2;
    ctx.strokeRect(
      chartArea.left + 1,
      chartArea.top + 1,
      chartArea.right - chartArea.left - 2,
      chartArea.bottom - chartArea.top - 2,
    );
    ctx.restore();
  },
};
Chart.register(focusAccentPlugin);

// Per-variable stacked histogram counts (diagonal cells)
function histogramByFarm(key) {
  const { min, max } = domainByKey[key];
  const binWidth = (max - min) / NUM_BINS;
  const counts = {};
  for (const spec of farmSpecs) counts[spec.name] = new Array(NUM_BINS).fill(0);
  for (const r of data) {
    const idx = Math.min(NUM_BINS - 1, Math.max(0, Math.floor((r[key] - min) / binWidth)));
    counts[r[FARM]][idx] += 1;
  }
  const centers = Array.from({ length: NUM_BINS }, (_, i) => min + binWidth * (i + 0.5));
  return { centers, counts };
}

// --- Scaffolding -------------------------------------------------------------
const style = document.createElement("style");
style.textContent = "#container, #container * { box-sizing: border-box; }";
document.head.appendChild(style);

const container = document.getElementById("container");
container.style.display = "flex";
container.style.flexDirection = "column";
container.style.padding = "22px 26px 16px 20px";
container.style.background = t.pageBg;
container.style.fontFamily =
  "system-ui, -apple-system, Helvetica, Arial, sans-serif";

const title = document.createElement("div");
title.textContent = "Apple Harvest · scatter-matrix · javascript · chartjs · anyplot.ai";
title.style.color = t.ink;
title.style.fontSize = "22px";
title.style.fontWeight = "600";
title.style.textAlign = "center";
title.style.marginBottom = "10px";
container.appendChild(title);

const legendRow = document.createElement("div");
legendRow.style.display = "flex";
legendRow.style.justifyContent = "center";
legendRow.style.gap = "22px";
legendRow.style.marginBottom = "14px";
for (const spec of farmSpecs) {
  const item = document.createElement("div");
  item.style.display = "flex";
  item.style.alignItems = "center";
  item.style.gap = "6px";
  const swatch = document.createElement("span");
  swatch.style.width = "13px";
  swatch.style.height = "13px";
  swatch.style.borderRadius = "3px";
  swatch.style.background = spec.color;
  swatch.style.display = "inline-block";
  const label = document.createElement("span");
  label.textContent = spec.name;
  label.style.color = t.ink;
  label.style.fontSize = "15px";
  item.appendChild(swatch);
  item.appendChild(label);
  legendRow.appendChild(item);
}
const frameNote = document.createElement("span");
frameNote.textContent = `Green frame: ${WEIGHT} against ${DIAMETER}`;
frameNote.style.color = t.inkSoft;
frameNote.style.fontSize = "15px";
frameNote.style.marginLeft = "18px";
legendRow.appendChild(frameNote);
container.appendChild(legendRow);

const gridArea = document.createElement("div");
gridArea.style.display = "flex";
gridArea.style.flexDirection = "column";
gridArea.style.flex = "1";
gridArea.style.minHeight = "0";
container.appendChild(gridArea);

const rowsWrap = document.createElement("div");
rowsWrap.style.display = "flex";
rowsWrap.style.flexDirection = "column";
rowsWrap.style.flex = "1";
rowsWrap.style.minHeight = "0";
rowsWrap.style.gap = "6px";
gridArea.appendChild(rowsWrap);

const ROW_LABEL_WIDTH = "34px";
const Y_AXIS_WIDTH = 48;
const X_AXIS_HEIGHT = 30;

variables.forEach((rowVar, rowIdx) => {
  const rowDiv = document.createElement("div");
  rowDiv.style.display = "flex";
  rowDiv.style.flex = "1";
  rowDiv.style.minHeight = "0";
  rowDiv.style.gap = "6px";

  const rowLabel = document.createElement("div");
  rowLabel.textContent = rowVar.label;
  rowLabel.style.width = ROW_LABEL_WIDTH;
  rowLabel.style.flexShrink = "0";
  rowLabel.style.display = "flex";
  rowLabel.style.alignItems = "center";
  rowLabel.style.justifyContent = "center";
  rowLabel.style.writingMode = "vertical-rl";
  rowLabel.style.transform = "rotate(180deg)";
  rowLabel.style.color = t.ink;
  rowLabel.style.fontSize = "14px";
  rowLabel.style.fontWeight = "600";
  rowLabel.style.background = t.elevatedBg;
  rowLabel.style.borderRadius = "6px";
  rowDiv.appendChild(rowLabel);

  variables.forEach((colVar, colIdx) => {
    const isLeftCol = colIdx === 0;
    const isBottomRow = rowIdx === N - 1;
    const isDiagonal = rowVar.key === colVar.key;

    const cellWrap = document.createElement("div");
    cellWrap.style.position = "relative";
    cellWrap.style.flex = "1";
    cellWrap.style.minWidth = "0";
    cellWrap.style.background = t.elevatedBg;
    // Only edge cells (which anchor the row/column labels) and diagonal
    // histograms keep a visible border; interior scatter cells stay
    // borderless so the grid reads as one panel instead of 16 boxed tiles.
    cellWrap.style.border =
      isDiagonal || isLeftCol || isBottomRow
        ? `1px solid ${t.grid}80`
        : "1px solid transparent";
    cellWrap.style.borderRadius = "6px";
    cellWrap.style.overflow = "hidden";

    const canvas = document.createElement("canvas");
    cellWrap.appendChild(canvas);
    rowDiv.appendChild(cellWrap);

    // Same axis sizes in every cell of a column / row keep the plot frames aligned
    const yAxisSize = isLeftCol ? Y_AXIS_WIDTH : 0;
    const xAxisSize = isBottomRow ? X_AXIS_HEIGHT : 0;
    const xScale = varScale(colVar.key, isBottomRow, xAxisSize, true);
    const layout = { padding: { top: 16, bottom: 16, left: 24, right: 24 } };

    if (isDiagonal) {
      // Diagonal: stacked histogram of the variable, bars placed on its own x scale
      const { centers, counts } = histogramByFarm(rowVar.key);
      const binWidth = (domainByKey[rowVar.key].max - domainByKey[rowVar.key].min) / NUM_BINS;
      const datasets = farmSpecs.map((spec) => ({
        type: "bar",
        label: spec.name,
        data: centers.map((x, i) => ({ x, y: counts[spec.name][i] })),
        backgroundColor: spec.color,
        borderColor: t.pageBg,
        borderWidth: 1,
        barPercentage: 1,
        categoryPercentage: 1,
        yAxisID: "y",
      }));
      // The count axis is hidden; in the left column an empty dataset
      // carries the row variable's own scale so the row reads like its scatter cells.
      const scales = {
        x: { ...xScale, stacked: true, offset: false, grid: { ...xScale.grid, offset: false } },
        y: {
          stacked: true,
          display: false,
          grace: "8%",
        },
      };
      if (isLeftCol) {
        datasets.push({ type: "line", label: "scale", data: [], yAxisID: "yVar" });
        scales.yVar = {
          ...varScale(rowVar.key, true, yAxisSize, false),
          position: "left",
          grid: { display: false },
        };
      }
      new Chart(canvas, {
        data: { datasets },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          animation: false,
          layout,
          plugins: {
            legend: { display: false },
            title: { display: false },
            tooltip: {
              filter: (item) => item.dataset.type === "bar",
              callbacks: {
                title: (items) => `${rowVar.label} ≈ ${items[0].parsed.x.toFixed(1)}`,
              },
            },
          },
          scales,
        },
      });
    } else {
      // Off-diagonal: pairwise scatter, colored by farm. The weight/diameter
      // cells (the dataset's strongest pairwise relationship) get a touch more
      // marker weight plus the focusAccent plugin outline.
      const isFocalPair = FOCUS_PAIR.has(rowVar.key) && FOCUS_PAIR.has(colVar.key);
      new Chart(canvas, {
        type: "scatter",
        data: {
          datasets: farmSpecs.map((spec) => ({
            label: spec.name,
            data: data
              .filter((r) => r[FARM] === spec.name)
              .map((r) => ({ x: r[colVar.key], y: r[rowVar.key] })),
            backgroundColor: `${spec.color}${isFocalPair ? "C2" : "A6"}`,
            pointRadius: isFocalPair ? 4 : 3,
            pointHoverRadius: isFocalPair ? 5 : 4,
          })),
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          animation: false,
          layout,
          plugins: {
            legend: { display: false },
            title: { display: false },
            focusAccent: { active: isFocalPair, color: t.palette[0] },
            tooltip: {
              callbacks: {
                label: (ctx) =>
                  `${ctx.dataset.label}: ${colVar.label} ${ctx.parsed.x.toFixed(1)}, ${rowVar.label} ${ctx.parsed.y.toFixed(1)}`,
              },
            },
          },
          scales: {
            x: xScale,
            y: varScale(rowVar.key, isLeftCol, yAxisSize, false),
          },
        },
      });
    }
  });

  rowsWrap.appendChild(rowDiv);
});

// Column variable names along the bottom edge only
const colLabelsRow = document.createElement("div");
colLabelsRow.style.display = "flex";
colLabelsRow.style.gap = "6px";
colLabelsRow.style.marginTop = "8px";
const colLabelsSpacer = document.createElement("div");
colLabelsSpacer.style.width = ROW_LABEL_WIDTH;
colLabelsSpacer.style.flexShrink = "0";
colLabelsRow.appendChild(colLabelsSpacer);
for (const colVar of variables) {
  const cell = document.createElement("div");
  cell.textContent = colVar.label;
  cell.style.flex = "1";
  cell.style.textAlign = "center";
  cell.style.color = t.ink;
  cell.style.fontSize = "14px";
  cell.style.fontWeight = "600";
  colLabelsRow.appendChild(cell);
}
gridArea.appendChild(colLabelsRow);
