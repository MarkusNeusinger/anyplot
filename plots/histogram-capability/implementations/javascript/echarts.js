// anyplot.ai
// histogram-capability: Process Capability Plot with Specification Limits
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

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

// Round a raw step up to 1, 2 or 5 times a power of ten
function niceStep(raw) {
  const p = 10 ** Math.floor(Math.log10(raw));
  const f = raw / p;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
}

// Bins of about half a standard deviation, an even number across the limits so LSL, target and USL are edges
const halfSigmaBins = Number.isFinite(sigma) && sigma > 0 ? Math.round((2 * (USL - LSL)) / sigma) : 24;
const N_BINS = 2 * Math.max(4, Math.min(30, Math.round(halfSigmaBins / 2)));
const BW = (USL - LSL) / N_BINS;
const margin = 0.4 * (USL - LSL);
const X_LO = Math.round(Math.min(LSL - margin, Math.min(...meas)) * 1000) / 1000;
const X_HI = Math.round(Math.max(USL + margin, Math.max(...meas)) * 1000) / 1000;
const X_STEP = niceStep((X_HI - X_LO) / 9);

const binOf = (v) => Math.floor((v - LSL) / BW + 1e-9);
const binIdx = meas.map(binOf);
const firstBin = Math.min(...binIdx);
const lastBin = Math.max(...binIdx);
const counts = new Array(lastBin - firstBin + 1).fill(0);
binIdx.forEach((i) => counts[i - firstBin]++);
// [lower edge, upper edge, count] per bar
const barData = counts.map((c, k) => [LSL + (firstBin + k) * BW, LSL + (firstBin + k + 1) * BW, c]);

// Fitted normal PDF curve, scaled by N x bar width so it follows the bar outline
const curve = [];
if (Number.isFinite(sigma) && sigma > 0) {
  for (let i = 0; i <= 400; i++) {
    const x = X_LO + (i / 400) * (X_HI - X_LO);
    const pdf = Math.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * Math.sqrt(2 * Math.PI));
    curve.push([x, pdf * N * BW]);
  }
}

// Count axis ends on a round number above the tallest bar (and the curve peak)
const peak = Math.max(...counts, ...curve.map((d) => d[1]));
const Y_STEP = niceStep((peak * 1.15) / 5);
const yMax = (Math.floor(peak / Y_STEP) + 1) * Y_STEP;
const fmtIndex = (v) => (Number.isFinite(v) ? v.toFixed(2) : "n/a");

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

  tooltip: {
    trigger: "item",
    formatter: (p) =>
      p.seriesName === "Measurements"
        ? `${p.value[0].toFixed(4)} – ${p.value[1].toFixed(4)} mm<br/>Count: <b>${p.value[2]}</b>`
        : `${p.seriesName}`
  },

  grid: { left: 90, right: 80, top: 100, bottom: 110 },

  xAxis: {
    type: "value",
    min: X_LO,
    max: X_HI,
    interval: X_STEP,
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
    min: 0,
    max: yMax,
    interval: Y_STEP,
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
          text: "= " + fmtIndex(cp),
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
          text: "= " + fmtIndex(cpk),
          font: "bold 16px 'Helvetica Neue', Arial, sans-serif",
          fill: t.ink
        }
      }
    ]
  }],

  series: [
    {
      name: "Measurements",
      type: "custom",
      data: barData,
      encode: { x: [0, 1], y: 2 },
      itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 1 },
      renderItem: (params, api) => {
        const lo = api.coord([api.value(0), 0]);
        const hi = api.coord([api.value(1), api.value(2)]);
        return {
          type: "rect",
          shape: { x: lo[0], y: hi[1], width: hi[0] - lo[0], height: lo[1] - hi[1] },
          style: api.style()
        };
      }
    },
    {
      // Carries the reference lines, so hiding the bars from the legend leaves them in place
      name: "Limits",
      type: "line",
      data: [],
      markLine: {
        symbol: ["none", "none"],
        silent: true,
        label: {
          show: true,
          fontSize: 15,
          fontWeight: "bold",
          formatter: (params) => params.name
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
