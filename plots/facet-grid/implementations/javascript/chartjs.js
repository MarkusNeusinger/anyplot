// anyplot.ai
// facet-grid: Faceted Grid Plot
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ENGINE = "Engine Size (L)"; // role: x
const MPG = "Fuel Economy (mpg)"; // role: y
const VEHICLE_CLASS = "Class"; // role: row_facet
const DRIVETRAIN = "Drivetrain"; // role: col_facet

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
function randNormal(mean, std) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}
const engineBaseByClass = { Sedan: 2.0, SUV: 3.2 };
const mpgPenaltyByDrivetrain = { FWD: 0, AWD: -3, RWD: -5 };
const data = Object.keys(engineBaseByClass).flatMap((vehicleClass) =>
  Object.keys(mpgPenaltyByDrivetrain).flatMap((drivetrain) =>
    Array.from({ length: 140 }, () => {
      const engineSize = Math.max(1.0, randNormal(engineBaseByClass[vehicleClass], 0.6));
      const baseMpg = 45 - engineSize * 6 + mpgPenaltyByDrivetrain[drivetrain];
      const fuelEconomy = Math.max(8, baseMpg + randNormal(0, 2.5));
      return {
        [ENGINE]: engineSize,
        [MPG]: fuelEconomy,
        [VEHICLE_CLASS]: vehicleClass,
        [DRIVETRAIN]: drivetrain,
      };
    }),
  ),
);

// Plot: reads only data and the constants above
function linearRegression(points) {
  const n = points.length;
  const sumX = points.reduce((s, p) => s + p.x, 0);
  const sumY = points.reduce((s, p) => s + p.y, 0);
  const sumXY = points.reduce((s, p) => s + p.x * p.y, 0);
  const sumXX = points.reduce((s, p) => s + p.x * p.x, 0);
  const denom = n * sumXX - sumX * sumX;
  if (n < 2 || denom === 0) return null;
  const slope = (n * sumXY - sumX * sumY) / denom;
  return { slope, intercept: (sumY - slope * sumX) / n };
}

const rows = data.filter((d) => d[ENGINE] != null && d[MPG] != null);
const vehicleClasses = [...new Set(rows.map((d) => d[VEHICLE_CLASS]))];
const drivetrains = [...new Set(rows.map((d) => d[DRIVETRAIN]))];

// Shared axis range across every facet, per the spec's "same axes scales by default"
const allX = rows.map((d) => d[ENGINE]);
const allY = rows.map((d) => d[MPG]);
const xPad = (Math.max(...allX) - Math.min(...allX)) * 0.08;
const yPad = (Math.max(...allY) - Math.min(...allY)) * 0.08;
const X_MIN = Math.floor(Math.min(...allX) - xPad);
const X_MAX = Math.ceil(Math.max(...allX) + xPad);
const Y_STEP = 10;
const Y_MIN = Math.floor((Math.min(...allY) - yPad) / Y_STEP) * Y_STEP;
const Y_MAX = Math.ceil((Math.max(...allY) + yPad) / Y_STEP) * Y_STEP;

// Every panel reserves the same axis space, so all plot areas match in size
const X_AXIS_HEIGHT = 30;
const Y_AXIS_WIDTH = 44;

// Scaffolding
const style = document.createElement("style");
style.textContent = "#container, #container * { box-sizing: border-box; }";
document.head.appendChild(style);

const container = document.getElementById("container");
container.style.display = "flex";
container.style.flexDirection = "column";
container.style.padding = "20px 28px 16px 28px";
container.style.background = t.pageBg;
container.style.fontFamily =
  "system-ui, -apple-system, Helvetica, Arial, sans-serif";

const title = document.createElement("div");
title.textContent = "facet-grid · javascript · chartjs · anyplot.ai";
title.style.color = t.ink;
title.style.fontSize = "22px";
title.style.fontWeight = "600";
title.style.textAlign = "center";
title.style.marginBottom = "14px";
container.appendChild(title);

const body = document.createElement("div");
body.style.display = "flex";
body.style.flex = "1";
body.style.minHeight = "0";
container.appendChild(body);

const yAxisLabel = document.createElement("div");
yAxisLabel.textContent = MPG;
yAxisLabel.style.color = t.ink;
yAxisLabel.style.fontSize = "16px";
yAxisLabel.style.writingMode = "vertical-rl";
yAxisLabel.style.transform = "rotate(180deg)";
yAxisLabel.style.display = "flex";
yAxisLabel.style.alignItems = "center";
yAxisLabel.style.justifyContent = "center";
yAxisLabel.style.padding = "0 8px";
body.appendChild(yAxisLabel);

const gridArea = document.createElement("div");
gridArea.style.display = "flex";
gridArea.style.flexDirection = "column";
gridArea.style.flex = "1";
gridArea.style.minWidth = "0";
body.appendChild(gridArea);

// Column strip labels (top), with a trailing spacer matching the row-label column
const colHeaderRow = document.createElement("div");
colHeaderRow.style.display = "flex";
colHeaderRow.style.gap = "6px";
for (const drivetrain of drivetrains) {
  const cell = document.createElement("div");
  cell.textContent = `${DRIVETRAIN}: ${drivetrain}`;
  cell.style.flex = "1";
  cell.style.textAlign = "center";
  cell.style.color = t.ink;
  cell.style.fontSize = "15px";
  cell.style.fontWeight = "600";
  cell.style.background = t.elevatedBg;
  cell.style.borderRadius = "6px";
  cell.style.padding = "5px 6px";
  cell.style.marginBottom = "6px";
  colHeaderRow.appendChild(cell);
}
const colHeaderSpacer = document.createElement("div");
colHeaderSpacer.style.width = "32px";
colHeaderSpacer.style.flexShrink = "0";
colHeaderRow.appendChild(colHeaderSpacer);
gridArea.appendChild(colHeaderRow);

const rowsWrap = document.createElement("div");
rowsWrap.style.display = "flex";
rowsWrap.style.flexDirection = "column";
rowsWrap.style.flex = "1";
rowsWrap.style.minHeight = "0";
rowsWrap.style.gap = "6px";
gridArea.appendChild(rowsWrap);

vehicleClasses.forEach((vehicleClass, rowIdx) => {
  const rowDiv = document.createElement("div");
  rowDiv.style.display = "flex";
  rowDiv.style.flex = "1";
  rowDiv.style.minHeight = "0";
  rowDiv.style.gap = "6px";

  drivetrains.forEach((drivetrain, colIdx) => {
    const cellWrap = document.createElement("div");
    cellWrap.style.position = "relative";
    cellWrap.style.flex = "1";
    cellWrap.style.minWidth = "0";
    cellWrap.style.background = t.elevatedBg;
    cellWrap.style.border = `1px solid ${t.grid}`;
    cellWrap.style.borderRadius = "8px";
    cellWrap.style.overflow = "hidden";

    const canvas = document.createElement("canvas");
    cellWrap.appendChild(canvas);
    rowDiv.appendChild(cellWrap);

    const points = rows
      .filter((d) => d[VEHICLE_CLASS] === vehicleClass && d[DRIVETRAIN] === drivetrain)
      .map((d) => ({ x: d[ENGINE], y: d[MPG] }));
    const isLeftCol = colIdx === 0;
    const isBottomRow = rowIdx === vehicleClasses.length - 1;
    const fit = linearRegression(points);
    const fitMin = Math.min(...points.map((p) => p.x));
    const fitMax = Math.max(...points.map((p) => p.x));
    const trendLine = fit
      ? [
          { x: fitMin, y: fit.slope * fitMin + fit.intercept },
          { x: fitMax, y: fit.slope * fitMax + fit.intercept },
        ]
      : [];

    new Chart(canvas, {
      type: "scatter",
      data: {
        datasets: [
          {
            label: "points",
            data: points,
            backgroundColor: `${t.palette[0]}B3`,
            pointRadius: 4,
            pointHoverRadius: 5,
            order: 1,
          },
          {
            type: "line",
            label: "trend",
            data: trendLine,
            borderColor: t.inkSoft,
            borderWidth: 1.5,
            borderDash: [6, 4],
            pointRadius: 0,
            pointHoverRadius: 0,
            fill: false,
            tension: 0,
            order: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: {
          legend: { display: false },
          title: { display: false },
          tooltip: {
            filter: (item) => item.datasetIndex === 0,
            callbacks: {
              title: () => `${vehicleClass} · ${drivetrain}`,
              label: (ctx) =>
                `${ctx.parsed.x.toFixed(1)}L → ${ctx.parsed.y.toFixed(1)} mpg`,
            },
          },
        },
        scales: {
          x: {
            min: X_MIN,
            max: X_MAX,
            ticks: {
              display: isBottomRow,
              color: t.inkSoft,
              font: { size: 14 },
              stepSize: 1,
            },
            grid: { color: t.grid },
            afterFit: (scale) => {
              scale.height = X_AXIS_HEIGHT;
            },
          },
          y: {
            min: Y_MIN,
            max: Y_MAX,
            ticks: {
              // Kept displayed everywhere (transparent on inner panels) so Chart.js
              // reserves the same top padding for half a tick label in every panel
              display: true,
              color: isLeftCol ? t.inkSoft : "transparent",
              font: { size: 14 },
              stepSize: Y_STEP,
            },
            grid: { color: t.grid },
            afterFit: (scale) => {
              scale.width = Y_AXIS_WIDTH;
            },
          },
        },
      },
    });
  });

  const rowLabel = document.createElement("div");
  rowLabel.textContent = `${VEHICLE_CLASS}: ${vehicleClass}`;
  rowLabel.style.width = "32px";
  rowLabel.style.flexShrink = "0";
  rowLabel.style.display = "flex";
  rowLabel.style.alignItems = "center";
  rowLabel.style.justifyContent = "center";
  rowLabel.style.writingMode = "vertical-rl";
  rowLabel.style.color = t.ink;
  rowLabel.style.fontSize = "15px";
  rowLabel.style.fontWeight = "600";
  rowLabel.style.background = t.elevatedBg;
  rowLabel.style.borderRadius = "6px";
  rowDiv.appendChild(rowLabel);

  rowsWrap.appendChild(rowDiv);
});

const xAxisLabel = document.createElement("div");
xAxisLabel.textContent = ENGINE;
xAxisLabel.style.color = t.ink;
xAxisLabel.style.fontSize = "16px";
xAxisLabel.style.textAlign = "center";
xAxisLabel.style.marginTop = "10px";
gridArea.appendChild(xAxisLabel);

// Figure-level key for the dashed per-panel line
const key = document.createElement("div");
key.style.display = "flex";
key.style.alignItems = "center";
key.style.justifyContent = "center";
key.style.gap = "10px";
key.style.marginTop = "6px";
key.style.color = t.ink;
key.style.fontSize = "16px";
const keyLine = document.createElement("div");
keyLine.style.width = "40px";
keyLine.style.borderTop = `2px dashed ${t.inkSoft}`;
key.appendChild(keyLine);
key.appendChild(document.createTextNode("Linear fit per panel"));
gridArea.appendChild(key);
