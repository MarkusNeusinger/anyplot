// anyplot.ai
// line-arrhenius: Arrhenius Plot for Reaction Kinetics
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const R_GAS = 8.314;  // J/(mol·K)

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (K)";  // role: temperature_K
const RATE = "Rate constant k (s⁻¹)";  // role: rate_constant_k

// Data: first-order thermal decomposition of hydrogen peroxide (H₂O₂ → H₂O + ½O₂),
// deterministic scatter standing in for measurement noise
const EA_TRUE = 95000;  // J/mol
const LN_A = 27.0;  // ln of the pre-exponential factor in s⁻¹
const temps_K = [300, 325, 350, 375, 400, 425, 450, 475, 500, 525, 550];
const noise = [0.12, -0.08, 0.15, -0.11, 0.09, 0.07, -0.13, 0.10, -0.06, 0.14, -0.09];
const data = temps_K.map((T, i) => ({
  [TEMPERATURE]: T,
  [RATE]: Math.exp(LN_A - EA_TRUE / (R_GAS * T) + noise[i]),
}));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[TEMPERATURE] != null && d[RATE] != null && d[RATE] > 0);
const inv_T = rows.map((d) => 1 / d[TEMPERATURE]);
const ln_k = rows.map((d) => Math.log(d[RATE]));

// Linear regression: ln(k) = slope * (1/T) + intercept  (slope = -Ea/R)
const n = inv_T.length;
const sx = inv_T.reduce((a, b) => a + b, 0);
const sy = ln_k.reduce((a, b) => a + b, 0);
const sxy = inv_T.reduce((a, xi, i) => a + xi * ln_k[i], 0);
const sx2 = inv_T.reduce((a, xi) => a + xi * xi, 0);
const slope = (n * sxy - sx * sy) / (n * sx2 - sx * sx);
const intercept = (sy - slope * sx) / n;

// R² coefficient of determination
const y_mean = sy / n;
const ss_res = ln_k.reduce((a, yi, i) => a + (yi - (slope * inv_T[i] + intercept)) ** 2, 0);
const ss_tot = ln_k.reduce((a, yi) => a + (yi - y_mean) ** 2, 0);
const r_sq = (1 - ss_res / ss_tot).toFixed(4);

// Extracted activation energy from Arrhenius slope: slope = -Ea/R
const Ea_kJ = (-slope * R_GAS / 1000).toFixed(1);
const Ea_over_R = (-slope).toFixed(0);

// Regression line (51 points for smooth rendering, extended beyond data range)
const x_lo = Math.min(...inv_T) * 0.995;
const x_hi = Math.max(...inv_T) * 1.005;
const line_data = Array.from({ length: 51 }, (_, i) => {
  const x = x_lo + (x_hi - x_lo) * i / 50;
  return [x, slope * x + intercept];
});

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-arrhenius · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" }
  },
  legend: {
    data: [
      "Experimental data",
      { name: "Arrhenius fit", icon: "path://M0,40 L100,40 L100,60 L0,60 Z" }
    ],
    top: 60,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 22,
    itemHeight: 14
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink, fontSize: 13 },
    formatter: function(params) {
      if (params.seriesType === "scatter") {
        const T = Math.round(1 / params.data[0]);
        return (
          "T = " + T + " K<br>" +
          "1/T = " + (params.data[0] * 1000).toFixed(3) + " ×10⁻³ K⁻¹<br>" +
          "ln(k) = " + params.data[1].toFixed(3)
        );
      }
      return "";
    }
  },
  grid: { left: 90, right: 224, top: 102, bottom: 115 },
  xAxis: {
    type: "value",
    name: "1/T  (×10⁻³ K⁻¹)",
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: x_lo,
    max: x_hi,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: function(val) {
        return (val * 1000).toFixed(2) + "\n(" + Math.round(1 / val) + " K)";
      }
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
    axisTick: { lineStyle: { color: t.inkSoft } }
  },
  yAxis: {
    type: "value",
    name: "ln(k)",
    nameLocation: "middle",
    nameGap: 56,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
    axisTick: { lineStyle: { color: t.inkSoft } }
  },
  series: [
    {
      name: "Experimental data",
      type: "scatter",
      symbolSize: 14,
      data: inv_T.map((x, i) => [x, ln_k[i]]),
      itemStyle: {
        color: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 2
      },
      z: 10
    },
    {
      name: "Arrhenius fit",
      type: "line",
      data: line_data.map((p, i) => i === 28
        ? {
            value: p,
            label: {
              show: true,
              position: "right",
              distance: 18,
              offset: [0, -48],
              color: t.ink,
              fontSize: 15,
              fontWeight: "bold",
              lineHeight: 22,
              formatter: "slope = −Ea/R = −" + Ea_over_R + " K\nEa = " + Ea_kJ + " kJ/mol"
            }
          }
        : p),
      lineStyle: { color: t.palette[1], width: 3 },
      itemStyle: { color: t.palette[1] },
      symbol: "circle",
      symbolSize: 0,
      showSymbol: true,
      smooth: false,
      z: 5
    }
  ],
  graphic: [
    {
      type: "group",
      x: 1390,
      y: 108,
      children: [
        {
          type: "rect",
          shape: { x: 0, y: 0, width: 186, height: 116, r: 5 },
          style: {
            fill: t.elevatedBg,
            stroke: t.inkSoft,
            lineWidth: 0.8
          }
        },
        {
          type: "text",
          x: 14,
          y: 18,
          style: {
            text: "Kinetics Summary",
            fill: t.ink,
            fontSize: 13,
            fontWeight: "bold"
          }
        },
        {
          type: "text",
          x: 14,
          y: 46,
          style: {
            text: "R² = " + r_sq,
            fill: t.inkSoft,
            fontSize: 13
          }
        },
        {
          type: "text",
          x: 14,
          y: 70,
          style: {
            text: "Ea = " + Ea_kJ + " kJ/mol",
            fill: t.inkSoft,
            fontSize: 13
          }
        },
        {
          type: "text",
          x: 14,
          y: 94,
          style: {
            text: "Ea/R = " + Ea_over_R + " K",
            fill: t.inkSoft,
            fontSize: 13
          }
        }
      ]
    }
  ]
});
