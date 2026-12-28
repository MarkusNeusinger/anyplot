// anyplot.ai
// map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-28
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region code"; // role: region
const NAME = "Country"; // role: label
const SHARE = "Renewable share of electricity (%)"; // role: value
const ROW = "Grid row"; // role: row
const COL = "Grid column"; // role: col

// Data: replace this block with your own records, one object per row.
// Row/col positions approximate each country's real position (row 0 = north,
// col 0 = west); values are illustrative, not official statistics.
const data = [
  { [REGION]: "IS", [NAME]: "Iceland", [SHARE]: 85, [ROW]: 0, [COL]: 0 },
  { [REGION]: "NO", [NAME]: "Norway", [SHARE]: 98, [ROW]: 0, [COL]: 4 },
  { [REGION]: "SE", [NAME]: "Sweden", [SHARE]: 65, [ROW]: 0, [COL]: 5 },
  { [REGION]: "FI", [NAME]: "Finland", [SHARE]: 55, [ROW]: 0, [COL]: 6 },
  { [REGION]: "IE", [NAME]: "Ireland", [SHARE]: 40, [ROW]: 1, [COL]: 0 },
  { [REGION]: "GB", [NAME]: "United Kingdom", [SHARE]: 43, [ROW]: 1, [COL]: 1 },
  { [REGION]: "DK", [NAME]: "Denmark", [SHARE]: 62, [ROW]: 1, [COL]: 4 },
  { [REGION]: "BE", [NAME]: "Belgium", [SHARE]: 24, [ROW]: 2, [COL]: 1 },
  { [REGION]: "NL", [NAME]: "Netherlands", [SHARE]: 37, [ROW]: 2, [COL]: 2 },
  { [REGION]: "DE", [NAME]: "Germany", [SHARE]: 46, [ROW]: 2, [COL]: 3 },
  { [REGION]: "CZ", [NAME]: "Czechia", [SHARE]: 18, [ROW]: 2, [COL]: 4 },
  { [REGION]: "PL", [NAME]: "Poland", [SHARE]: 16, [ROW]: 2, [COL]: 5 },
  { [REGION]: "FR", [NAME]: "France", [SHARE]: 25, [ROW]: 3, [COL]: 1 },
  { [REGION]: "CH", [NAME]: "Switzerland", [SHARE]: 74, [ROW]: 3, [COL]: 2 },
  { [REGION]: "AT", [NAME]: "Austria", [SHARE]: 78, [ROW]: 3, [COL]: 3 },
  { [REGION]: "RO", [NAME]: "Romania", [SHARE]: 43, [ROW]: 3, [COL]: 5 },
  { [REGION]: "PT", [NAME]: "Portugal", [SHARE]: 61, [ROW]: 4, [COL]: 0 },
  { [REGION]: "ES", [NAME]: "Spain", [SHARE]: 42, [ROW]: 4, [COL]: 1 },
  { [REGION]: "IT", [NAME]: "Italy", [SHARE]: 37, [ROW]: 4, [COL]: 3 },
  { [REGION]: "GR", [NAME]: "Greece", [SHARE]: 44, [ROW]: 5, [COL]: 4 },
];

// Plot: reads only data and the constants above
const maxRow = Math.max(...data.map((d) => d[ROW]));
const maxCol = Math.max(...data.map((d) => d[COL]));
const known = data.map((d) => d[SHARE]).filter(Number.isFinite);
const [lo, hi] = [Math.min(...known), Math.max(...known)];

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const share = (v) => (Number.isFinite(v) ? (v - lo) / (hi - lo || 1) : NaN);
// white or dark label, whichever contrasts more with the tile color
const luminance = (hex) => {
  const lin = (k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
};
const labelColor = (hex) => (luminance(hex) > 0.18 ? "#1A1A17" : "#F0EFE8");

// Square cells: derive the vertical padding so the grid area has the cells' aspect
const { width: W, height: H } = window.ANYPLOT_SIZE;
const padLeft = 20;
const padRight = 200;
const cell = (W - padLeft - padRight) / (maxCol + 1);
const gridH = cell * (maxRow + 1);
const padV = Math.max(10, (H - 50 - gridH) / 2);
const tileSide = cell - 8;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js has no tile-grid type: a scatter chart supplies the row/col grid and
// draws every tile as a square point; the plugin adds labels and the color bar.
const tilePlugin = {
  id: "tileGrid",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "700 28px sans-serif";
    data.forEach((d, i) => {
      const fill = rampAt(t.seqFields, share(d[SHARE]));
      ctx.fillStyle = labelColor(fill);
      ctx.fillText(d[REGION], scales.x.getPixelForValue(d[COL]), scales.y.getPixelForValue(d[ROW]));
    });

    // Color bar: high values on top
    const barW = 36;
    const barX = chartArea.right + 50;
    const gradient = ctx.createLinearGradient(0, chartArea.bottom, 0, chartArea.top);
    t.seqFields.forEach(([p, c]) => gradient.addColorStop(p, c));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, chartArea.top, barW, chartArea.bottom - chartArea.top);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(barX, chartArea.top, barW, chartArea.bottom - chartArea.top);

    ctx.font = "20px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (let v = Math.ceil(lo / 20) * 20; v <= hi; v += 20) {
      const y = chartArea.bottom - share(v) * (chartArea.bottom - chartArea.top);
      ctx.beginPath();
      ctx.moveTo(barX + barW, y);
      ctx.lineTo(barX + barW + 7, y);
      ctx.stroke();
      ctx.fillText(`${v}%`, barX + barW + 12, y);
    }

    ctx.translate(barX + barW + 76, (chartArea.top + chartArea.bottom) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.font = "20px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.fillText(SHARE, 0, 0);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: SHARE,
        data: data.map((d) => ({ x: d[COL], y: d[ROW], name: d[NAME], value: d[SHARE] })),
        pointStyle: "rect",
        pointRadius: tileSide * 0.64,
        pointHoverRadius: tileSide * 0.64,
        pointBorderWidth: 0,
        backgroundColor: data.map((d) => rampAt(t.seqFields, share(d[SHARE]))),
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: padV, right: padRight, bottom: padV, left: padLeft } },
    plugins: {
      title: {
        display: true,
        text: "Renewable Energy in Europe · map-tilegrid · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24 },
        padding: { bottom: 10 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: { label: (c) => `${c.raw.name}: ${c.raw.value}%` },
      },
    },
    scales: {
      x: { type: "linear", min: -0.5, max: maxCol + 0.5, display: false },
      y: { type: "linear", min: -0.5, max: maxRow + 0.5, reverse: true, display: false },
    },
  },
  plugins: [tilePlugin],
});
