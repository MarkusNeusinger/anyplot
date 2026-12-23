// anyplot.ai
// line-lorenz: Lorenz Curve with Gini Coefficient
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PROFESSION = "Profession";  // role: group
const POPULATION_SHARE = "Cumulative share of earners";  // role: population_share
const INCOME_SHARE = "Cumulative share of earnings";  // role: income_share

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261223;
  const uniform = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return (seed + 0.5) / 4294967296;
  };
  const normal = () => Math.sqrt(-2 * Math.log(uniform())) * Math.cos(2 * Math.PI * uniform());
  // invented annual earnings from creative work, log-normal with a spread per profession
  const professions = [
    { name: "Orchestra musicians", median: 38, spread: 0.35 },
    { name: "Freelance illustrators", median: 21, spread: 0.75 },
    { name: "Recording artists", median: 9, spread: 1.35 },
  ];
  const rows = [];
  for (const { name, median, spread } of professions) {
    const earnings = Array.from({ length: 60 }, () => median * Math.exp(spread * normal())).sort((a, b) => a - b);
    const total = earnings.reduce((s, v) => s + v, 0);
    let running = 0;
    rows.push({ [PROFESSION]: name, [POPULATION_SHARE]: 0, [INCOME_SHARE]: 0 });
    earnings.forEach((v, i) => {
      running += v;
      rows.push({ [PROFESSION]: name, [POPULATION_SHARE]: (i + 1) / earnings.length, [INCOME_SHARE]: running / total });
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[PROFESSION] != null && d[POPULATION_SHARE] != null && d[INCOME_SHARE] != null);
const groups = [...new Set(rows.map((d) => d[PROFESSION]))];
const percent = (v) => `${Math.round(v * 100)}%`;

const curves = groups.map((group, i) => {
  const points = rows
    .filter((d) => d[PROFESSION] === group)
    .map((d) => ({ x: d[POPULATION_SHARE], y: d[INCOME_SHARE] }))
    .sort((a, b) => a.x - b.x);
  // G = 1 − 2 × area under the curve, trapezoidal rule
  const area = points.slice(1).reduce((s, p, k) => s + ((p.x - points[k].x) * (p.y + points[k].y)) / 2, 0);
  const gini = 1 - 2 * area;
  return {
    label: `${group} · Gini ${gini.toFixed(2)}`,
    data: points,
    gini,
    borderColor: t.palette[i],
    borderWidth: 4,
    pointRadius: 3.5,
    pointBackgroundColor: t.palette[i],
    pointBorderColor: t.pageBg,
    pointBorderWidth: 1,
    fill: { target: 0 },
    tension: 0,
  };
});
// the filler paints the last dataset first, so the least unequal curve sits right after the
// equality line: its small gap is painted last and keeps its own color where the gaps nest
curves.sort((a, b) => a.gini - b.gini);
// inner gaps lie under every outer one, so they get the stronger tint to keep their own hue
curves.forEach((c, k) => {
  const alpha = Math.round(255 * 0.34 * 0.45 ** k);
  c.backgroundColor = c.borderColor + alpha.toString(16).padStart(2, "0");
});

const equality = {
  label: "Line of equality",
  data: [{ x: 0, y: 0 }, { x: 1, y: 1 }],
  borderColor: t.inkSoft,
  borderDash: [12, 8],
  backgroundColor: "transparent",
  borderWidth: 2.5,
  pointRadius: 0,
  fill: false,
};

const axis = (title) => ({
  type: "linear",
  min: 0,
  max: 1,
  ticks: { stepSize: 0.1, callback: percent, color: t.inkSoft, font: { size: 14 } },
  grid: { color: t.grid },
  border: { display: false },
  title: { display: true, text: title, color: t.ink, font: { size: 16 } },
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets: [equality, ...curves] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 56, bottom: 16, left: 16 } },
    plugins: {
      // every shaded gap first, then every curve on top, so no fill tints another curve's line
      filler: { drawTime: "beforeDatasetsDraw" },
      title: {
        display: true,
        text: "line-lorenz · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 12 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 15 },
          boxWidth: 40,
          boxHeight: 14,
          padding: 20,
          // equality line first, then the curves most unequal first, so the Ginis read from high to low
          sort: (a, b) => (a.datasetIndex === 0 ? -1 : b.datasetIndex === 0 ? 1 : b.datasetIndex - a.datasetIndex),
        },
      },
      tooltip: {
        callbacks: { label: (c) => `${c.dataset.label}: ${percent(c.parsed.x)} of earners, ${percent(c.parsed.y)} of earnings` },
      },
    },
    scales: {
      x: axis(POPULATION_SHARE + " (poorest first)"),
      y: axis(INCOME_SHARE),
    },
  },
});
