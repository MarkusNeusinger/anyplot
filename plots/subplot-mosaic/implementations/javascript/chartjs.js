// anyplot.ai
// subplot-mosaic: Mosaic Subplot Layout with Varying Sizes
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Constants
// Layout: "AAA;BBC;DEF" mosaic string -> CSS grid-template-areas. Repeated
// letters span cells, each unique letter becomes one Chart.js canvas.
const MOSAIC = "AAA;BBC;DEF";
// Air-quality tiers use the traffic-light semantic exception (good/warning/bad)
const SEMANTIC = { Good: t.palette[0], Moderate: t.amber, Poor: t.palette[4] };

// Columns: set these to your data's column names
const PANEL = "Panel"; // role: extra
const X = "Category or reading"; // role: x
const Y = "Value"; // role: y

// Data: 30-day weather station dashboard, one row per mark, tagged with its panel (deterministic LCG)
const data = (() => {
  let state = 11;
  const rand = () => {
    state = (1103515245 * state + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
  const rows = [];
  const numDays = 30;
  for (let i = 0; i < numDays; i++) {
    const temp = 14 + 6 * Math.sin((i / numDays) * Math.PI) + (rand() - 0.5) * 3;
    rows.push({ [PANEL]: "A", [X]: `Day ${i + 1}`, [Y]: Number(temp.toFixed(1)) });
  }
  ["Jan", "Feb", "Mar", "Apr", "May", "Jun"].forEach((m) =>
    rows.push({ [PANEL]: "B", [X]: m, [Y]: Math.round(40 + rand() * 60) })
  );
  for (let i = 0; i < 35; i++) {
    const wind = Number((5 + rand() * 25).toFixed(1));
    const humidity = Math.max(20, Math.min(95, 75 - wind * 1.1 + (rand() - 0.5) * 25));
    rows.push({ [PANEL]: "C", [X]: String(wind), [Y]: Number(humidity.toFixed(1)) });
  }
  // day counts per category, each panel sums to the 30 days
  [["D", "Sunny", 13], ["D", "Cloudy", 9], ["D", "Rainy", 6], ["D", "Snow", 2],
   ["E", "N", 8], ["E", "E", 11], ["E", "S", 6], ["E", "W", 5],
   ["F", "Good", 18], ["F", "Moderate", 9], ["F", "Poor", 3]].forEach(([p, label, n]) =>
    rows.push({ [PANEL]: p, [X]: label, [Y]: n })
  );
  return rows;
})();

// Plot: reads only data and the constants above
const panelRows = (id) => data.filter((d) => d[PANEL] === id && d[Y] != null);
const mosaicRows = MOSAIC.split(";");
const gridTemplateAreas = mosaicRows.map((row) => `"${row.split("").join(" ")}"`).join(" ");
const rowsA = panelRows("A");
const rowsB = panelRows("B");
const rowsC = panelRows("C");
const rowsD = panelRows("D");
const rowsE = panelRows("E");
const rowsF = panelRows("F");
const dayStep = Math.ceil(rowsA.length / 6);

const root = document.createElement("div");
root.style.cssText = `
  width: 100%; height: 100%; box-sizing: border-box;
  display: flex; flex-direction: column;
  padding: 22px 26px; background: ${t.pageBg};
  font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
`;
document.getElementById("container").appendChild(root);

const header = document.createElement("div");
header.textContent = "subplot-mosaic · javascript · chartjs · anyplot.ai";
header.style.cssText = `
  color: ${t.ink}; font-size: 22px; font-weight: 600;
  text-align: center; flex-shrink: 0; margin-bottom: 6px;
`;
root.appendChild(header);

const caption = document.createElement("div");
caption.textContent =
  "Mosaic \"AAA;BBC;DEF\" — the dominant trend spans the full width; supporting panels shrink to match their analytical weight";
caption.style.cssText = `
  color: ${t.inkSoft}; font-size: 13px; font-style: italic;
  text-align: center; flex-shrink: 0; margin-bottom: 16px;
`;
root.appendChild(caption);

const grid = document.createElement("div");
grid.style.cssText = `
  flex: 1; min-height: 0;
  display: grid; grid-template-columns: repeat(3, 1fr);
  grid-template-rows: 1.5fr 1.15fr 1fr; grid-template-areas: ${gridTemplateAreas};
  gap: 20px;
`;
root.appendChild(grid);

function makeCell(area) {
  const cell = document.createElement("div");
  cell.style.cssText = `
    grid-area: ${area}; position: relative; min-width: 0; min-height: 0; box-sizing: border-box;
    background: ${t.elevatedBg}; border-radius: 10px; padding: 14px 18px;
  `;
  const canvas = document.createElement("canvas");
  cell.appendChild(canvas);
  grid.appendChild(cell);
  return canvas;
}

const titleFont = (size) => ({ display: true, text: "", color: t.ink, font: { size, weight: "600" }, padding: { bottom: 8 } });
const panelTitle = (text, size) => ({ ...titleFont(size), text });
const axisTicks = (size) => ({ color: t.inkSoft, font: { size } });
const axisTitle = (text, size) => ({ display: true, text, color: t.inkSoft, font: { size } });

// Panel A (dominant, full width): 30-day temperature trend
new Chart(makeCell("A"), {
  type: "line",
  data: {
    labels: rowsA.map((d) => d[X]),
    datasets: [
      {
        label: "Avg Temperature",
        data: rowsA.map((d) => d[Y]),
        borderColor: t.palette[0],
        backgroundColor: (context) => {
          const { ctx, chartArea } = context.chart;
          if (!chartArea) return `${t.palette[0]}00`;
          const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
          gradient.addColorStop(0, `${t.palette[0]}40`);
          gradient.addColorStop(1, `${t.palette[0]}00`);
          return gradient;
        },
        fill: true,
        borderWidth: 2.5,
        pointRadius: 0,
        tension: 0.2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: panelTitle("Daily Avg Temperature (30 Days)", 19),
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: { ...axisTicks(11), autoSkip: false, callback: (_v, i) => (i % dayStep === 0 ? rowsA[i][X] : null) },
        grid: { display: false },
      },
      y: { ticks: axisTicks(12), grid: { color: t.grid }, title: axisTitle("°C", 13) },
    },
  },
});

// Panel B (medium, 2 cols): rainfall by month
new Chart(makeCell("B"), {
  type: "bar",
  data: {
    labels: rowsB.map((d) => d[X]),
    datasets: [{ label: "Rainfall", data: rowsB.map((d) => d[Y]), backgroundColor: t.palette[0], borderWidth: 0 }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { title: panelTitle("Monthly Rainfall", 16), legend: { display: false } },
    scales: {
      x: { ticks: axisTicks(12), grid: { display: false } },
      y: { ticks: axisTicks(11), grid: { color: t.grid }, title: axisTitle("mm", 12), beginAtZero: true },
    },
  },
});

// Panel C (medium, 1 col): wind speed vs. humidity
new Chart(makeCell("C"), {
  type: "scatter",
  data: {
    datasets: [{ label: "Reading", data: rowsC.map((d) => ({ x: Number(d[X]), y: d[Y] })), backgroundColor: t.palette[0], pointRadius: 6.5 }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { title: panelTitle("Wind vs. Humidity", 16), legend: { display: false } },
    scales: {
      x: { ticks: axisTicks(11), grid: { color: t.grid }, title: axisTitle("Wind (km/h)", 12) },
      y: { ticks: axisTicks(11), grid: { color: t.grid }, title: axisTitle("Humidity (%)", 12) },
    },
  },
});

// Panel D (small): weather condition split
new Chart(makeCell("D"), {
  type: "doughnut",
  data: {
    labels: rowsD.map((d) => d[X]),
    datasets: [{ data: rowsD.map((d) => d[Y]), backgroundColor: rowsD.map((_, i) => t.palette[i]), borderColor: t.pageBg, borderWidth: 2 }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: panelTitle("Conditions", 14),
      legend: { position: "bottom", labels: { color: t.inkSoft, font: { size: 12 }, boxWidth: 10, boxHeight: 10 } },
    },
  },
});

// Panel E (small): wind direction frequency
new Chart(makeCell("E"), {
  type: "polarArea",
  data: {
    labels: rowsE.map((d) => d[X]),
    datasets: [{ data: rowsE.map((d) => d[Y]), backgroundColor: rowsE.map((_, i) => `${t.palette[i]}CC`), borderColor: t.pageBg, borderWidth: 1.5 }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: panelTitle("Wind Direction", 14),
      legend: { position: "bottom", labels: { color: t.inkSoft, font: { size: 12 }, boxWidth: 10, boxHeight: 10 } },
    },
    scales: { r: { ticks: { display: false }, grid: { color: t.grid }, angleLines: { color: t.grid } } },
  },
});

// Panel F (small): air-quality tiers (traffic-light semantic colors)
new Chart(makeCell("F"), {
  type: "bar",
  data: {
    labels: rowsF.map((d) => d[X]),
    datasets: [{ data: rowsF.map((d) => d[Y]), backgroundColor: rowsF.map((d, i) => SEMANTIC[d[X]] ?? t.palette[i]), borderWidth: 0, categoryPercentage: 0.7 }],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { title: panelTitle("Air Quality Days", 14), legend: { display: false } },
    scales: {
      x: { ticks: axisTicks(12), grid: { color: t.grid }, beginAtZero: true },
      y: { ticks: axisTicks(12), grid: { display: false } },
    },
  },
});
