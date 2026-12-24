// anyplot.ai
// line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
// Magnified window: start and end on x (hours), start and end on y (relative flux)
const WINDOW = { xStart: -1.1, xEnd: 1.1, yStart: 0.9865, yEnd: 0.9915 };
// Inset plot area as fractions of the main plot area (left, right, bottom, top)
const INSET_BOX = { left: 0.57, right: 0.94, bottom: 0.1, top: 0.62 };
// Bands carry a color cue: blue light in blue, visible in brand green, near-infrared in red
const BAND_COLORS = { "B band (440 nm)": "#4467A3", "V band (550 nm)": "#009E73", "I band (800 nm)": "#AE3030" };
const DASHES = [[], [14, 6], [4, 4], [18, 5, 4, 5]];
const FRAME_TONE = t.theme === "light" ? "#6B6A63" : "#A8A79F"; // Imprint muted anchor

// Columns: set these to your data's column names
const TIME = "Time from mid-transit (h)"; // role: x
const FLUX = "Relative flux"; // role: y
const BAND = "Photometric band"; // role: series

// Data: replace this block with your own records, one object per row
// A planet with 10 % of its star's radius crosses a limb-darkened star; one phase-folded curve per band
const data = (() => {
  let seed = 42;
  const uniform = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  const gauss = () => Math.sqrt(-2 * Math.log(1 - uniform())) * Math.cos(2 * Math.PI * uniform());
  const radiusRatio = 0.1;
  const impact = 0.3;
  const speed = Math.sqrt((1 + radiusRatio) ** 2 - impact ** 2) / 1.5; // stellar radii per hour
  const bands = [
    ["B band (440 nm)", 0.68, 0.15],
    ["V band (550 nm)", 0.52, 0.22],
    ["I band (800 nm)", 0.33, 0.28],
  ];
  const rows = [];
  for (const [band, u1, u2] of bands) {
    for (let k = 0; k <= 1200; k++) {
      const hours = -20 + k / 30;
      const z = Math.hypot(impact, speed * hours);
      const mu = Math.sqrt(Math.max(0, 1 - Math.min(z, 1) ** 2));
      const intensity = 1 - u1 * (1 - mu) - u2 * (1 - mu) ** 2;
      const covered = Math.min(1, Math.max(0, (1 + radiusRatio - z) / (2 * radiusRatio)));
      const deficit = (radiusRatio ** 2 * covered * intensity) / (1 - u1 / 3 - u2 / 6);
      rows.push({
        [TIME]: Math.round(hours * 1000) / 1000,
        [BAND]: band,
        [FLUX]: Math.round((1 - deficit + 0.00005 * gauss()) * 1e6) / 1e6,
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[TIME] != null);
const bands = [...new Set(rows.map((d) => d[BAND]))];
const times = rows.map((d) => d[TIME]);
const fluxes = rows.map((d) => d[FLUX]).filter((v) => v != null);
const [fluxLo, fluxHi] = [Math.min(...fluxes, WINDOW.yStart), Math.max(...fluxes, WINDOW.yEnd)];
const fluxSpan = fluxHi - fluxLo || 1;
// Tick labels with as many decimals as the tick step needs; bound ticks are left out so no label is rounded
const decimalTicks = (size) => ({
  color: t.inkSoft,
  font: { size },
  includeBounds: false,
  callback: (v, i, ticks) => {
    const step = ticks.length > 1 ? Math.abs(ticks[1].value - ticks[0].value) : 1;
    return v.toFixed(Math.max(0, Math.ceil(-Math.log10(step) - 1e-9)));
  },
});

const seriesFor = () =>
  bands.map((band, i) => ({
    label: band,
    data: rows.filter((d) => d[BAND] === band).map((d) => ({ x: d[TIME], y: d[FLUX] })),
    borderColor: BAND_COLORS[band] ?? t.palette[i],
    backgroundColor: BAND_COLORS[band] ?? t.palette[i],
    borderDash: DASHES[i % DASHES.length],
    borderWidth: 3,
    pointRadius: 0,
    pointHoverRadius: 4,
    showLine: true,
    spanGaps: false,
  }));

const guide = (label, points, width) => ({
  label,
  data: points.map(([x, y]) => ({ x, y })),
  borderColor: FRAME_TONE,
  borderWidth: width,
  pointRadius: 0,
  pointHoverRadius: 0,
  showLine: true,
  guide: true,
  order: -1, // drawn after the curves, so the frame lies above them
});

const { xStart, xEnd, yStart, yEnd } = WINDOW;
const mainCanvas = document.createElement("canvas");
const container = document.getElementById("container");
container.appendChild(mainCanvas);

const main = new Chart(mainCanvas, {
  type: "scatter",
  data: {
    datasets: [
      ...seriesFor(),
      guide("Window", [[xStart, yStart], [xEnd, yStart], [xEnd, yEnd], [xStart, yEnd], [xStart, yStart]], 1.6),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 16, right: 28, top: 8, bottom: 8 } },
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      title: {
        display: true,
        text: "Exoplanet Transit · line-zoomed-inset · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 20, weight: "600" },
        padding: { top: 6, bottom: 10 },
      },
      legend: {
        display: bands.length > 1,
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 44,
          boxHeight: 3,
          padding: 22,
          filter: (item, chartData) => !chartData.datasets[item.datasetIndex].guide,
          // Each key is one plain line in its curve's width and dash pattern
          generateLabels: (chart) =>
            Chart.defaults.plugins.legend.labels.generateLabels(chart).map((item) => ({
              ...item,
              lineWidth: 3,
              pointStyle: "line",
              lineDash: chart.data.datasets[item.datasetIndex].borderDash,
            })),
          usePointStyle: true,
          pointStyleWidth: 44,
        },
      },
      tooltip: { filter: (item) => !item.dataset.guide },
    },
    scales: {
      x: {
        type: "linear",
        min: Math.min(...times),
        max: Math.max(...times),
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { display: false },
        title: { display: true, text: TIME, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: fluxLo - 0.32 * fluxSpan,
        max: fluxHi + 0.08 * fluxSpan,
        ticks: decimalTicks(14),
        grid: { color: t.grid },
        border: { display: false },
        title: { display: true, text: FLUX, color: t.ink, font: { size: 16 } },
      },
    },
  },
});

// Inset: placed in the empty lower right of the main plot area, opaque, its plot area read back after layout
const area = main.chartArea;
const insetBox = document.createElement("div");
const tickRoom = { right: 64, bottom: 30, pad: 0 };
Object.assign(insetBox.style, {
  position: "absolute",
  left: `${area.left + INSET_BOX.left * area.width - tickRoom.pad}px`,
  top: `${area.bottom - INSET_BOX.top * area.height - tickRoom.pad}px`,
  width: `${(INSET_BOX.right - INSET_BOX.left) * area.width + tickRoom.right}px`,
  height: `${(INSET_BOX.top - INSET_BOX.bottom) * area.height + tickRoom.bottom}px`,
  background: t.elevatedBg,
});
container.appendChild(insetBox);
const insetCanvas = document.createElement("canvas");
insetBox.appendChild(insetCanvas);

const frameBorder = { display: true, color: FRAME_TONE, width: 1.6 };
const hiddenSide = { display: true, ticks: { display: false }, grid: { display: false }, border: frameBorder };
// Tickless closing axes take no room, so the panel's left and top edges lie on the border
const flushLeft = (scale) => { scale.width = 0; };
const flushTop = (scale) => { scale.height = 0; };
const inset = new Chart(insetCanvas, {
  type: "scatter",
  data: { datasets: seriesFor() },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 0 },
    plugins: { legend: { display: false }, title: { display: false } },
    scales: {
      x: {
        type: "linear",
        min: xStart,
        max: xEnd,
        ticks: { ...decimalTicks(13), maxTicksLimit: 7 },
        grid: { color: t.grid },
        border: frameBorder,
      },
      y: {
        type: "linear",
        position: "right",
        min: yStart,
        max: yEnd,
        // No half-label reserve above and below, so the border sits on the panel's edge
        afterFit: (scale) => { scale.paddingTop = 0; scale.paddingBottom = 0; },
        ticks: { ...decimalTicks(13), maxTicksLimit: 7 },
        grid: { color: t.grid },
        border: frameBorder,
      },
      xTop: { ...hiddenSide, type: "linear", position: "top", axis: "x", min: xStart, max: xEnd, afterFit: flushTop },
      yLeft: { ...hiddenSide, type: "linear", position: "left", axis: "y", min: yStart, max: yEnd, afterFit: flushLeft },
    },
  },
});

// Connectors: join matching corners on the side away from the inset, so both lines pass outside frame and inset
const box = insetBox.getBoundingClientRect();
const origin = mainCanvas.getBoundingClientRect();
const toMain = (px, py) => [
  main.scales.x.getValueForPixel(px + box.left - origin.left),
  main.scales.y.getValueForPixel(py + box.top - origin.top),
];
const ia = inset.chartArea;
const insetRight = toMain(ia.left, ia.top)[0] > xEnd;
const [frameX, insetPx] = insetRight ? [xStart, ia.left] : [xEnd, ia.right];
main.data.datasets.push(
  guide("Connector top", [[frameX, yEnd], toMain(insetPx, ia.top)], 1.1),
  guide("Connector bottom", [[frameX, yStart], toMain(insetPx, ia.bottom)], 1.1)
);
main.update();
