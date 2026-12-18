// anyplot.ai
// pdp-basic: Partial Dependence Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "Living Area (sq ft)"; // role: feature_values
const PD = "Partial Dependence ($k, centered)"; // role: partial_dependence
const CI_LOWER = "ci_lower"; // role: ci_lower
const CI_UPPER = "ci_upper"; // role: ci_upper

// Data: replace this block with your own records, one row per grid value
// Partial dependence of predicted house price on living-area square footage,
// as if extracted from a GradientBoostingRegressor, centered at the median.
const data = Array.from({ length: 60 }, (_, i) => {
  const sqft = 500 + (i * 3500) / 59;
  const pd = 62 * Math.log(sqft / 1500);
  const half = 4 + 34 * (Math.abs(sqft - 1500) / 3500) ** 2;
  return { [FEATURE]: sqft, [PD]: pd, [CI_LOWER]: pd - half, [CI_UPPER]: pd + half };
});

// Plot: reads only data and the constants above
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "House Price vs. Square Footage · pdp-basic · javascript · chartjs · anyplot.ai";
const xy = (key) => data.map((d) => ({ x: d[FEATURE], y: d[key] }));

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "Upper bound",
        data: xy(CI_UPPER),
        borderWidth: 0,
        pointRadius: 0,
        fill: false,
        tension: 0.3,
      },
      {
        label: "95% confidence band",
        data: xy(CI_LOWER),
        borderWidth: 0,
        pointRadius: 0,
        backgroundColor: `${t.palette[0]}3D`,
        fill: "-1",
        tension: 0.3,
      },
      {
        label: "Partial dependence",
        data: xy(PD),
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 4,
        pointRadius: 0,
        fill: false,
        tension: 0.3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 14, right: 30, bottom: 14, left: 10 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: 24, weight: "700" } },
      legend: {
        labels: {
          color: t.inkSoft,
          font: { size: 16 },
          padding: 20,
          filter: (item) => item.text !== "Upper bound",
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: Math.min(...data.map((d) => d[FEATURE])),
        max: Math.max(...data.map((d) => d[FEATURE])),
        title: { display: true, text: FEATURE, color: t.ink, font: { size: 20 } },
        ticks: { color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
      },
      y: {
        title: { display: true, text: PD, color: t.ink, font: { size: 20 } },
        ticks: { color: t.inkSoft, font: { size: 16 } },
        // the zero line of the centered curve is drawn stronger than the grid
        grid: {
          color: (c) => (c.tick.value === 0 ? t.inkSoft : t.grid),
          lineWidth: (c) => (c.tick.value === 0 ? 2 : 1),
        },
      },
    },
  },
});
