// anyplot.ai
// funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const NULL_EFFECT = 0; // no effect on the log odds ratio scale
const Z_95 = 1.96; // pseudo 95% confidence limits

// Columns: set these to your data's column names
const EFFECT = "Log Odds Ratio"; // role: effect_size
const SE = "Standard Error"; // role: std_error

// Data: replace this block with your own records, one object per row
// 18 RCTs comparing drug vs. placebo: log odds ratios and standard errors
const data = [
  [-0.41, 0.08], [-0.52, 0.09], [-0.44, 0.12], [-0.55, 0.13],
  [-0.39, 0.15], [-0.28, 0.16], [-0.48, 0.18], [-0.62, 0.20],
  [-0.35, 0.22], [-0.58, 0.25], [-0.33, 0.28], [-0.71, 0.30],
  [-0.19, 0.31], [-0.27, 0.35], [-0.12, 0.38], [-0.65, 0.40],
  [-0.22, 0.43], [-0.50, 0.45],
].map(([effect, se]) => ({ [EFFECT]: effect, [SE]: se }));

// Plot: reads only data and the constants above
const points = data.map((d) => [d[EFFECT], d[SE]]);

// Inverse-variance (fixed-effect) pooled estimate, also the precision weights
const weights = data.map((d) => 1 / (d[SE] * d[SE]));
const wMin = Math.min(...weights);
const wMax = Math.max(...weights);
const summaryEffect = data.reduce((s, d, i) => s + weights[i] * d[EFFECT], 0) / weights.reduce((a, b) => a + b, 0);
const summaryLabel = `Summary effect (${summaryEffect.toFixed(2)})`;

// Axis limits derived from the data and the funnel limits
const yMax = Math.ceil(Math.max(...data.map((d) => d[SE])) * 1.2 * 20) / 20;
const boundLeft = summaryEffect - Z_95 * yMax;
const boundRight = summaryEffect + Z_95 * yMax;
const xMin = Math.floor(Math.min(boundLeft, ...data.map((d) => d[EFFECT]), NULL_EFFECT) * 2) / 2;
const xMax = Math.ceil(Math.max(boundRight, ...data.map((d) => d[EFFECT]), NULL_EFFECT) * 2) / 2;

const LINE_ICON = "path://M0,5L40,5L40,9L0,9Z"; // thin bar as legend glyph for a solid line
const DASH_ICON = "path://M0,5L11,5L11,9L0,9ZM15,5L26,5L26,9L15,9ZM30,5L40,5L40,9L30,9Z"; // dashed bar for a dashed line

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "funnel-meta-analysis · javascript · echarts · anyplot.ai",
    subtext: `Drug vs. Placebo RCTs — ${data.length} studies`,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },

  legend: {
    data: [
      { name: "Studies", icon: "circle" },
      { name: summaryLabel, icon: LINE_ICON, itemStyle: { color: t.ink } },
      { name: "95% CI bounds", icon: DASH_ICON, itemStyle: { color: t.palette[2] } },
      { name: `Null effect (${NULL_EFFECT})`, icon: DASH_ICON, itemStyle: { color: t.inkSoft } },
    ],
    bottom: 20,
    left: "center",
    itemWidth: 22,
    itemHeight: 14,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },

  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink, fontSize: 13 },
    formatter: (params) => {
      if (params.seriesName !== "Studies") return "";
      const [es, se] = params.data;
      return `Study ${params.dataIndex + 1}<br/>LOR: ${es.toFixed(3)}<br/>SE: ${se.toFixed(3)}`;
    },
  },

  grid: { left: 100, right: 70, top: 115, bottom: 110 },

  xAxis: {
    type: "value",
    name: EFFECT,
    nameLocation: "center",
    nameGap: 48,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: xMin,
    max: xMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  yAxis: {
    type: "value",
    name: SE,
    nameLocation: "center",
    nameGap: 62,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    inverse: true,
    min: 0,
    max: yMax,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (val) => val.toFixed(2),
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    {
      name: "Studies",
      type: "scatter",
      data: points,
      symbolSize: (point) => {
        const w = 1 / (point[1] * point[1]);
        return 8 + ((w - wMin) / (wMax - wMin)) * 16;
      },
      itemStyle: {
        color: t.palette[0],
        opacity: 0.85,
        borderColor: t.pageBg,
        borderWidth: 1.5,
      },
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        label: { show: false },
        data: [
          // Null effect reference
          [
            { coord: [NULL_EFFECT, 0], lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 } },
            { coord: [NULL_EFFECT, yMax] },
          ],
          // Summary effect
          [
            { coord: [summaryEffect, 0], lineStyle: { color: t.ink, type: "solid", width: 2.5 } },
            { coord: [summaryEffect, yMax] },
          ],
          // Left funnel boundary (pseudo 95% CI)
          [
            { coord: [summaryEffect, 0], lineStyle: { color: t.palette[2], type: "dashed", width: 2, opacity: 0.8 } },
            { coord: [boundLeft, yMax] },
          ],
          // Right funnel boundary (pseudo 95% CI)
          [
            { coord: [summaryEffect, 0], lineStyle: { color: t.palette[2], type: "dashed", width: 2, opacity: 0.8 } },
            { coord: [boundRight, yMax] },
          ],
        ],
      },
    },
    // Dummy series used only for legend icons
    {
      name: summaryLabel,
      type: "line",
      data: [],
      lineStyle: { color: t.ink, type: "solid", width: 2.5 },
      symbolSize: 0,
      legendHoverLink: false,
    },
    {
      name: "95% CI bounds",
      type: "line",
      data: [],
      lineStyle: { color: t.palette[2], type: "dashed", width: 2 },
      symbolSize: 0,
      legendHoverLink: false,
    },
    {
      name: `Null effect (${NULL_EFFECT})`,
      type: "line",
      data: [],
      lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
      symbolSize: 0,
      legendHoverLink: false,
    },
  ],
});
