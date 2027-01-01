// anyplot.ai
// line-growth-percentile: Pediatric Growth Chart with Percentile Curves
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AGE = "age_months";  // role: age_months
// Percentile columns, lowest to highest
const PERCENTILE = ["percentile_3", "percentile_10", "percentile_25", "percentile_50", "percentile_75", "percentile_90", "percentile_97"];  // role: percentile_
const PATIENT_AGE = "patient_age";  // role: patient_age
const PATIENT_VALUE = "patient_value";  // role: patient_value
const MEASUREMENT = "Weight (kg)";  // role: measurement

// Data: synthetic WHO-style weight-for-age curves for boys (kg), one row per month 0-36,
// from one smooth formula: median grows as a log curve plus a linear term, and every
// percentile is median * exp(z * spread) with a spread that narrows then widens again.
// A boy tracking just below P90 at well-child visits (null = no visit)
const Z = [-1.8808, -1.2816, -0.6745, 0, 0.6745, 1.2816, 1.8808];
const medianAt = (m) => 3.3 + 1.779 * Math.log1p(m / 0.787) + 0.1156 * m;
const spreadAt = (m) => 0.1048 + 0.0392 * Math.exp(-m / 2.23) + 0.00046 * m;
const visits = { 0: 3.5, 6: 8.2, 9: 9.8, 12: 11.0, 15: 11.9, 18: 12.6, 24: 13.8, 30: 15.2, 36: 16.0 };
const data = Array.from({ length: 37 }, (_, age) => {
  const row = { [AGE]: age };
  PERCENTILE.forEach((name, k) => {
    row[name] = +(medianAt(age) * Math.exp(Z[k] * spreadAt(age))).toFixed(2);
  });
  row[PATIENT_AGE] = age in visits ? age : null;
  row[PATIENT_VALUE] = age in visits ? visits[age] : null;
  return row;
});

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
    subtext: "WHO-Style Weight-for-Age Reference (Synthetic)  ·  Boys 0–36 Months",
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },

  tooltip: {
    trigger: "item",
    backgroundColor: t.pageBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink, fontSize: 16 },
    formatter: (p) => `${p.seriesName}<br/>Age ${p.name} months: <b>${p.value} kg</b>`,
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
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 2 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft }, interval: 2 },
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
      data: refP3, symbol: "none", smooth: 1,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "transparent" },
    },
    // P3–P10 (outer lower band — moderate fill)
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band3_10, symbol: "none", smooth: 1,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.45)" },
    },
    // P10–P25
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band10_25, symbol: "none", smooth: 1,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.28)" },
    },
    // P25–P75 (lightest — the normal range)
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band25_75, symbol: "none", smooth: 1,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.13)" },
    },
    // P75–P90
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band75_90, symbol: "none", smooth: 1,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.28)" },
    },
    // P90–P97 (outer upper band — moderate fill)
    {
      type: "line", stack: "perc", silent: true, legendHoverLink: false,
      data: band90_97, symbol: "none", smooth: 1,
      lineStyle: { opacity: 0 },
      areaStyle: { color: "rgba(68,103,163,0.45)" },
    },

    // ── Percentile reference lines ───────────────────────────────────────────
    {
      type: "line", name: "P3", legendHoverLink: false,
      data: refP3, symbol: "none", smooth: 1,
      lineStyle: { color: boyBlue, width: 1, opacity: 0.55, type: "dashed" },
      endLabel: { show: true, formatter: () => "P3",
                  color: t.inkSoft, fontSize: 14, backgroundColor: t.pageBg, padding: [1, 3] },
    },
    {
      type: "line", name: "P10", legendHoverLink: false,
      data: refP10, symbol: "none", smooth: 1,
      lineStyle: { color: boyBlue, width: 1, opacity: 0.55 },
      endLabel: { show: true, formatter: () => "P10",
                  color: t.inkSoft, fontSize: 14, backgroundColor: t.pageBg, padding: [1, 3] },
    },
    {
      type: "line", name: "P25", legendHoverLink: false,
      data: refP25, symbol: "none", smooth: 1,
      lineStyle: { color: boyBlue, width: 1.5, opacity: 0.65 },
      endLabel: { show: true, formatter: () => "P25",
                  color: t.inkSoft, fontSize: 14, backgroundColor: t.pageBg, padding: [1, 3] },
    },
    // P50 median — thicker, shown in legend
    {
      type: "line", name: "50th Percentile (Median)",
      data: refP50, symbol: "none", smooth: 1,
      lineStyle: { color: boyBlue, width: 3 },
      itemStyle: { color: boyBlue },
      endLabel: { show: true, formatter: () => "P50",
                  color: t.ink, fontSize: 14, fontWeight: "bold", backgroundColor: t.pageBg, padding: [1, 3] },
    },
    {
      type: "line", name: "P75", legendHoverLink: false,
      data: refP75, symbol: "none", smooth: 1,
      lineStyle: { color: boyBlue, width: 1.5, opacity: 0.65 },
      endLabel: { show: true, formatter: () => "P75",
                  color: t.inkSoft, fontSize: 14, backgroundColor: t.pageBg, padding: [1, 3] },
    },
    {
      type: "line", name: "P90", legendHoverLink: false,
      data: refP90, symbol: "none", smooth: 1,
      lineStyle: { color: boyBlue, width: 1, opacity: 0.55 },
      endLabel: { show: true, formatter: () => "P90",
                  color: t.inkSoft, fontSize: 14, backgroundColor: t.pageBg, padding: [1, 3] },
    },
    {
      type: "line", name: "P97", legendHoverLink: false,
      data: refP97, symbol: "none", smooth: 1,
      lineStyle: { color: boyBlue, width: 1, opacity: 0.55, type: "dashed" },
      endLabel: { show: true, formatter: () => "P97",
                  color: t.inkSoft, fontSize: 14, backgroundColor: t.pageBg, padding: [1, 3] },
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
