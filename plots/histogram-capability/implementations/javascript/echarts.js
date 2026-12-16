// anyplot.ai
// histogram-capability: Process Capability Plot with Specification Limits
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MEASUREMENT = "Shaft Diameter (mm)";  // role: measurement
const LSL_COL = "Lower spec limit (mm)";  // role: lsl
const USL_COL = "Upper spec limit (mm)";  // role: usl
const TARGET_COL = "Target (mm)";  // role: target

// Data: replace this block with your own records, one object per row
// Deterministic LCG (seed 42) — no seeded RNG in browser
let _seed = 42;
function rand() {
  _seed = (_seed * 1664525 + 1013904223) & 0xffffffff;
  return (_seed >>> 0) / 0x100000000;
}
function randNorm(mu, s) {
  const u1 = Math.max(rand(), 1e-12);
  return mu + s * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * rand());
}
// 200 shaft diameters from a slightly off-center, capable process
const data = Array.from({ length: 200 }, () => ({
  [MEASUREMENT]: randNorm(10.002, 0.0085),
  [LSL_COL]: 9.95,
  [USL_COL]: 10.05,
  [TARGET_COL]: 10.0,
}));

// Plot: reads only data and the constants above
const meas = data.map((d) => d[MEASUREMENT]);
const N = meas.length;
const LSL = data[0][LSL_COL];
const USL = data[0][USL_COL];
const TARGET = data[0][TARGET_COL];

// Sample statistics
const mu = meas.reduce((a, b) => a + b, 0) / N;
const sigma = Math.sqrt(meas.reduce((a, v) => a + (v - mu) ** 2, 0) / (N - 1));
const cp  = (USL - LSL) / (6 * sigma);
const cpk = Math.min((USL - mu) / (3 * sigma), (mu - LSL) / (3 * sigma));

// Histogram: 20 bins over an axis that spans both limits (and the data) with a margin
const N_BINS = 20;
const margin = 0.4 * (USL - LSL);
const X_LO = Math.round(Math.min(LSL - margin, Math.min(...meas)) * 1000) / 1000;
const X_HI = Math.round(Math.max(USL + margin, Math.max(...meas)) * 1000) / 1000;
const BW = (X_HI - X_LO) / N_BINS;
const counts = new Array(N_BINS).fill(0);
meas.forEach(v => {
  const i = Math.floor((v - X_LO) / BW);
  if (i >= 0 && i < N_BINS) counts[i]++;
});
const barData = counts.map((c, i) => [X_LO + (i + 0.5) * BW, c]);

// Fitted normal PDF curve, scaled to match count axis
const curve = [];
for (let i = 0; i <= 400; i++) {
  const x = X_LO + (i / 400) * (X_HI - X_LO);
  const pdf = Math.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * Math.sqrt(2 * Math.PI));
  curve.push([x, pdf * N * BW]);
}

const yMax = Math.ceil(Math.max(...counts, ...curve.map(d => d[1])) * 1.25);

// Bar width: grid width / N_BINS, floored so neighbouring bars meet without overlapping
const GRID_LEFT = 90, GRID_RIGHT = 80;
const BAR_WIDTH = Math.floor((window.ANYPLOT_SIZE.width - GRID_LEFT - GRID_RIGHT) / N_BINS);

const chart = echarts.init(document.getElementById("container"));

const TITLE = "histogram-capability · javascript · echarts · anyplot.ai";
const titleSize = Math.max(11, Math.round(22 * Math.min(1, 67 / TITLE.length)));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: TITLE,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: titleSize, fontWeight: "normal" }
  },

  grid: { left: GRID_LEFT, right: GRID_RIGHT, top: 100, bottom: 110 },

  xAxis: {
    type: "value",
    min: X_LO,
    max: X_HI,
    interval: 0.02,
    name: MEASUREMENT,
    nameLocation: "middle",
    nameGap: 52,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: v => v.toFixed(2)
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
    axisTick: { lineStyle: { color: t.inkSoft } }
  },

  yAxis: {
    type: "value",
    name: "Count",
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    max: yMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
    axisTick: { show: false }
  },

  legend: {
    data: [
      { name: "Measurements", icon: "roundRect" },
      { name: "Normal Fit", icon: "path://M0,40 L100,40 L100,60 L0,60 Z" }
    ],
    bottom: 14,
    left: "center",
    orient: "horizontal",
    itemGap: 30,
    textStyle: { color: t.inkSoft, fontSize: 16 }
  },

  // Cp / Cpk annotation box (upper-right — data sparse beyond USL)
  graphic: [{
    type: "group",
    right: 84,
    top: 108,
    children: [
      {
        type: "rect",
        shape: { width: 158, height: 78, r: 4 },
        style: { fill: t.elevatedBg, stroke: t.grid, lineWidth: 1 }
      },
      // Brand green left-border accent
      {
        type: "rect",
        shape: { x: 0, y: 0, width: 4, height: 78, r: [4, 0, 0, 4] },
        style: { fill: t.palette[0], lineWidth: 0 }
      },
      // "Cp" label in brand green
      {
        type: "text",
        top: 14,
        left: 18,
        style: {
          text: "Cp",
          font: "bold 16px 'Helvetica Neue', Arial, sans-serif",
          fill: t.palette[0]
        }
      },
      // Cp numeric value in ink
      {
        type: "text",
        top: 14,
        left: 62,
        style: {
          text: "= " + cp.toFixed(2),
          font: "bold 16px 'Helvetica Neue', Arial, sans-serif",
          fill: t.ink
        }
      },
      // "Cpk" label in brand green
      {
        type: "text",
        top: 44,
        left: 18,
        style: {
          text: "Cpk",
          font: "bold 16px 'Helvetica Neue', Arial, sans-serif",
          fill: t.palette[0]
        }
      },
      // Cpk numeric value in ink
      {
        type: "text",
        top: 44,
        left: 62,
        style: {
          text: "= " + cpk.toFixed(2),
          font: "bold 16px 'Helvetica Neue', Arial, sans-serif",
          fill: t.ink
        }
      }
    ]
  }],

  series: [
    {
      name: "Measurements",
      type: "bar",
      data: barData,
      barWidth: BAR_WIDTH,
      itemStyle: { color: t.palette[0] },
      markLine: {
        symbol: ["none", "none"],
        silent: true,
        label: {
          show: true,
          fontSize: 15,
          fontWeight: "bold",
          formatter: params => params.name
        },
        data: [
          {
            name: "LSL",
            xAxis: LSL,
            lineStyle: { color: t.palette[4], type: "dashed", width: 2.5 },
            label: { color: t.palette[4], position: "insideEndTop" }
          },
          {
            name: "USL",
            xAxis: USL,
            lineStyle: { color: t.palette[4], type: "dashed", width: 2.5 },
            label: { color: t.palette[4], position: "insideEndTop" }
          },
          {
            name: "Target",
            xAxis: TARGET,
            lineStyle: { color: t.inkSoft, type: "dashed", width: 2 },
            label: { color: t.inkSoft, position: "insideEndTop" }
          }
        ]
      }
    },
    {
      name: "Normal Fit",
      type: "line",
      data: curve,
      symbol: "none",
      lineStyle: { color: t.palette[2], width: 2.5 },
      itemStyle: { color: t.palette[2] },
      z: 10
    }
  ]
});
