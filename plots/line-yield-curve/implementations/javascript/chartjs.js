// anyplot.ai
// line-yield-curve: Yield Curve (Interest Rate Term Structure)
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-10

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MATURITY = "Maturity";  // role: maturity
const YEARS = "Maturity (years)";  // role: maturity_years
const YIELD = "Yield (%)";  // role: yield_pct
const CURVE = "Curve";  // role: date

// Data: U.S. Treasury snapshots (annualised %): normal, flattening and inverted shapes
const data = [
  { [MATURITY]: "1M", [YEARS]: 0.083, [YIELD]: 0.09, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "3M", [YEARS]: 0.25, [YIELD]: 0.08, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "6M", [YEARS]: 0.5, [YIELD]: 0.09, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "1Y", [YEARS]: 1, [YIELD]: 0.1, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "2Y", [YEARS]: 2, [YIELD]: 0.17, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "3Y", [YEARS]: 3, [YIELD]: 0.22, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "5Y", [YEARS]: 5, [YIELD]: 0.46, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "7Y", [YEARS]: 7, [YIELD]: 0.74, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "10Y", [YEARS]: 10, [YIELD]: 1.09, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "20Y", [YEARS]: 20, [YIELD]: 1.78, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "30Y", [YEARS]: 30, [YIELD]: 1.83, [CURVE]: "Jan 2021 — Normal" },
  { [MATURITY]: "1M", [YEARS]: 0.083, [YIELD]: 0.06, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "3M", [YEARS]: 0.25, [YIELD]: 0.07, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "6M", [YEARS]: 0.5, [YIELD]: 0.18, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "1Y", [YEARS]: 1, [YIELD]: 0.4, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "2Y", [YEARS]: 2, [YIELD]: 0.93, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "3Y", [YEARS]: 3, [YIELD]: 1.35, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "5Y", [YEARS]: 5, [YIELD]: 1.69, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "7Y", [YEARS]: 7, [YIELD]: 1.88, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "10Y", [YEARS]: 10, [YIELD]: 1.89, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "20Y", [YEARS]: 20, [YIELD]: 2.27, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "30Y", [YEARS]: 30, [YIELD]: 2.23, [CURVE]: "Jan 2022 — Flattening" },
  { [MATURITY]: "1M", [YEARS]: 0.083, [YIELD]: 3.84, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "3M", [YEARS]: 0.25, [YIELD]: 4.38, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "6M", [YEARS]: 0.5, [YIELD]: 4.55, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "1Y", [YEARS]: 1, [YIELD]: 4.59, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "2Y", [YEARS]: 2, [YIELD]: 4.46, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "3Y", [YEARS]: 3, [YIELD]: 4.31, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "5Y", [YEARS]: 5, [YIELD]: 4.11, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "7Y", [YEARS]: 7, [YIELD]: 4, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "10Y", [YEARS]: 10, [YIELD]: 3.86, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "20Y", [YEARS]: 20, [YIELD]: 4.16, [CURVE]: "Nov 2022 — Inverted" },
  { [MATURITY]: "30Y", [YEARS]: 30, [YIELD]: 3.93, [CURVE]: "Nov 2022 — Inverted" },
];

// Plot: reads only data and the constants above
const curves = [...new Set(data.map((d) => d[CURVE]))];
const rows = (c) => data.filter((d) => d[CURVE] === c).sort((a, b) => a[YEARS] - b[YEARS]);
const years = [...new Set(data.map((d) => d[YEARS]))].sort((a, b) => a - b);
const labels = years.map((yr) => data.find((d) => d[YEARS] === yr)[MATURITY]);

// Imprint order, with matte red (position 5) for the last, inverted curve
const colorOf = (i) => t.palette[[0, 1, 4, 2, 3, 5, 6, 7][i]];

// Inversion zone: the curve with the largest drop from a peak to a later trough;
// the band runs from the first maturity above that trough to the trough itself
const drops = curves.map((c) => {
  const ys = rows(c).map((d) => d[YIELD]);
  let best = { drop: 0, from: 0, to: 0 };
  ys.forEach((peak, i) => ys.slice(i + 1).forEach((low, k) => {
    if (peak - low > best.drop) best = { drop: peak - low, from: i, to: i + 1 + k };
  }));
  return { c, ...best };
});
const inv = drops.reduce((a, b) => (b.drop > a.drop ? b : a));
const invRows = rows(inv.c);
const troughY = invRows[inv.to][YIELD];
const bandFrom = invRows.find((d) => d[YIELD] > troughY);
const bandTo = invRows[inv.to];

const inversionZonePlugin = {
  id: "inversionZone",
  beforeDraw({ ctx, scales, chartArea }) {
    const x1 = scales.x.getPixelForValue(bandFrom[YEARS]);
    const x2 = scales.x.getPixelForValue(bandTo[YEARS]);
    ctx.save();
    ctx.fillStyle = window.ANYPLOT_THEME === "dark" ? "rgba(174,48,48,0.16)" : "rgba(174,48,48,0.07)";
    ctx.fillRect(x1, chartArea.top, x2 - x1, chartArea.bottom - chartArea.top);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  plugins: [inversionZonePlugin],
  data: {
    datasets: curves.map((c, i) => ({
      label: c,
      data: rows(c).map((d) => ({ x: d[YEARS], y: d[YIELD] })),
      borderColor: colorOf(i),
      pointBackgroundColor: colorOf(i),
      pointBorderColor: t.pageBg,
      pointBorderWidth: 2,
      pointRadius: 6,
      borderWidth: c === inv.c ? 3.5 : 3,
      cubicInterpolationMode: "monotone",
      fill: false,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "line-yield-curve · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 12, bottom: 6 },
      },
      subtitle: {
        display: true,
        text: `U.S. Treasury yields — shaded band marks the ${bandFrom[MATURITY]}–${bandTo[MATURITY]} inversion zone (${inv.c.split(" — ")[0]})`,
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 14 },
      },
      legend: {
        position: "top",
        labels: { color: t.ink, font: { size: 16 }, padding: 24, usePointStyle: true, pointStyleWidth: 40 },
      },
    },
    scales: {
      x: {
        type: "logarithmic",
        min: years[0] * 0.72,
        max: years[years.length - 1] * 1.17,
        title: { display: true, text: MATURITY, color: t.ink, font: { size: 16, weight: "500" }, padding: { top: 8 } },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v, i) => labels[i],
          maxRotation: 0,
          autoSkip: false,
        },
        afterBuildTicks(axis) {
          axis.ticks = years.map((v) => ({ value: v }));
        },
        grid: { display: false },
      },
      y: {
        title: { display: true, text: YIELD, color: t.ink, font: { size: 16, weight: "500" }, padding: { bottom: 8 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (val) => val.toFixed(2) + "%" },
        grid: { color: t.grid },
      },
    },
  },
});
