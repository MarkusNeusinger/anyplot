// anyplot.ai
// heatmap-periodic-table: Periodic Table Property Heatmap
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names (period 8 and 9 are the lanthanide and actinide rows)
const SYM = "Symbol"; // role: symbol
const Z = "Atomic number"; // role: atomic_number
const GRP = "Group"; // role: group
const PER = "Period"; // role: period
const EN = "Electronegativity (Pauling scale)"; // role: value

// Data: replace this block with your own records, one object per element
const data = [
  { [SYM]: "H", [Z]: 1, [GRP]: 1, [PER]: 1, [EN]: 2.2 }, { [SYM]: "He", [Z]: 2, [GRP]: 18, [PER]: 1, [EN]: null },
  { [SYM]: "Li", [Z]: 3, [GRP]: 1, [PER]: 2, [EN]: 0.98 }, { [SYM]: "Be", [Z]: 4, [GRP]: 2, [PER]: 2, [EN]: 1.57 }, { [SYM]: "B", [Z]: 5, [GRP]: 13, [PER]: 2, [EN]: 2.04 }, { [SYM]: "C", [Z]: 6, [GRP]: 14, [PER]: 2, [EN]: 2.55 }, { [SYM]: "N", [Z]: 7, [GRP]: 15, [PER]: 2, [EN]: 3.04 }, { [SYM]: "O", [Z]: 8, [GRP]: 16, [PER]: 2, [EN]: 3.44 }, { [SYM]: "F", [Z]: 9, [GRP]: 17, [PER]: 2, [EN]: 3.98 }, { [SYM]: "Ne", [Z]: 10, [GRP]: 18, [PER]: 2, [EN]: null },
  { [SYM]: "Na", [Z]: 11, [GRP]: 1, [PER]: 3, [EN]: 0.93 }, { [SYM]: "Mg", [Z]: 12, [GRP]: 2, [PER]: 3, [EN]: 1.31 }, { [SYM]: "Al", [Z]: 13, [GRP]: 13, [PER]: 3, [EN]: 1.61 }, { [SYM]: "Si", [Z]: 14, [GRP]: 14, [PER]: 3, [EN]: 1.9 }, { [SYM]: "P", [Z]: 15, [GRP]: 15, [PER]: 3, [EN]: 2.19 }, { [SYM]: "S", [Z]: 16, [GRP]: 16, [PER]: 3, [EN]: 2.58 }, { [SYM]: "Cl", [Z]: 17, [GRP]: 17, [PER]: 3, [EN]: 3.16 }, { [SYM]: "Ar", [Z]: 18, [GRP]: 18, [PER]: 3, [EN]: null },
  { [SYM]: "K", [Z]: 19, [GRP]: 1, [PER]: 4, [EN]: 0.82 }, { [SYM]: "Ca", [Z]: 20, [GRP]: 2, [PER]: 4, [EN]: 1 }, { [SYM]: "Sc", [Z]: 21, [GRP]: 3, [PER]: 4, [EN]: 1.36 }, { [SYM]: "Ti", [Z]: 22, [GRP]: 4, [PER]: 4, [EN]: 1.54 }, { [SYM]: "V", [Z]: 23, [GRP]: 5, [PER]: 4, [EN]: 1.63 }, { [SYM]: "Cr", [Z]: 24, [GRP]: 6, [PER]: 4, [EN]: 1.66 }, { [SYM]: "Mn", [Z]: 25, [GRP]: 7, [PER]: 4, [EN]: 1.55 }, { [SYM]: "Fe", [Z]: 26, [GRP]: 8, [PER]: 4, [EN]: 1.83 }, { [SYM]: "Co", [Z]: 27, [GRP]: 9, [PER]: 4, [EN]: 1.88 }, { [SYM]: "Ni", [Z]: 28, [GRP]: 10, [PER]: 4, [EN]: 1.91 }, { [SYM]: "Cu", [Z]: 29, [GRP]: 11, [PER]: 4, [EN]: 1.9 }, { [SYM]: "Zn", [Z]: 30, [GRP]: 12, [PER]: 4, [EN]: 1.65 }, { [SYM]: "Ga", [Z]: 31, [GRP]: 13, [PER]: 4, [EN]: 1.81 }, { [SYM]: "Ge", [Z]: 32, [GRP]: 14, [PER]: 4, [EN]: 2.01 }, { [SYM]: "As", [Z]: 33, [GRP]: 15, [PER]: 4, [EN]: 2.18 }, { [SYM]: "Se", [Z]: 34, [GRP]: 16, [PER]: 4, [EN]: 2.55 }, { [SYM]: "Br", [Z]: 35, [GRP]: 17, [PER]: 4, [EN]: 2.96 }, { [SYM]: "Kr", [Z]: 36, [GRP]: 18, [PER]: 4, [EN]: 3 },
  { [SYM]: "Rb", [Z]: 37, [GRP]: 1, [PER]: 5, [EN]: 0.82 }, { [SYM]: "Sr", [Z]: 38, [GRP]: 2, [PER]: 5, [EN]: 0.95 }, { [SYM]: "Y", [Z]: 39, [GRP]: 3, [PER]: 5, [EN]: 1.22 }, { [SYM]: "Zr", [Z]: 40, [GRP]: 4, [PER]: 5, [EN]: 1.33 }, { [SYM]: "Nb", [Z]: 41, [GRP]: 5, [PER]: 5, [EN]: 1.6 }, { [SYM]: "Mo", [Z]: 42, [GRP]: 6, [PER]: 5, [EN]: 2.16 }, { [SYM]: "Tc", [Z]: 43, [GRP]: 7, [PER]: 5, [EN]: 1.9 }, { [SYM]: "Ru", [Z]: 44, [GRP]: 8, [PER]: 5, [EN]: 2.2 }, { [SYM]: "Rh", [Z]: 45, [GRP]: 9, [PER]: 5, [EN]: 2.28 }, { [SYM]: "Pd", [Z]: 46, [GRP]: 10, [PER]: 5, [EN]: 2.2 }, { [SYM]: "Ag", [Z]: 47, [GRP]: 11, [PER]: 5, [EN]: 1.93 }, { [SYM]: "Cd", [Z]: 48, [GRP]: 12, [PER]: 5, [EN]: 1.69 }, { [SYM]: "In", [Z]: 49, [GRP]: 13, [PER]: 5, [EN]: 1.78 }, { [SYM]: "Sn", [Z]: 50, [GRP]: 14, [PER]: 5, [EN]: 1.96 }, { [SYM]: "Sb", [Z]: 51, [GRP]: 15, [PER]: 5, [EN]: 2.05 }, { [SYM]: "Te", [Z]: 52, [GRP]: 16, [PER]: 5, [EN]: 2.1 }, { [SYM]: "I", [Z]: 53, [GRP]: 17, [PER]: 5, [EN]: 2.66 }, { [SYM]: "Xe", [Z]: 54, [GRP]: 18, [PER]: 5, [EN]: 2.6 },
  { [SYM]: "Cs", [Z]: 55, [GRP]: 1, [PER]: 6, [EN]: 0.79 }, { [SYM]: "Ba", [Z]: 56, [GRP]: 2, [PER]: 6, [EN]: 0.89 }, { [SYM]: "Hf", [Z]: 72, [GRP]: 4, [PER]: 6, [EN]: 1.3 }, { [SYM]: "Ta", [Z]: 73, [GRP]: 5, [PER]: 6, [EN]: 1.5 }, { [SYM]: "W", [Z]: 74, [GRP]: 6, [PER]: 6, [EN]: 2.36 }, { [SYM]: "Re", [Z]: 75, [GRP]: 7, [PER]: 6, [EN]: 1.9 }, { [SYM]: "Os", [Z]: 76, [GRP]: 8, [PER]: 6, [EN]: 2.2 }, { [SYM]: "Ir", [Z]: 77, [GRP]: 9, [PER]: 6, [EN]: 2.2 }, { [SYM]: "Pt", [Z]: 78, [GRP]: 10, [PER]: 6, [EN]: 2.28 }, { [SYM]: "Au", [Z]: 79, [GRP]: 11, [PER]: 6, [EN]: 2.54 }, { [SYM]: "Hg", [Z]: 80, [GRP]: 12, [PER]: 6, [EN]: 2 }, { [SYM]: "Tl", [Z]: 81, [GRP]: 13, [PER]: 6, [EN]: 1.62 }, { [SYM]: "Pb", [Z]: 82, [GRP]: 14, [PER]: 6, [EN]: 2.33 }, { [SYM]: "Bi", [Z]: 83, [GRP]: 15, [PER]: 6, [EN]: 2.02 }, { [SYM]: "Po", [Z]: 84, [GRP]: 16, [PER]: 6, [EN]: 2 }, { [SYM]: "At", [Z]: 85, [GRP]: 17, [PER]: 6, [EN]: 2.2 }, { [SYM]: "Rn", [Z]: 86, [GRP]: 18, [PER]: 6, [EN]: 2.2 },
  { [SYM]: "Fr", [Z]: 87, [GRP]: 1, [PER]: 7, [EN]: 0.7 }, { [SYM]: "Ra", [Z]: 88, [GRP]: 2, [PER]: 7, [EN]: 0.9 }, { [SYM]: "Rf", [Z]: 104, [GRP]: 4, [PER]: 7, [EN]: null }, { [SYM]: "Db", [Z]: 105, [GRP]: 5, [PER]: 7, [EN]: null }, { [SYM]: "Sg", [Z]: 106, [GRP]: 6, [PER]: 7, [EN]: null }, { [SYM]: "Bh", [Z]: 107, [GRP]: 7, [PER]: 7, [EN]: null }, { [SYM]: "Hs", [Z]: 108, [GRP]: 8, [PER]: 7, [EN]: null }, { [SYM]: "Mt", [Z]: 109, [GRP]: 9, [PER]: 7, [EN]: null }, { [SYM]: "Ds", [Z]: 110, [GRP]: 10, [PER]: 7, [EN]: null }, { [SYM]: "Rg", [Z]: 111, [GRP]: 11, [PER]: 7, [EN]: null }, { [SYM]: "Cn", [Z]: 112, [GRP]: 12, [PER]: 7, [EN]: null }, { [SYM]: "Nh", [Z]: 113, [GRP]: 13, [PER]: 7, [EN]: null }, { [SYM]: "Fl", [Z]: 114, [GRP]: 14, [PER]: 7, [EN]: null }, { [SYM]: "Mc", [Z]: 115, [GRP]: 15, [PER]: 7, [EN]: null }, { [SYM]: "Lv", [Z]: 116, [GRP]: 16, [PER]: 7, [EN]: null }, { [SYM]: "Ts", [Z]: 117, [GRP]: 17, [PER]: 7, [EN]: null }, { [SYM]: "Og", [Z]: 118, [GRP]: 18, [PER]: 7, [EN]: null },
  { [SYM]: "La", [Z]: 57, [GRP]: 3, [PER]: 8, [EN]: 1.1 }, { [SYM]: "Ce", [Z]: 58, [GRP]: 4, [PER]: 8, [EN]: 1.12 }, { [SYM]: "Pr", [Z]: 59, [GRP]: 5, [PER]: 8, [EN]: 1.13 }, { [SYM]: "Nd", [Z]: 60, [GRP]: 6, [PER]: 8, [EN]: 1.14 }, { [SYM]: "Pm", [Z]: 61, [GRP]: 7, [PER]: 8, [EN]: null }, { [SYM]: "Sm", [Z]: 62, [GRP]: 8, [PER]: 8, [EN]: 1.17 }, { [SYM]: "Eu", [Z]: 63, [GRP]: 9, [PER]: 8, [EN]: null }, { [SYM]: "Gd", [Z]: 64, [GRP]: 10, [PER]: 8, [EN]: 1.2 }, { [SYM]: "Tb", [Z]: 65, [GRP]: 11, [PER]: 8, [EN]: null }, { [SYM]: "Dy", [Z]: 66, [GRP]: 12, [PER]: 8, [EN]: 1.22 }, { [SYM]: "Ho", [Z]: 67, [GRP]: 13, [PER]: 8, [EN]: 1.23 }, { [SYM]: "Er", [Z]: 68, [GRP]: 14, [PER]: 8, [EN]: 1.24 }, { [SYM]: "Tm", [Z]: 69, [GRP]: 15, [PER]: 8, [EN]: 1.25 }, { [SYM]: "Yb", [Z]: 70, [GRP]: 16, [PER]: 8, [EN]: null }, { [SYM]: "Lu", [Z]: 71, [GRP]: 17, [PER]: 8, [EN]: 1.27 },
  { [SYM]: "Ac", [Z]: 89, [GRP]: 3, [PER]: 9, [EN]: 1.1 }, { [SYM]: "Th", [Z]: 90, [GRP]: 4, [PER]: 9, [EN]: 1.3 }, { [SYM]: "Pa", [Z]: 91, [GRP]: 5, [PER]: 9, [EN]: 1.5 }, { [SYM]: "U", [Z]: 92, [GRP]: 6, [PER]: 9, [EN]: 1.38 }, { [SYM]: "Np", [Z]: 93, [GRP]: 7, [PER]: 9, [EN]: 1.36 }, { [SYM]: "Pu", [Z]: 94, [GRP]: 8, [PER]: 9, [EN]: 1.28 }, { [SYM]: "Am", [Z]: 95, [GRP]: 9, [PER]: 9, [EN]: 1.3 }, { [SYM]: "Cm", [Z]: 96, [GRP]: 10, [PER]: 9, [EN]: 1.3 }, { [SYM]: "Bk", [Z]: 97, [GRP]: 11, [PER]: 9, [EN]: null }, { [SYM]: "Cf", [Z]: 98, [GRP]: 12, [PER]: 9, [EN]: null }, { [SYM]: "Es", [Z]: 99, [GRP]: 13, [PER]: 9, [EN]: null }, { [SYM]: "Fm", [Z]: 100, [GRP]: 14, [PER]: 9, [EN]: null }, { [SYM]: "Md", [Z]: 101, [GRP]: 15, [PER]: 9, [EN]: null }, { [SYM]: "No", [Z]: 102, [GRP]: 16, [PER]: 9, [EN]: null }, { [SYM]: "Lr", [Z]: 103, [GRP]: 17, [PER]: 9, [EN]: null },
];

// Plot: reads only data and the constants above
const MAIN_PERIODS = Math.max(...data.map((d) => d[PER]).filter((p) => p <= 7));
const F_ROW_GAP = 0.5; // extra row of space that sets the f-block apart
const rowOf = (p) => (p > MAIN_PERIODS ? p + F_ROW_GAP : p);
const GROUPS = Math.max(...data.map((d) => d[GRP]));
const LAST_ROW = rowOf(Math.max(...data.map((d) => d[PER])));

// Tile geometry: one grid step in CSS pixels, square tiles with a small gap
const PAD_TOP = 14;
const TITLE_H = 66; // title and subtitle block above the group numbers
const AXIS_H = 26; // height reserved for the group labels
const BAR_H = 112; // colorbar, its ticks and its title below the table
const STEP = Math.floor(
  Math.min(
    (window.ANYPLOT_SIZE.width - 48) / GROUPS,
    (window.ANYPLOT_SIZE.height - PAD_TOP - TITLE_H - AXIS_H - BAR_H) / LAST_ROW,
  ),
);
const MARGIN_X = Math.floor((window.ANYPLOT_SIZE.width - GROUPS * STEP) / 2);
const TILE = STEP - 6;
const AXIS_W = 22; // width reserved for the period labels

// Colour at v (0..1) along the Imprint fields ramp (colored cells fill the plot)
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Text colour with the higher contrast against the tile (dark ink or light ink)
const DARK_TEXT = "#1A1A17";
const LIGHT_TEXT = "#F0EFE8";
const luminance = (hex) => {
  const lin = (k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
};
const textOn = (hex) => {
  const l = luminance(hex);
  return (l + 0.05) / (luminance(DARK_TEXT) + 0.05) >= (luminance(LIGHT_TEXT) + 0.05) / (l + 0.05) ? DARK_TEXT : LIGHT_TEXT;
};

const values = data.map((d) => d[EN]).filter((v) => v != null);
const lo = Math.min(...values);
const hi = Math.max(...values);
const NULL_BG = window.ANYPLOT_THEME === "light" ? "#D4D1CA" : "#2C2C29";
const tileColor = (d) => (d[EN] == null ? NULL_BG : rampAt(t.seqFields, (d[EN] - lo) / (hi - lo)));

// Gaps in group 3 of periods 6 and 7 hold a marker that points to the f-block rows
const markers = [...new Set(data.filter((d) => d[PER] > MAIN_PERIODS).map((d) => d[PER]))].map((p, i) => ({
  x: Math.min(...data.filter((d) => d[PER] === p).map((d) => d[GRP])),
  y: MAIN_PERIODS - 1 + i,
  label: "*".repeat(i + 1),
}));

// Text on tiles, f-block row names and the colorbar, drawn on the chart's canvas
const tileText = {
  id: "tileText",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const font = (px, bold) => `${bold ? "bold " : ""}${px}px system-ui, sans-serif`;
    ctx.save();
    chart.getDatasetMeta(0).data.forEach((pt, i) => {
      const d = data[i];
      const fg = d[EN] == null ? t.inkSoft : textOn(tileColor(d));
      ctx.fillStyle = fg;
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.font = font(Math.round(TILE * 0.21));
      ctx.fillText(String(d[Z]), pt.x - TILE / 2 + 4, pt.y - TILE / 2 + 3);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.font = font(Math.round(TILE * 0.37), true);
      ctx.fillText(d[SYM], pt.x, pt.y + TILE * 0.07);
      if (d[EN] != null) {
        ctx.textBaseline = "bottom";
        ctx.font = font(Math.round(TILE * 0.19));
        ctx.fillText(d[EN].toFixed(2), pt.x, pt.y + TILE / 2 - 3);
      }
    });
    chart.getDatasetMeta(1).data.forEach((pt, i) => {
      ctx.fillStyle = t.inkSoft;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.font = font(Math.round(TILE * 0.3), true);
      ctx.fillText(markers[i].label, pt.x, pt.y + 3);
    });
    // names of the two detached rows, left of group 3
    const xs = chart.scales.x;
    const ys = chart.scales.y;
    const fRows = [...new Set(data.filter((d) => d[PER] > MAIN_PERIODS).map((d) => d[PER]))];
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.font = font(14);
    fRows.forEach((p, i) => ctx.fillText(["Ln", "An"][i] ?? "", xs.getPixelForValue(3) - TILE / 2 - 6, ys.getPixelForValue(rowOf(p))));

    // colorbar under the table, same ramp as the tiles
    const { left, right, bottom } = chart.chartArea;
    const barY = bottom + 26;
    const grad = ctx.createLinearGradient(left, 0, right, 0);
    t.seqFields.forEach(([p, hex]) => grad.addColorStop(p, hex));
    ctx.fillStyle = grad;
    ctx.fillRect(left, barY, right - left, 18);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(left + 0.5, barY + 0.5, right - left - 1, 17);
    ctx.font = font(14);
    ctx.textBaseline = "top";
    ctx.fillStyle = t.inkSoft;
    const at = (v) => left + ((v - lo) / (hi - lo)) * (right - left);
    for (let v = Math.ceil(lo * 2) / 2; v < hi; v += 0.5) {
      if (v - lo < 0.25) continue;
      ctx.beginPath();
      ctx.moveTo(at(v), barY + 18);
      ctx.lineTo(at(v), barY + 24);
      ctx.stroke();
      ctx.textAlign = "center";
      ctx.fillText(v.toFixed(1), at(v), barY + 27);
    }
    const lowEl = data.find((d) => d[EN] === lo)[SYM];
    const highEl = data.find((d) => d[EN] === hi)[SYM];
    ctx.textAlign = "left";
    ctx.fillText(`${lo.toFixed(2)} (${lowEl})`, left, barY + 27);
    ctx.textAlign = "right";
    ctx.fillText(`${hi.toFixed(2)} (${highEl})`, right, barY + 27);
    ctx.textAlign = "center";
    ctx.fillStyle = t.ink;
    ctx.font = font(16);
    ctx.fillText(`${EN}`, (left + right) / 2, barY + 52);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const tickStyle = { color: t.inkSoft, font: { size: 14 }, padding: 4 };
const gridRows = Array.from({ length: MAIN_PERIODS }, (_, i) => i + 1);
const gridCols = Array.from({ length: GROUPS }, (_, i) => i + 1);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Elements",
        data: data.map((d) => ({ x: d[GRP], y: rowOf(d[PER]) })),
        pointStyle: "rect",
        radius: TILE / Math.SQRT2,
        hoverRadius: TILE / Math.SQRT2,
        backgroundColor: data.map(tileColor),
        borderWidth: 0,
      },
      {
        label: "Group 3 markers",
        data: markers.map((m) => ({ x: m.x, y: m.y })),
        pointStyle: "rect",
        radius: TILE / Math.SQRT2,
        hoverRadius: TILE / Math.SQRT2,
        backgroundColor: NULL_BG,
        borderWidth: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: MARGIN_X - AXIS_W, right: MARGIN_X, top: PAD_TOP, bottom: window.ANYPLOT_SIZE.height - PAD_TOP - TITLE_H - AXIS_H - LAST_ROW * STEP } },
    plugins: {
      title: { display: true, text: "heatmap-periodic-table · javascript · chartjs · anyplot.ai", color: t.ink, font: { size: 24 }, padding: { top: 0, bottom: 4 } },
      subtitle: { display: true, text: "Electronegativity of all 118 elements, Pauling scale; grey tiles have no defined value", color: t.inkSoft, font: { size: 15, weight: "normal" }, padding: { bottom: 8 } },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        position: "top",
        min: 0.5,
        max: GROUPS + 0.5,
        grid: { display: false },
        border: { display: false },
        ticks: tickStyle,
        afterBuildTicks: (s) => { s.ticks = gridCols.map((value) => ({ value })); },
        afterFit: (s) => { s.height = AXIS_H; },
      },
      y: {
        reverse: true,
        min: 0.5,
        max: LAST_ROW + 0.5,
        grid: { display: false },
        border: { display: false },
        ticks: tickStyle,
        afterBuildTicks: (s) => { s.ticks = gridRows.map((value) => ({ value })); },
        afterFit: (s) => { s.width = AXIS_W; },
      },
    },
  },
  plugins: [tileText],
});
