// anyplot.ai
// spc-xbar-r: Statistical Process Control Chart (X-bar/R)
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Constants: control chart factors for subgroups of n = 5
const A2 = 0.577, D3 = 0, D4 = 2.115;

// Columns: set these to your data's column names
const SAMPLE = "Sample Number";  // role: sample_id
const MEAN = "Mean (mm)";  // role: sample_mean
const RANGE = "Range (mm)";  // role: sample_range
const UCL = "UCL";  // role: ucl
const LCL = "LCL";  // role: lcl
const CENTER = "CL";  // role: center_line

// Data: replace this block with your own records, one object per row
// (shaft diameter of a CNC machining process, 25 subgroups of n = 5)
const data = [
  [49.82, 0.92], [50.15, 1.15], [49.97, 1.08], [50.31, 1.32], [49.65, 0.87],
  [50.08, 1.21], [50.24, 0.95], [49.78, 1.44], [50.43, 1.18], [50.12, 0.76],
  [49.88, 1.35], [50.76, 1.09], [49.71, 2.61], [50.19, 0.88], [49.95, 1.22],
  [50.38, 1.47], [49.56, 1.03], [50.11, 0.91], [49.83, 1.28], [50.22, 1.16],
  [50.64, 1.08], [49.25, 1.39], [50.18, 0.84], [49.91, 1.25], [50.03, 1.10],
].map(([mean, range], i) => ({ [SAMPLE]: i + 1, [MEAN]: mean, [RANGE]: range }));
// X-bar limits per row: X-bar-bar ± A2·R-bar
const grandMean = data.reduce((s, d) => s + d[MEAN], 0) / data.length;
const meanRange = data.reduce((s, d) => s + d[RANGE], 0) / data.length;
data.forEach((d) => {
  d[CENTER] = grandMean;
  d[UCL] = grandMean + A2 * meanRange;
  d[LCL] = grandMean - A2 * meanRange;
});

// Plot: reads only data and the constants above
const xbarBar = data[0][CENTER];
const rBar = data.reduce((s, d) => s + d[RANGE], 0) / data.length;

const UCL_x = data[0][UCL];
const LCL_x = data[0][LCL];
const UWL_x = xbarBar + (2 / 3) * A2 * rBar; // +2σ warning
const LWL_x = xbarBar - (2 / 3) * A2 * rBar; // -2σ warning
const UCL_r = D4 * rBar;
const LCL_r = D3 * rBar;

const samples = data.map((d) => d[SAMPLE]);
const means = data.map((d) => d[MEAN]);
const ranges = data.map((d) => d[RANGE]);

// Points beyond the control limits get a red overlay
const xbarOOC = data.flatMap((d, i) => (d[MEAN] > UCL_x || d[MEAN] < LCL_x ? [[i, d[MEAN]]] : []));
const rOOC = data.flatMap((d, i) => (d[RANGE] > UCL_r || d[RANGE] < LCL_r ? [[i, d[RANGE]]] : []));

// Axis limits from the data and the control limits
const xLo = Math.min(...means, LCL_x), xHi = Math.max(...means, UCL_x);
const rHi = Math.max(...ranges, UCL_r);

const limitLabel = (name, v, color) => ({ formatter: `${name}=${v.toFixed(3)}`, color, fontSize: 14 });

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: [
    {
      text: "spc-xbar-r · javascript · echarts · anyplot.ai",
      left: "center",
      top: 16,
      textStyle: { color: t.ink, fontSize: 24, fontWeight: "bold" },
    },
    {
      text: "X-bar Chart  —  Shaft Diameter (CNC Machining, n = 5)",
      left: 90,
      top: 60,
      textStyle: { color: t.ink, fontSize: 16, fontWeight: "normal" },
    },
    {
      text: "R Chart  —  Sample Range",
      left: 90,
      top: "50%",
      textStyle: { color: t.ink, fontSize: 16, fontWeight: "normal" },
    },
  ],

  grid: [
    { left: 90, right: 160, top: 92, bottom: "52%" },
    { left: 90, right: 160, top: "54%", bottom: 70 },
  ],

  xAxis: [
    {
      gridIndex: 0,
      type: "category",
      data: samples,
      axisLabel: { show: false },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    {
      gridIndex: 1,
      type: "category",
      data: samples,
      name: SAMPLE,
      nameLocation: "middle",
      nameGap: 40,
      nameTextStyle: { color: t.inkSoft, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
  ],

  yAxis: [
    {
      gridIndex: 0,
      type: "value",
      name: MEAN,
      nameLocation: "middle",
      nameGap: 58,
      nameTextStyle: { color: t.inkSoft, fontSize: 16 },
      min: Math.floor((xLo - 0.05) * 5) / 5,
      max: Math.ceil((xHi + 0.05) * 5) / 5,
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toFixed(1) },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      gridIndex: 1,
      type: "value",
      name: RANGE,
      nameLocation: "middle",
      nameGap: 58,
      nameTextStyle: { color: t.inkSoft, fontSize: 16 },
      min: 0,
      max: Math.ceil(rHi * 1.1 * 2) / 2,
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toFixed(1) },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
  ],

  series: [
    // X-bar line with control limit markLines
    {
      name: "X-bar",
      type: "line",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: means,
      symbol: "circle",
      symbolSize: 9,
      lineStyle: { color: t.palette[0], width: 2.5 },
      itemStyle: { color: t.palette[0] },
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: true, position: "end", fontSize: 14 },
        data: [
          {
            yAxis: UCL_x,
            label: limitLabel(UCL, UCL_x, t.palette[4]),
            lineStyle: { color: t.palette[4], type: "dashed", width: 2 },
          },
          {
            yAxis: LCL_x,
            label: limitLabel(LCL, LCL_x, t.palette[4]),
            lineStyle: { color: t.palette[4], type: "dashed", width: 2 },
          },
          {
            yAxis: xbarBar,
            label: limitLabel(CENTER, xbarBar, t.ink),
            lineStyle: { color: t.ink, type: "solid", width: 2 },
          },
          {
            yAxis: UWL_x,
            label: { formatter: "+2σ", color: t.palette[2], fontSize: 14 },
            lineStyle: { color: t.palette[2], type: "dashed", width: 1.5, opacity: 0.85 },
          },
          {
            yAxis: LWL_x,
            label: { formatter: "−2σ", color: t.palette[2], fontSize: 14 },
            lineStyle: { color: t.palette[2], type: "dashed", width: 1.5, opacity: 0.85 },
          },
        ],
      },
    },
    // X-bar out-of-control points (red scatter overlay)
    {
      type: "scatter",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: xbarOOC,
      symbolSize: 14,
      symbol: "circle",
      itemStyle: { color: t.palette[4] },
      z: 10,
    },
    // R chart line with control limit markLines
    {
      name: "Range",
      type: "line",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: ranges,
      symbol: "circle",
      symbolSize: 9,
      lineStyle: { color: t.palette[0], width: 2.5 },
      itemStyle: { color: t.palette[0] },
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: true, position: "end", fontSize: 14 },
        data: [
          {
            yAxis: UCL_r,
            label: limitLabel(UCL, UCL_r, t.palette[4]),
            lineStyle: { color: t.palette[4], type: "dashed", width: 2 },
          },
          {
            yAxis: LCL_r,
            label: limitLabel(LCL, LCL_r, t.palette[4]),
            lineStyle: { color: t.palette[4], type: "dashed", width: 2 },
          },
          {
            yAxis: rBar,
            label: limitLabel(CENTER, rBar, t.ink),
            lineStyle: { color: t.ink, type: "solid", width: 2 },
          },
        ],
      },
    },
    // R chart out-of-control points (red scatter overlay)
    {
      type: "scatter",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: rOOC,
      symbolSize: 14,
      symbol: "circle",
      itemStyle: { color: t.palette[4] },
      z: 10,
    },
  ],
});
