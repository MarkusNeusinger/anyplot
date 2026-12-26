// anyplot.ai
// treemap-basic: Basic Treemap
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-21
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
// Squarified treemap layout: rows of rectangles whose aspect ratios stay close to 1
const worstRatio = (row, side) => {
  const sum = row.reduce((a, r) => a + r.area, 0);
  const areas = row.map((r) => r.area);
  return Math.max((side * side * Math.max(...areas)) / (sum * sum), (sum * sum) / (side * side * Math.min(...areas)));
};
const squarify = (items, x, y, w, h) => {
  const out = [];
  let rest = [...items].sort((a, b) => b.area - a.area);
  while (rest.length) {
    const side = Math.min(w, h);
    const row = [rest[0]];
    let i = 1;
    while (i < rest.length && worstRatio([...row, rest[i]], side) <= worstRatio(row, side)) row.push(rest[i++]);
    rest = rest.slice(i);
    const sum = row.reduce((a, r) => a + r.area, 0);
    const thick = sum / (w >= h ? h : w);
    let pos = w >= h ? y : x;
    for (const r of row) {
      const len = r.area / thick;
      out.push(w >= h ? { ...r, x0: x, x1: x + thick, y0: pos, y1: pos + len } : { ...r, x0: pos, x1: pos + len, y0: y, y1: y + thick });
      pos += len;
    }
    if (w >= h) { x += thick; w -= thick; } else { y += thick; h -= thick; }
  }
  return out;
};
// Blend a hex color toward another by f (0..1) in sRGB
const mix = (c0, c1, f) => {
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const luminance = (c) => {
  const lin = [0, 1, 2].map((k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};

// Columns: set these to your data's column names
const FOLDER = "Folder";  // role: category
const CONTENT = "Content";  // role: subcategory
const SIZE = "Disk usage (GB)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [FOLDER]: "Media", [CONTENT]: "Videos", [SIZE]: 312 },
  { [FOLDER]: "Media", [CONTENT]: "Photos", [SIZE]: 184 },
  { [FOLDER]: "Media", [CONTENT]: "Music", [SIZE]: 46 },
  { [FOLDER]: "Media", [CONTENT]: "Podcasts", [SIZE]: 12 },
  { [FOLDER]: "Projects", [CONTENT]: "Datasets", [SIZE]: 205 },
  { [FOLDER]: "Projects", [CONTENT]: "Container images", [SIZE]: 96 },
  { [FOLDER]: "Projects", [CONTENT]: "Build caches", [SIZE]: 58 },
  { [FOLDER]: "Projects", [CONTENT]: "Virtual envs", [SIZE]: 31 },
  { [FOLDER]: "Projects", [CONTENT]: "Source code", [SIZE]: 22 },
  { [FOLDER]: "Applications", [CONTENT]: "Games", [SIZE]: 140 },
  { [FOLDER]: "Applications", [CONTENT]: "Creative suite", [SIZE]: 38 },
  { [FOLDER]: "Applications", [CONTENT]: "Dev tools", [SIZE]: 27 },
  { [FOLDER]: "Applications", [CONTENT]: "Browsers", [SIZE]: 6 },
  { [FOLDER]: "System", [CONTENT]: "OS files", [SIZE]: 42 },
  { [FOLDER]: "System", [CONTENT]: "Swap & hibernate", [SIZE]: 24 },
  { [FOLDER]: "System", [CONTENT]: "Logs", [SIZE]: 4 },
  { [FOLDER]: "Downloads", [CONTENT]: "Installers", [SIZE]: 34 },
  { [FOLDER]: "Downloads", [CONTENT]: "Archives", [SIZE]: 29 },
  { [FOLDER]: "Downloads", [CONTENT]: "Misc", [SIZE]: 9 },
  { [FOLDER]: "Documents", [CONTENT]: "PDFs", [SIZE]: 18 },
  { [FOLDER]: "Documents", [CONTENT]: "Presentations", [SIZE]: 11 },
  { [FOLDER]: "Documents", [CONTENT]: "Spreadsheets", [SIZE]: 7 },
  { [FOLDER]: "Documents", [CONTENT]: "Text notes", [SIZE]: 2 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[FOLDER] != null && Number.isFinite(d[SIZE]) && d[SIZE] > 0);
const folders = [...new Set(rows.map((d) => d[FOLDER]))];
// Folders past the palette's eighth hue share the muted "other / rest" anchor instead of recycling a hue
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";
const color = Object.fromEntries(folders.map((f, i) => [f, t.palette[i] ?? MUTED]));

// Layout space shaped like the plot area (canvas minus title and legend), so squares look square
const W = window.ANYPLOT_SIZE.width - 40;
const H = window.ANYPLOT_SIZE.height - 130;
const total = rows.reduce((a, d) => a + d[SIZE], 0);
const blocks = squarify(
  folders.map((f) => ({ folder: f, area: (rows.filter((d) => d[FOLDER] === f).reduce((a, d) => a + d[SIZE], 0) / total) * W * H })),
  0, 0, W, H,
);
const tiles = blocks.flatMap((b) => {
  const members = rows.filter((d) => d[FOLDER] === b.folder);
  const blockTotal = members.reduce((a, d) => a + d[SIZE], 0);
  const cells = squarify(
    members.map((d) => ({ folder: b.folder, name: d[CONTENT] ?? d[FOLDER], value: d[SIZE], area: (d[SIZE] / blockTotal) * b.area })),
    b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0,
  );
  // Shading intensity marks the second level: the largest item is the full category color
  return cells.map((c, j) => ({ ...c, fill: mix(color[b.folder], t.pageBg, cells.length > 1 ? (0.42 * j) / (cells.length - 1) : 0) }));
});
const outline = (r) => [
  { x: r.x0, y: r.y0 }, { x: r.x1, y: r.y0 }, { x: r.x1, y: r.y1 }, { x: r.x0, y: r.y1 }, { x: r.x0, y: r.y0 },
];

const datasets = [
  ...tiles.map((c) => ({
    label: `${c.folder} / ${c.name} · ${SIZE}: ${c.value}`,
    data: outline(c),
    showLine: true,
    fill: "shape",
    backgroundColor: c.fill,
    borderColor: t.pageBg,
    borderWidth: 1.5,
    pointRadius: 0,
    pointHoverRadius: 0,
    tile: c,
  })),
  // Thick page-colored outlines mark the category boundaries above the item borders
  ...blocks.map((b) => ({
    label: b.folder,
    data: outline(b),
    showLine: true,
    fill: false,
    borderColor: t.pageBg,
    borderWidth: 6,
    order: -1,
    pointRadius: 0,
    pointHoverRadius: 0,
  })),
];

// Labels on the rectangles large enough to hold them, in the ink that contrasts with the fill
const tileLabels = {
  id: "tileLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const ds of chart.data.datasets) {
      const c = ds.tile;
      if (!c) continue;
      const left = scales.x.getPixelForValue(c.x0);
      const right = scales.x.getPixelForValue(c.x1);
      const top = scales.y.getPixelForValue(c.y1);
      const bottom = scales.y.getPixelForValue(c.y0);
      const w = right - left;
      const h = bottom - top;
      const big = Math.min(w, h) > 120;
      const nameFont = `600 ${big ? 20 : 15}px sans-serif`;
      const valueFont = `${big ? 17 : 13}px sans-serif`;
      ctx.font = nameFont;
      if (h < 44 || ctx.measureText(c.name).width > w - 14) continue;
      const ink = luminance(c.fill) > 0.2 ? "#1A1A17" : "#F0EFE8";
      const cx = (left + right) / 2;
      const cy = (top + bottom) / 2;
      const gap = big ? 13 : 10;
      ctx.fillStyle = ink;
      ctx.fillText(c.name, cx, cy - gap);
      ctx.font = valueFont;
      ctx.fillText(c.value.toLocaleString("en-US"), cx, cy + gap);
    }
    ctx.restore();
  },
};

// Hover anywhere inside a rectangle (not only at its corner points) picks exactly that tile
Chart.Interaction.modes.insideTile = (chart, e) => {
  const x = chart.scales.x.getValueForPixel(e.x);
  const y = chart.scales.y.getValueForPixel(e.y);
  const i = chart.data.datasets.findIndex((ds) => ds.tile && x >= ds.tile.x0 && x <= ds.tile.x1 && y >= ds.tile.y0 && y <= ds.tile.y1);
  return i < 0 ? [] : [{ element: chart.getDatasetMeta(i).data[0], datasetIndex: i, index: 0 }];
};
Chart.Tooltip.positioners.cursor = (items, pos) => pos;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [tileLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 20, right: 20, bottom: 16 } },
    interaction: { mode: "insideTile", intersect: false },
    elements: { line: { tension: 0 } },
    plugins: {
      title: {
        display: true,
        text: "treemap-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 14, bottom: 8 },
      },
      legend: {
        position: "top",
        onClick: null,
        title: { display: true, text: `${FOLDER} · rectangle area = ${SIZE}`, color: t.inkSoft, font: { size: 15 } },
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 22,
          boxHeight: 16,
          padding: 18,
          generateLabels: () =>
            folders.map((f) => ({ text: `${f}`, fillStyle: color[f], strokeStyle: color[f], lineWidth: 0, fontColor: t.ink })),
        },
      },
      tooltip: {
        position: "cursor",
        filter: (item) => Boolean(item.dataset.tile),
        callbacks: { title: () => "", label: (item) => item.dataset.label },
      },
    },
    scales: {
      x: { type: "linear", display: false, min: 0, max: W },
      y: { type: "linear", display: false, min: 0, max: H },
    },
  },
});
