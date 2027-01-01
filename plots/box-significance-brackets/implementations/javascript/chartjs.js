// anyplot.ai
// box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const WHISKER_IQR = 1.5; // whiskers reach the most extreme value within 1.5 × IQR
const TINY_P = 0.001; // adjusted P values below this read "P < 0.001"

// ln Γ(x), Lanczos approximation (g = 7), for the t density
const LANCZOS = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
  -176.61500916206279, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
const lnGamma = (x) => {
  const z = x - 1;
  const s = LANCZOS.slice(1).reduce((acc, c, i) => acc + c / (z + i + 1), LANCZOS[0]);
  const w = z + 7.5;
  return 0.5 * Math.log(2 * Math.PI) + (z + 0.5) * Math.log(w) - w + Math.log(s);
};
// two-sided P of a t statistic: Simpson integration of the t density from 0 to |t|
const tTwoSidedP = (tStat, dof) => {
  const norm = Math.exp(lnGamma((dof + 1) / 2) - lnGamma(dof / 2)) / Math.sqrt(dof * Math.PI);
  const pdf = (u) => norm * Math.pow(1 + (u * u) / dof, -(dof + 1) / 2);
  const steps = 2000;
  const h = Math.abs(tStat) / steps;
  let area = pdf(0) + pdf(Math.abs(tStat));
  for (let k = 1; k < steps; k++) area += (k % 2 ? 4 : 2) * pdf(k * h);
  return Math.min(1, Math.max(0, 1 - 2 * ((area * h) / 3)));
};
// quantile with linear interpolation between order statistics (sorted input)
const quantile = (sorted, q) => {
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  return sorted[lo] + (sorted[Math.min(lo + 1, sorted.length - 1)] - sorted[lo]) * (pos - lo);
};

// Columns: set these to your data's column names
const RETROFIT = "Retrofit measure"; // role: group
const HEATING = "Heating energy use (kWh/m² per year)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 4711;
  const uniform = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  const normal = () => Math.sqrt(-2 * Math.log(1 - uniform())) * Math.cos(2 * Math.PI * uniform());
  const homes = [
    { measure: "No retrofit", mean: 162, sd: 17, n: 16 },
    { measure: "Wall insulation", mean: 131, sd: 15, n: 15 },
    { measure: "Heat pump", mean: 122, sd: 16, n: 14 },
    { measure: "Insulation + heat pump", mean: 86, sd: 12, n: 15 },
  ];
  const rows = homes.flatMap((g) =>
    Array.from({ length: g.n }, () => ({ [RETROFIT]: g.measure, [HEATING]: Math.round((g.mean + g.sd * normal()) * 10) / 10 })),
  );
  // two homes whose heat pumps run on a badly tuned heating curve
  rows.push({ [RETROFIT]: "Heat pump", [HEATING]: 181.4 }, { [RETROFIT]: "Insulation + heat pump", [HEATING]: 139.2 });
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[RETROFIT] != null && d[HEATING] != null);
const groups = [...new Set(rows.map((d) => d[RETROFIT]))];
const stats = groups.map((g, i) => {
  const v = rows.filter((d) => d[RETROFIT] === g).map((d) => d[HEATING]).sort((a, b) => a - b);
  const q1 = quantile(v, 0.25);
  const q3 = quantile(v, 0.75);
  const fence = WHISKER_IQR * (q3 - q1);
  const inside = v.filter((x) => x >= q1 - fence && x <= q3 + fence);
  const mean = v.reduce((a, b) => a + b, 0) / v.length;
  const ss = v.reduce((a, x) => a + (x - mean) ** 2, 0);
  return {
    i, g, n: v.length, mean, ss, q1, q3, median: quantile(v, 0.5),
    lo: inside[0], hi: inside[inside.length - 1], top: v[v.length - 1], bottom: v[0],
    outliers: v.filter((x) => x < q1 - fence || x > q3 + fence),
  };
});

// pooled-SD t tests over every pair, Benjamini-Hochberg adjusted over all of them
const totalN = stats.reduce((a, s) => a + s.n, 0);
const dof = totalN - stats.length;
const pooledVar = stats.reduce((a, s) => a + s.ss, 0) / dof;
const pairs = stats.flatMap((a) => stats.filter((b) => b.i > a.i).map((b) => {
  const tStat = (a.mean - b.mean) / Math.sqrt(pooledVar * (1 / a.n + 1 / b.n));
  return { a: a.i, b: b.i, p: tTwoSidedP(tStat, dof) };
}));
const order = pairs.map((_, k) => k).sort((x, y) => pairs[y].p - pairs[x].p);
let running = 1;
order.forEach((k, r) => {
  running = Math.min(running, (pairs[k].p * pairs.length) / (pairs.length - r));
  pairs[k].pAdj = running;
});

// bracket levels: shortest spans first, each one clear of the data and of every bracket it shares x with
const dataLo = Math.min(...stats.map((s) => s.bottom));
const dataHi = Math.max(...stats.map((s) => s.top));
const step = (dataHi - dataLo) * 0.085;
const tick = step * 0.28;
const brackets = [];
[...pairs].sort((x, y) => x.b - x.a - (y.b - y.a) || x.a - y.a).forEach((p) => {
  let y = Math.max(...stats.slice(p.a, p.b + 1).map((s) => s.top)) + step * 0.65;
  const crossing = brackets.filter((q) => q.a <= p.b && q.b >= p.a).sort((m, n) => m.y - n.y);
  crossing.forEach((q) => {
    if (Math.abs(y - q.y) < step) y = q.y + step;
  });
  brackets.push({ ...p, y, label: p.pAdj < TINY_P ? `P < ${TINY_P}` : `P = ${p.pAdj.toFixed(3)}` });
});
const bracketTop = Math.max(...brackets.map((q) => q.y), dataHi);

const boxWidth = 0.5;
const capHalf = boxWidth * 0.3;
const whiskerData = stats.map((s) => [
  { x: s.i, y: s.lo }, { x: s.i, y: s.q1 }, { x: s.i, y: null },
  { x: s.i, y: s.q3 }, { x: s.i, y: s.hi }, { x: s.i, y: null },
  { x: s.i - capHalf, y: s.lo }, { x: s.i + capHalf, y: s.lo }, { x: s.i, y: null },
  { x: s.i - capHalf, y: s.hi }, { x: s.i + capHalf, y: s.hi },
]);
const bracketData = brackets.flatMap((q) => [
  { x: q.a, y: q.y - tick }, { x: q.a, y: q.y }, { x: q.b, y: q.y }, { x: q.b, y: q.y - tick }, { x: q.b, y: null },
]);

// tooltip numbers: at most two decimals
const fmt = (v) => String(Math.round(v * 100) / 100);

const bracketLabels = {
  id: "bracketLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "500 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    brackets.forEach((q) => ctx.fillText(q.label, scales.x.getPixelForValue((q.a + q.b) / 2), scales.y.getPixelForValue(q.y) - 5));
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    datasets: [
      // lower and upper half of each box: their shared edge is the median line
      {
        label: "Q1 to median",
        data: stats.map((s) => ({ x: s.i, y: [s.q1, s.median] })),
        backgroundColor: stats.map((s) => t.palette[s.i] + "4D"),
        borderColor: stats.map((s) => t.palette[s.i]),
        borderWidth: { top: 7, bottom: 3, left: 3, right: 3 },
        borderSkipped: false,
        grouped: false,
        barPercentage: boxWidth,
        categoryPercentage: 1,
      },
      {
        label: "Median to Q3",
        data: stats.map((s) => ({ x: s.i, y: [s.median, s.q3] })),
        backgroundColor: stats.map((s) => t.palette[s.i] + "4D"),
        borderColor: stats.map((s) => t.palette[s.i]),
        borderWidth: { top: 3, bottom: 0, left: 3, right: 3 },
        borderSkipped: false,
        grouped: false,
        barPercentage: boxWidth,
        categoryPercentage: 1,
      },
      ...stats.map((s) => ({
        type: "scatter",
        label: `${s.g} whiskers`,
        data: whiskerData[s.i],
        showLine: true,
        spanGaps: false,
        borderColor: t.palette[s.i],
        borderWidth: 3,
        pointRadius: 0,
      })),
      ...stats.map((s) => ({
        type: "scatter",
        label: `${s.g} outliers`,
        data: s.outliers.map((y) => ({ x: s.i, y })),
        backgroundColor: t.palette[s.i],
        borderColor: t.pageBg,
        borderWidth: 1.5,
        pointRadius: 8,
      })),
      {
        type: "scatter",
        label: "Significance brackets",
        data: bracketData,
        showLine: true,
        spanGaps: false,
        borderColor: t.ink,
        borderWidth: 2.5,
        pointRadius: 0,
      },
    ],
  },
  plugins: [bracketLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 30, bottom: 10, left: 20 } },
    plugins: {
      title: {
        display: true,
        text: "box-significance-brackets · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { bottom: 18 },
      },
      subtitle: {
        display: true,
        position: "bottom",
        text: `Two-sided t tests with the SD pooled over all ${stats.length} groups (df = ${dof}); P values Benjamini–Hochberg adjusted over all ${pairs.length} pairs. Boxes: quartiles and median; whiskers: ${WHISKER_IQR} × IQR; dots: outliers.`,
        color: t.inkSoft,
        font: { size: 14 },
        padding: { top: 14 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.raw && item.raw.y != null,
        callbacks: {
          title: (items) => {
            const item = items[0];
            if (item.dataset.label === "Significance brackets") {
              const q = brackets[Math.floor(item.dataIndex / 5)];
              return `${groups[q.a]} vs ${groups[q.b]}`;
            }
            return groups[Math.round(item.raw.x)];
          },
          label: (item) => {
            const { label } = item.dataset;
            const unit = "kWh/m² per year";
            if (label === "Significance brackets") {
              const q = brackets[Math.floor(item.dataIndex / 5)];
              return `Adjusted ${q.label}`;
            }
            if (Array.isArray(item.raw.y)) return `${label}: ${fmt(item.raw.y[0])} to ${fmt(item.raw.y[1])} ${unit}`;
            if (label.endsWith(" outliers")) return `Outlier: ${fmt(item.raw.y)} ${unit}`;
            return `Whisker: ${fmt(item.raw.y)} ${unit}`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.5,
        max: stats.length - 0.5,
        offset: false,
        afterBuildTicks: (axis) => {
          axis.ticks = stats.map((s) => ({ value: s.i }));
        },
        ticks: { color: t.inkSoft, font: { size: 15 }, callback: (v) => groups[v] ?? "" },
        grid: { display: false },
        border: { color: t.inkSoft },
        title: { display: true, text: RETROFIT, color: t.ink, font: { size: 16 } },
      },
      y: {
        beginAtZero: false,
        min: dataLo - (dataHi - dataLo) * 0.04,
        max: bracketTop + step * 0.6,
        // keep the round ticks only, not the exact data-derived limits
        afterBuildTicks: (axis) => {
          if (axis.ticks.length < 4) return;
          const spacing = axis.ticks[2].value - axis.ticks[1].value;
          axis.ticks = axis.ticks.filter((tk) => Math.abs(tk.value / spacing - Math.round(tk.value / spacing)) < 1e-6);
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid, drawTicks: false },
        border: { display: false },
        title: { display: true, text: HEATING, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
