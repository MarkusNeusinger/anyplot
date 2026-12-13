// anyplot.ai
// line-growth-percentile: Pediatric Growth Chart with Percentile Curves
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AGE = "age_months";  // role: age_months
// Percentile columns, lowest to highest
const PERCENTILE = ["percentile_3", "percentile_10", "percentile_25", "percentile_50", "percentile_75", "percentile_90", "percentile_97"];  // role: percentile_
const PATIENT_AGE = "patient_age";  // role: patient_age
const PATIENT_VALUE = "patient_value";  // role: patient_value
const MEASUREMENT = "Weight (kg)";  // role: measurement

// Data: approximate WHO weight-for-age reference curves for boys (kg), every 3 months,
// and a boy tracking around the 65th percentile at well-child visits (null = no visit)
const refRows = [
  [0, 2.5, 2.8, 3.0, 3.3, 3.7, 4.0, 4.3],
  [3, 4.9, 5.3, 5.7, 6.2, 6.7, 7.2, 7.7],
  [6, 6.4, 6.9, 7.4, 7.9, 8.5, 9.1, 9.7],
  [9, 7.5, 8.0, 8.6, 9.2, 9.9, 10.5, 11.2],
  [12, 8.2, 8.8, 9.5, 10.2, 10.9, 11.6, 12.3],
  [15, 8.8, 9.4, 10.1, 10.9, 11.7, 12.4, 13.2],
  [18, 9.2, 9.9, 10.7, 11.5, 12.4, 13.2, 14.0],
  [21, 9.6, 10.3, 11.1, 12.0, 12.9, 13.8, 14.7],
  [24, 10.0, 10.8, 11.5, 12.5, 13.4, 14.3, 15.3],
  [27, 10.3, 11.1, 12.0, 13.0, 14.0, 15.0, 16.0],
  [30, 10.7, 11.5, 12.4, 13.4, 14.5, 15.5, 16.5],
  [33, 11.0, 11.9, 12.8, 13.9, 15.0, 16.1, 17.2],
  [36, 11.3, 12.2, 13.2, 14.4, 15.6, 16.7, 17.9],
];
const patientValues = [3.5, null, 8.2, 9.8, 11.0, 11.9, 12.6, null, 13.8, null, 15.2, null, 16.0];
const data = refRows.map(([age, p3, p10, p25, p50, p75, p90, p97], i) => ({
  [AGE]: age,
  [PERCENTILE[0]]: p3,
  [PERCENTILE[1]]: p10,
  [PERCENTILE[2]]: p25,
  [PERCENTILE[3]]: p50,
  [PERCENTILE[4]]: p75,
  [PERCENTILE[5]]: p90,
  [PERCENTILE[6]]: p97,
  [PATIENT_AGE]: patientValues[i] == null ? null : age,
  [PATIENT_VALUE]: patientValues[i],
}));

// Plot: reads only data and the constants above
const ages = data.map((d) => d[AGE]);
const ageLabels = ages.map(String);
const col = (name) => data.map((d) => d[name]);
const refP3 = col(PERCENTILE[0]);
const refP10 = col(PERCENTILE[1]);
const refP25 = col(PERCENTILE[2]);
const refP50 = col(PERCENTILE[3]);
const refP75 = col(PERCENTILE[4]);
const refP90 = col(PERCENTILE[5]);
const refP97 = col(PERCENTILE[6]);

// Stacking differences (each band = upper minus lower percentile)
const diff = (u, l) => u.map((v, i) => +(v - l[i]).toFixed(2));
const band3_10  = diff(refP10, refP3);
const band10_25 = diff(refP25, refP10);
const band25_75 = diff(refP75, refP25);
const band75_90 = diff(refP90, refP75);
const band90_97 = diff(refP97, refP90);

// Patient measurements aligned to the reference age grid (null = no visit that month)
const patientData = data.map((d) => (d[PATIENT_AGE] == null ? null : d[PATIENT_VALUE]));

// Weight axis tops out just above the highest curve, on a 2 kg grid
const yMax = Math.ceil((Math.max(...refP97) * 1.1) / 2) * 2;

const boyBlue = "#4467A3";

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "line-growth-percentile · javascript · echarts · anyplot.ai",
    subtext: "WHO Weight-for-Age Reference  ·  Boys 0–36 Months",
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },

  legend: {
    data: ["Patient (Boy, 2024)", "50th Percentile (Median)"],
    bottom: 16,
    itemGap: 40,
    textStyle: { color: t.inkSoft, fontSize: 15 },
  },

  grid: { left: 90, right: 120, top: 100, bottom: 120 },

  xAxis: {
    type: "category",
    data: ageLabels,
    name: "Age (months)",
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    name: MEASUREMENT,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    max: yMax,
    interval: 2,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    // ── Stacked band fills (bottom to top) ──────────────────────────────────
    // Base: invisible fill from 0 to P3
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: refP3, symbol: "none", smooth: true,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "transparent" },
    },
    // P3–P10 (outer lower band — moderate fill)
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band3_10, symbol: "none", smooth: true,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.45)" },
    },
    // P10–P25
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band10_25, symbol: "none", smooth: true,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.28)" },
    },
    // P25–P75 (lightest — the normal range)
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band25_75, symbol: "none", smooth: true,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.13)" },
    },
    // P75–P90
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band75_90, symbol: "none", smooth: true,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.28)" },
    },
    // P90–P97 (outer upper band — moderate fill)
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band90_97, symbol: "none", smooth: true,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.45)" },
    },

    // ── Percentile reference lines ───────────────────────────────────────────
    {
      type: "line", name: "P3", silent: true, legendHoverLink: false,
      data: refP3, symbol: "none", smooth: true,
      lineStyle: { color: boyBlue, width: 1, opacity: 0.55, type: "dashed" },
      endLabel: { show: true, formatter: () => "P3",
                  color: boyBlue, fontSize: 14, opacity: 0.9 },
    },
    {
      type: "line", name: "P10", silent: true, legendHoverLink: false,
      data: refP10, symbol: "none", smooth: true,
      lineStyle: { color: boyBlue, width: 1, opacity: 0.55 },
      endLabel: { show: true, formatter: () => "P10",
                  color: boyBlue, fontSize: 14, opacity: 0.9 },
    },
    {
      type: "line", name: "P25", silent: true, legendHoverLink: false,
      data: refP25, symbol: "none", smooth: true,
      lineStyle: { color: boyBlue, width: 1.5, opacity: 0.65 },
      endLabel: { show: true, formatter: () => "P25",
                  color: boyBlue, fontSize: 14, opacity: 0.9 },
    },
    // P50 median — thicker, shown in legend
    {
      type: "line", name: "50th Percentile (Median)", silent: true,
      data: refP50, symbol: "none", smooth: true,
      lineStyle: { color: boyBlue, width: 3 },
      itemStyle: { color: boyBlue },
      endLabel: { show: true, formatter: () => "P50",
                  color: boyBlue, fontSize: 14, fontWeight: "bold" },
    },
    {
      type: "line", name: "P75", silent: true, legendHoverLink: false,
      data: refP75, symbol: "none", smooth: true,
      lineStyle: { color: boyBlue, width: 1.5, opacity: 0.65 },
      endLabel: { show: true, formatter: () => "P75",
                  color: boyBlue, fontSize: 14, opacity: 0.9 },
    },
    {
      type: "line", name: "P90", silent: true, legendHoverLink: false,
      data: refP90, symbol: "none", smooth: true,
      lineStyle: { color: boyBlue, width: 1, opacity: 0.55 },
      endLabel: { show: true, formatter: () => "P90",
                  color: boyBlue, fontSize: 14, opacity: 0.9 },
    },
    {
      type: "line", name: "P97", silent: true, legendHoverLink: false,
      data: refP97, symbol: "none", smooth: true,
      lineStyle: { color: boyBlue, width: 1, opacity: 0.55, type: "dashed" },
      endLabel: { show: true, formatter: () => "P97",
                  color: boyBlue, fontSize: 14, opacity: 0.9 },
    },

    // ── Patient trajectory — Imprint position 1 (always first categorical) ──
    {
      type: "line",
      name: "Patient (Boy, 2024)",
      data: patientData,
      connectNulls: true,
      symbol: "circle",
      symbolSize: 12,
      lineStyle: { color: t.palette[0], width: 3 },
      itemStyle: {
        color: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 2,
      },
    },
  ],
});
