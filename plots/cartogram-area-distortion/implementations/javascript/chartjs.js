// anyplot.ai
// cartogram-area-distortion: Cartogram with Area Distortion by Data Value
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-08
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STATE = "State";  // role: label
const LON = "Longitude";  // role: x
const LAT = "Latitude";  // role: y
const POP = "Population (millions, 2023)";  // role: size
const AGE = "Median age (years, 2022)";  // role: color

// Data: replace this block with your own records, one object per row (contiguous 48 US states)
const data = [
  { [STATE]: "AL", [LON]: -86.9, [LAT]: 32.8, [POP]: 5.0, [AGE]: 39.2 },
  { [STATE]: "AZ", [LON]: -111.9, [LAT]: 34.3, [POP]: 7.3, [AGE]: 38.3 },
  { [STATE]: "AR", [LON]: -92.4, [LAT]: 34.8, [POP]: 3.0, [AGE]: 38.9 },
  { [STATE]: "CA", [LON]: -119.4, [LAT]: 37.3, [POP]: 39.2, [AGE]: 37.9 },
  { [STATE]: "CO", [LON]: -105.3, [LAT]: 39.0, [POP]: 5.8, [AGE]: 37.0 },
  { [STATE]: "CT", [LON]: -72.7, [LAT]: 41.6, [POP]: 3.6, [AGE]: 41.0 },
  { [STATE]: "DE", [LON]: -75.5, [LAT]: 38.9, [POP]: 1.0, [AGE]: 41.0 },
  { [STATE]: "FL", [LON]: -81.6, [LAT]: 28.1, [POP]: 22.6, [AGE]: 42.7 },
  { [STATE]: "GA", [LON]: -83.4, [LAT]: 32.8, [POP]: 10.9, [AGE]: 37.5 },
  { [STATE]: "ID", [LON]: -114.7, [LAT]: 44.4, [POP]: 1.9, [AGE]: 37.4 },
  { [STATE]: "IL", [LON]: -89.2, [LAT]: 40.0, [POP]: 12.6, [AGE]: 38.9 },
  { [STATE]: "IN", [LON]: -86.1, [LAT]: 40.3, [POP]: 6.8, [AGE]: 38.2 },
  { [STATE]: "IA", [LON]: -93.1, [LAT]: 42.0, [POP]: 3.2, [AGE]: 39.1 },
  { [STATE]: "KS", [LON]: -98.4, [LAT]: 38.5, [POP]: 2.9, [AGE]: 37.0 },
  { [STATE]: "KY", [LON]: -84.9, [LAT]: 37.5, [POP]: 4.5, [AGE]: 39.3 },
  { [STATE]: "LA", [LON]: -91.8, [LAT]: 31.2, [POP]: 4.6, [AGE]: 37.9 },
  { [STATE]: "ME", [LON]: -69.4, [LAT]: 45.2, [POP]: 1.4, [AGE]: 45.1 },
  { [STATE]: "MD", [LON]: -77.0, [LAT]: 39.0, [POP]: 6.2, [AGE]: 39.0 },
  { [STATE]: "MA", [LON]: -71.5, [LAT]: 42.3, [POP]: 7.0, [AGE]: 40.1 },
  { [STATE]: "MI", [LON]: -84.5, [LAT]: 44.2, [POP]: 10.0, [AGE]: 39.9 },
  { [STATE]: "MN", [LON]: -93.3, [LAT]: 45.7, [POP]: 5.7, [AGE]: 38.8 },
  { [STATE]: "MS", [LON]: -89.7, [LAT]: 32.7, [POP]: 3.0, [AGE]: 38.6 },
  { [STATE]: "MO", [LON]: -91.8, [LAT]: 38.5, [POP]: 6.2, [AGE]: 39.0 },
  { [STATE]: "MT", [LON]: -110.5, [LAT]: 46.9, [POP]: 1.1, [AGE]: 40.4 },
  { [STATE]: "NE", [LON]: -99.9, [LAT]: 41.5, [POP]: 2.0, [AGE]: 37.0 },
  { [STATE]: "NV", [LON]: -116.4, [LAT]: 38.5, [POP]: 3.2, [AGE]: 38.4 },
  { [STATE]: "NH", [LON]: -71.6, [LAT]: 43.7, [POP]: 1.4, [AGE]: 43.0 },
  { [STATE]: "NJ", [LON]: -74.4, [LAT]: 40.1, [POP]: 9.3, [AGE]: 40.0 },
  { [STATE]: "NM", [LON]: -106.1, [LAT]: 34.5, [POP]: 2.1, [AGE]: 39.1 },
  { [STATE]: "NY", [LON]: -75.4, [LAT]: 42.8, [POP]: 19.6, [AGE]: 39.8 },
  { [STATE]: "NC", [LON]: -79.8, [LAT]: 35.6, [POP]: 10.7, [AGE]: 39.1 },
  { [STATE]: "ND", [LON]: -100.5, [LAT]: 47.5, [POP]: 0.8, [AGE]: 36.1 },
  { [STATE]: "OH", [LON]: -82.8, [LAT]: 40.4, [POP]: 11.8, [AGE]: 39.8 },
  { [STATE]: "OK", [LON]: -97.5, [LAT]: 35.6, [POP]: 4.0, [AGE]: 36.9 },
  { [STATE]: "OR", [LON]: -120.6, [LAT]: 44.0, [POP]: 4.2, [AGE]: 40.4 },
  { [STATE]: "PA", [LON]: -77.2, [LAT]: 40.9, [POP]: 13.0, [AGE]: 40.9 },
  { [STATE]: "RI", [LON]: -71.5, [LAT]: 41.7, [POP]: 1.1, [AGE]: 40.2 },
  { [STATE]: "SC", [LON]: -80.9, [LAT]: 33.8, [POP]: 5.3, [AGE]: 40.0 },
  { [STATE]: "SD", [LON]: -100.3, [LAT]: 44.5, [POP]: 0.9, [AGE]: 37.2 },
  { [STATE]: "TN", [LON]: -86.3, [LAT]: 35.8, [POP]: 7.1, [AGE]: 39.0 },
  { [STATE]: "TX", [LON]: -99.3, [LAT]: 31.5, [POP]: 30.0, [AGE]: 35.5 },
  { [STATE]: "UT", [LON]: -111.1, [LAT]: 39.3, [POP]: 3.4, [AGE]: 31.5 },
  { [STATE]: "VT", [LON]: -72.7, [LAT]: 44.0, [POP]: 0.6, [AGE]: 43.1 },
  { [STATE]: "VA", [LON]: -78.2, [LAT]: 37.5, [POP]: 8.7, [AGE]: 39.0 },
  { [STATE]: "WA", [LON]: -120.5, [LAT]: 47.4, [POP]: 7.8, [AGE]: 38.0 },
  { [STATE]: "WV", [LON]: -80.6, [LAT]: 38.6, [POP]: 1.8, [AGE]: 42.7 },
  { [STATE]: "WI", [LON]: -89.6, [LAT]: 44.3, [POP]: 5.9, [AGE]: 40.1 },
  { [STATE]: "WY", [LON]: -107.5, [LAT]: 43.0, [POP]: 0.6, [AGE]: 39.0 },
];

// Plot: reads only data and the constants above
const channel = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);

// Color at v (0..1) along the Imprint marks ramp, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  return "#" + [0, 1, 2].map((k) => Math.round(channel(c0, k) + (channel(c1, k) - channel(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const popValues = data.map((d) => d[POP]);
const ageValues = data.map((d) => d[AGE]);
const maxPop = Math.max(...popValues);
const minAge = Math.min(...ageValues);
const maxAge = Math.max(...ageValues);
const R_MAX = 45;

const points = data.map((d) => {
  const fill = rampAt(t.seqMarks, (d[AGE] - minAge) / (maxAge - minAge));
  const lum = (0.299 * channel(fill, 0) + 0.587 * channel(fill, 1) + 0.114 * channel(fill, 2)) / 255;
  return {
    x: d[LON],
    y: d[LAT],
    r: R_MAX * Math.sqrt(d[POP] / maxPop),  // area proportional to population
    label: d[STATE],
    pop: d[POP],
    age: d[AGE],
    fill,
    text: lum > 0.6 ? "#1A1A17" : "#FFFFFF",
  };
});

// Large states first, small ones on top, so a small neighbour is never hidden
const sortedPoints = [...points].sort((a, b) => b.pop - a.pop);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// State abbreviations centred inside the larger bubbles
const labelPlugin = {
  id: "stateLabels",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const ds = chart.data.datasets[0];
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    chart.getDatasetMeta(0).data.forEach((pt, i) => {
      const { r, label, text } = ds.data[i];
      if (r < 12) return;
      ctx.font = `bold ${Math.max(10, Math.min(Math.round(r * 0.58), 18))}px sans-serif`;
      ctx.fillStyle = text;
      ctx.fillText(label, pt.x, pt.y);
    });
    ctx.restore();
  },
};

// Colour bar for median age plus a bubble-area reference (top-right corner)
const legendPlugin = {
  id: "gradientLegend",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const { left, bottom } = chart.chartArea;
    const lw = 190;
    const lx = left + 24;
    const ly = bottom - 176;
    ctx.save();

    ctx.fillStyle = t.elevatedBg + "EB";
    ctx.strokeStyle = t.inkSoft + "59";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(lx - 12, ly - 8, lw + 24, 168, 7);
    ctx.fill();
    ctx.stroke();

    ctx.textAlign = "left";
    ctx.fillStyle = t.ink;
    ctx.font = "bold 14px sans-serif";
    ctx.fillText("Color: median age (years)", lx, ly + 8);

    const barY = ly + 22;
    const grad = ctx.createLinearGradient(lx, 0, lx + lw, 0);
    t.seqMarks.forEach(([p, c]) => grad.addColorStop(p, c));
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.roundRect(lx, barY, lw, 14, 3);
    ctx.fill();

    ctx.fillStyle = t.inkSoft;
    ctx.font = "13px sans-serif";
    ctx.fillText(minAge.toFixed(1), lx, barY + 32);
    ctx.textAlign = "right";
    ctx.fillText(maxAge.toFixed(1), lx + lw, barY + 32);

    ctx.textAlign = "left";
    ctx.fillStyle = t.ink;
    ctx.font = "bold 14px sans-serif";
    ctx.fillText("Bubble area: population", lx, barY + 58);

    // Reference circles drawn with the same radius rule as the bubbles, at half scale
    const refScale = 0.4;
    const sizeY = barY + 98;
    let refX = lx;
    [1, 10, maxPop].forEach((pop) => {
      const r = Math.max(4, R_MAX * refScale * Math.sqrt(pop / maxPop));
      const cx = refX + 8 + r;
      ctx.fillStyle = t.grid;
      ctx.strokeStyle = t.inkSoft;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(cx, sizeY, r, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = t.inkSoft;
      ctx.font = "12px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(`${pop.toFixed(pop === 1 ? 0 : 0)}M`, cx, sizeY + r + 14);
      refX = cx + r + 14;
    });

    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bubble",
  plugins: [labelPlugin, legendPlugin],
  data: {
    datasets: [{
      label: POP,
      data: sortedPoints,
      backgroundColor: sortedPoints.map((p) => p.fill),
      borderColor: t.pageBg,
      borderWidth: 1,
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "cartogram-area-distortion · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 32, weight: "bold" },
        padding: { top: 14, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "US states as Dorling circles: area ∝ population (2023), color = median age (2022)",
        color: t.inkSoft,
        font: { size: 20 },
        padding: { bottom: 12 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (ctx) => ctx[0].raw.label,
          label: (ctx) => [`Population: ${ctx.raw.pop.toFixed(1)}M`, `Median age: ${ctx.raw.age.toFixed(1)}`],
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -128,
        max: -64,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "linear",
        min: 24,
        max: 50,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
