// anyplot.ai
// heatmap-periodic-table: Periodic Table Property Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
const t = window.ANYPLOT_TOKENS;
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;

// Constants: the canonical table layout, true for any element property
const N_GROUPS = 18;
const LANTHANIDE_FIRST = 57; // La; 15 elements, detached below the main body
const ACTINIDE_FIRST = 89; // Ac; 15 elements
const F_BLOCK_LENGTH = 15;
const F_ROW_LANTHANIDE = 7.5; // rows below period 7, after a half-row gap
const F_ROW_ACTINIDE = 8.5;
const N_ROWS = 9.5;

// Columns: set these to your data's column names
const SYMBOL = "Symbol"; // role: symbol
const ATOMIC_NUMBER = "Atomic number"; // role: atomic_number
const GROUP = "Group"; // role: group
const PERIOD = "Period"; // role: period
const IONIZATION = "First ionization energy (kJ/mol)"; // role: value

// Data: replace this block with your own records, one object per element (NIST values)
const data = [
  { [SYMBOL]: "H", [ATOMIC_NUMBER]: 1, [GROUP]: 1, [PERIOD]: 1, [IONIZATION]: 1312.0 },
  { [SYMBOL]: "He", [ATOMIC_NUMBER]: 2, [GROUP]: 18, [PERIOD]: 1, [IONIZATION]: 2372.3 },
  { [SYMBOL]: "Li", [ATOMIC_NUMBER]: 3, [GROUP]: 1, [PERIOD]: 2, [IONIZATION]: 520.2 },
  { [SYMBOL]: "Be", [ATOMIC_NUMBER]: 4, [GROUP]: 2, [PERIOD]: 2, [IONIZATION]: 899.5 },
  { [SYMBOL]: "B", [ATOMIC_NUMBER]: 5, [GROUP]: 13, [PERIOD]: 2, [IONIZATION]: 800.6 },
  { [SYMBOL]: "C", [ATOMIC_NUMBER]: 6, [GROUP]: 14, [PERIOD]: 2, [IONIZATION]: 1086.5 },
  { [SYMBOL]: "N", [ATOMIC_NUMBER]: 7, [GROUP]: 15, [PERIOD]: 2, [IONIZATION]: 1402.3 },
  { [SYMBOL]: "O", [ATOMIC_NUMBER]: 8, [GROUP]: 16, [PERIOD]: 2, [IONIZATION]: 1313.9 },
  { [SYMBOL]: "F", [ATOMIC_NUMBER]: 9, [GROUP]: 17, [PERIOD]: 2, [IONIZATION]: 1681.0 },
  { [SYMBOL]: "Ne", [ATOMIC_NUMBER]: 10, [GROUP]: 18, [PERIOD]: 2, [IONIZATION]: 2080.7 },
  { [SYMBOL]: "Na", [ATOMIC_NUMBER]: 11, [GROUP]: 1, [PERIOD]: 3, [IONIZATION]: 495.8 },
  { [SYMBOL]: "Mg", [ATOMIC_NUMBER]: 12, [GROUP]: 2, [PERIOD]: 3, [IONIZATION]: 737.7 },
  { [SYMBOL]: "Al", [ATOMIC_NUMBER]: 13, [GROUP]: 13, [PERIOD]: 3, [IONIZATION]: 577.5 },
  { [SYMBOL]: "Si", [ATOMIC_NUMBER]: 14, [GROUP]: 14, [PERIOD]: 3, [IONIZATION]: 786.5 },
  { [SYMBOL]: "P", [ATOMIC_NUMBER]: 15, [GROUP]: 15, [PERIOD]: 3, [IONIZATION]: 1011.8 },
  { [SYMBOL]: "S", [ATOMIC_NUMBER]: 16, [GROUP]: 16, [PERIOD]: 3, [IONIZATION]: 999.6 },
  { [SYMBOL]: "Cl", [ATOMIC_NUMBER]: 17, [GROUP]: 17, [PERIOD]: 3, [IONIZATION]: 1251.2 },
  { [SYMBOL]: "Ar", [ATOMIC_NUMBER]: 18, [GROUP]: 18, [PERIOD]: 3, [IONIZATION]: 1520.6 },
  { [SYMBOL]: "K", [ATOMIC_NUMBER]: 19, [GROUP]: 1, [PERIOD]: 4, [IONIZATION]: 418.8 },
  { [SYMBOL]: "Ca", [ATOMIC_NUMBER]: 20, [GROUP]: 2, [PERIOD]: 4, [IONIZATION]: 589.8 },
  { [SYMBOL]: "Sc", [ATOMIC_NUMBER]: 21, [GROUP]: 3, [PERIOD]: 4, [IONIZATION]: 633.1 },
  { [SYMBOL]: "Ti", [ATOMIC_NUMBER]: 22, [GROUP]: 4, [PERIOD]: 4, [IONIZATION]: 658.8 },
  { [SYMBOL]: "V", [ATOMIC_NUMBER]: 23, [GROUP]: 5, [PERIOD]: 4, [IONIZATION]: 650.9 },
  { [SYMBOL]: "Cr", [ATOMIC_NUMBER]: 24, [GROUP]: 6, [PERIOD]: 4, [IONIZATION]: 652.9 },
  { [SYMBOL]: "Mn", [ATOMIC_NUMBER]: 25, [GROUP]: 7, [PERIOD]: 4, [IONIZATION]: 717.3 },
  { [SYMBOL]: "Fe", [ATOMIC_NUMBER]: 26, [GROUP]: 8, [PERIOD]: 4, [IONIZATION]: 762.5 },
  { [SYMBOL]: "Co", [ATOMIC_NUMBER]: 27, [GROUP]: 9, [PERIOD]: 4, [IONIZATION]: 760.4 },
  { [SYMBOL]: "Ni", [ATOMIC_NUMBER]: 28, [GROUP]: 10, [PERIOD]: 4, [IONIZATION]: 737.1 },
  { [SYMBOL]: "Cu", [ATOMIC_NUMBER]: 29, [GROUP]: 11, [PERIOD]: 4, [IONIZATION]: 745.5 },
  { [SYMBOL]: "Zn", [ATOMIC_NUMBER]: 30, [GROUP]: 12, [PERIOD]: 4, [IONIZATION]: 906.4 },
  { [SYMBOL]: "Ga", [ATOMIC_NUMBER]: 31, [GROUP]: 13, [PERIOD]: 4, [IONIZATION]: 578.8 },
  { [SYMBOL]: "Ge", [ATOMIC_NUMBER]: 32, [GROUP]: 14, [PERIOD]: 4, [IONIZATION]: 762.0 },
  { [SYMBOL]: "As", [ATOMIC_NUMBER]: 33, [GROUP]: 15, [PERIOD]: 4, [IONIZATION]: 947.0 },
  { [SYMBOL]: "Se", [ATOMIC_NUMBER]: 34, [GROUP]: 16, [PERIOD]: 4, [IONIZATION]: 941.0 },
  { [SYMBOL]: "Br", [ATOMIC_NUMBER]: 35, [GROUP]: 17, [PERIOD]: 4, [IONIZATION]: 1139.9 },
  { [SYMBOL]: "Kr", [ATOMIC_NUMBER]: 36, [GROUP]: 18, [PERIOD]: 4, [IONIZATION]: 1350.8 },
  { [SYMBOL]: "Rb", [ATOMIC_NUMBER]: 37, [GROUP]: 1, [PERIOD]: 5, [IONIZATION]: 403.0 },
  { [SYMBOL]: "Sr", [ATOMIC_NUMBER]: 38, [GROUP]: 2, [PERIOD]: 5, [IONIZATION]: 549.5 },
  { [SYMBOL]: "Y", [ATOMIC_NUMBER]: 39, [GROUP]: 3, [PERIOD]: 5, [IONIZATION]: 600.0 },
  { [SYMBOL]: "Zr", [ATOMIC_NUMBER]: 40, [GROUP]: 4, [PERIOD]: 5, [IONIZATION]: 640.1 },
  { [SYMBOL]: "Nb", [ATOMIC_NUMBER]: 41, [GROUP]: 5, [PERIOD]: 5, [IONIZATION]: 652.1 },
  { [SYMBOL]: "Mo", [ATOMIC_NUMBER]: 42, [GROUP]: 6, [PERIOD]: 5, [IONIZATION]: 684.3 },
  { [SYMBOL]: "Tc", [ATOMIC_NUMBER]: 43, [GROUP]: 7, [PERIOD]: 5, [IONIZATION]: 702.0 },
  { [SYMBOL]: "Ru", [ATOMIC_NUMBER]: 44, [GROUP]: 8, [PERIOD]: 5, [IONIZATION]: 710.2 },
  { [SYMBOL]: "Rh", [ATOMIC_NUMBER]: 45, [GROUP]: 9, [PERIOD]: 5, [IONIZATION]: 719.7 },
  { [SYMBOL]: "Pd", [ATOMIC_NUMBER]: 46, [GROUP]: 10, [PERIOD]: 5, [IONIZATION]: 804.4 },
  { [SYMBOL]: "Ag", [ATOMIC_NUMBER]: 47, [GROUP]: 11, [PERIOD]: 5, [IONIZATION]: 731.0 },
  { [SYMBOL]: "Cd", [ATOMIC_NUMBER]: 48, [GROUP]: 12, [PERIOD]: 5, [IONIZATION]: 867.8 },
  { [SYMBOL]: "In", [ATOMIC_NUMBER]: 49, [GROUP]: 13, [PERIOD]: 5, [IONIZATION]: 558.3 },
  { [SYMBOL]: "Sn", [ATOMIC_NUMBER]: 50, [GROUP]: 14, [PERIOD]: 5, [IONIZATION]: 708.6 },
  { [SYMBOL]: "Sb", [ATOMIC_NUMBER]: 51, [GROUP]: 15, [PERIOD]: 5, [IONIZATION]: 834.0 },
  { [SYMBOL]: "Te", [ATOMIC_NUMBER]: 52, [GROUP]: 16, [PERIOD]: 5, [IONIZATION]: 869.3 },
  { [SYMBOL]: "I", [ATOMIC_NUMBER]: 53, [GROUP]: 17, [PERIOD]: 5, [IONIZATION]: 1008.4 },
  { [SYMBOL]: "Xe", [ATOMIC_NUMBER]: 54, [GROUP]: 18, [PERIOD]: 5, [IONIZATION]: 1170.4 },
  { [SYMBOL]: "Cs", [ATOMIC_NUMBER]: 55, [GROUP]: 1, [PERIOD]: 6, [IONIZATION]: 375.7 },
  { [SYMBOL]: "Ba", [ATOMIC_NUMBER]: 56, [GROUP]: 2, [PERIOD]: 6, [IONIZATION]: 502.9 },
  { [SYMBOL]: "Hf", [ATOMIC_NUMBER]: 72, [GROUP]: 4, [PERIOD]: 6, [IONIZATION]: 658.5 },
  { [SYMBOL]: "Ta", [ATOMIC_NUMBER]: 73, [GROUP]: 5, [PERIOD]: 6, [IONIZATION]: 761.0 },
  { [SYMBOL]: "W", [ATOMIC_NUMBER]: 74, [GROUP]: 6, [PERIOD]: 6, [IONIZATION]: 770.0 },
  { [SYMBOL]: "Re", [ATOMIC_NUMBER]: 75, [GROUP]: 7, [PERIOD]: 6, [IONIZATION]: 760.0 },
  { [SYMBOL]: "Os", [ATOMIC_NUMBER]: 76, [GROUP]: 8, [PERIOD]: 6, [IONIZATION]: 840.0 },
  { [SYMBOL]: "Ir", [ATOMIC_NUMBER]: 77, [GROUP]: 9, [PERIOD]: 6, [IONIZATION]: 880.0 },
  { [SYMBOL]: "Pt", [ATOMIC_NUMBER]: 78, [GROUP]: 10, [PERIOD]: 6, [IONIZATION]: 870.0 },
  { [SYMBOL]: "Au", [ATOMIC_NUMBER]: 79, [GROUP]: 11, [PERIOD]: 6, [IONIZATION]: 890.1 },
  { [SYMBOL]: "Hg", [ATOMIC_NUMBER]: 80, [GROUP]: 12, [PERIOD]: 6, [IONIZATION]: 1007.1 },
  { [SYMBOL]: "Tl", [ATOMIC_NUMBER]: 81, [GROUP]: 13, [PERIOD]: 6, [IONIZATION]: 589.4 },
  { [SYMBOL]: "Pb", [ATOMIC_NUMBER]: 82, [GROUP]: 14, [PERIOD]: 6, [IONIZATION]: 715.6 },
  { [SYMBOL]: "Bi", [ATOMIC_NUMBER]: 83, [GROUP]: 15, [PERIOD]: 6, [IONIZATION]: 703.0 },
  { [SYMBOL]: "Po", [ATOMIC_NUMBER]: 84, [GROUP]: 16, [PERIOD]: 6, [IONIZATION]: 812.1 },
  { [SYMBOL]: "At", [ATOMIC_NUMBER]: 85, [GROUP]: 17, [PERIOD]: 6, [IONIZATION]: 920.0 },
  { [SYMBOL]: "Rn", [ATOMIC_NUMBER]: 86, [GROUP]: 18, [PERIOD]: 6, [IONIZATION]: 1037.0 },
  { [SYMBOL]: "Fr", [ATOMIC_NUMBER]: 87, [GROUP]: 1, [PERIOD]: 7, [IONIZATION]: 380.0 },
  { [SYMBOL]: "Ra", [ATOMIC_NUMBER]: 88, [GROUP]: 2, [PERIOD]: 7, [IONIZATION]: 509.3 },
  { [SYMBOL]: "Rf", [ATOMIC_NUMBER]: 104, [GROUP]: 4, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Db", [ATOMIC_NUMBER]: 105, [GROUP]: 5, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Sg", [ATOMIC_NUMBER]: 106, [GROUP]: 6, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Bh", [ATOMIC_NUMBER]: 107, [GROUP]: 7, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Hs", [ATOMIC_NUMBER]: 108, [GROUP]: 8, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Mt", [ATOMIC_NUMBER]: 109, [GROUP]: 9, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Ds", [ATOMIC_NUMBER]: 110, [GROUP]: 10, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Rg", [ATOMIC_NUMBER]: 111, [GROUP]: 11, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Cn", [ATOMIC_NUMBER]: 112, [GROUP]: 12, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Nh", [ATOMIC_NUMBER]: 113, [GROUP]: 13, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Fl", [ATOMIC_NUMBER]: 114, [GROUP]: 14, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Mc", [ATOMIC_NUMBER]: 115, [GROUP]: 15, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Lv", [ATOMIC_NUMBER]: 116, [GROUP]: 16, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Ts", [ATOMIC_NUMBER]: 117, [GROUP]: 17, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "Og", [ATOMIC_NUMBER]: 118, [GROUP]: 18, [PERIOD]: 7, [IONIZATION]: null },
  { [SYMBOL]: "La", [ATOMIC_NUMBER]: 57, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 538.1 },
  { [SYMBOL]: "Ce", [ATOMIC_NUMBER]: 58, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 534.4 },
  { [SYMBOL]: "Pr", [ATOMIC_NUMBER]: 59, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 527.0 },
  { [SYMBOL]: "Nd", [ATOMIC_NUMBER]: 60, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 533.1 },
  { [SYMBOL]: "Pm", [ATOMIC_NUMBER]: 61, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 540.0 },
  { [SYMBOL]: "Sm", [ATOMIC_NUMBER]: 62, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 544.5 },
  { [SYMBOL]: "Eu", [ATOMIC_NUMBER]: 63, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 547.1 },
  { [SYMBOL]: "Gd", [ATOMIC_NUMBER]: 64, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 593.4 },
  { [SYMBOL]: "Tb", [ATOMIC_NUMBER]: 65, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 565.8 },
  { [SYMBOL]: "Dy", [ATOMIC_NUMBER]: 66, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 573.0 },
  { [SYMBOL]: "Ho", [ATOMIC_NUMBER]: 67, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 581.0 },
  { [SYMBOL]: "Er", [ATOMIC_NUMBER]: 68, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 589.3 },
  { [SYMBOL]: "Tm", [ATOMIC_NUMBER]: 69, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 596.7 },
  { [SYMBOL]: "Yb", [ATOMIC_NUMBER]: 70, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 603.4 },
  { [SYMBOL]: "Lu", [ATOMIC_NUMBER]: 71, [GROUP]: null, [PERIOD]: 6, [IONIZATION]: 523.5 },
  { [SYMBOL]: "Ac", [ATOMIC_NUMBER]: 89, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 499.0 },
  { [SYMBOL]: "Th", [ATOMIC_NUMBER]: 90, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 587.0 },
  { [SYMBOL]: "Pa", [ATOMIC_NUMBER]: 91, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 568.0 },
  { [SYMBOL]: "U", [ATOMIC_NUMBER]: 92, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 597.6 },
  { [SYMBOL]: "Np", [ATOMIC_NUMBER]: 93, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 604.5 },
  { [SYMBOL]: "Pu", [ATOMIC_NUMBER]: 94, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 584.7 },
  { [SYMBOL]: "Am", [ATOMIC_NUMBER]: 95, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 578.0 },
  { [SYMBOL]: "Cm", [ATOMIC_NUMBER]: 96, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 581.0 },
  { [SYMBOL]: "Bk", [ATOMIC_NUMBER]: 97, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 601.0 },
  { [SYMBOL]: "Cf", [ATOMIC_NUMBER]: 98, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 608.0 },
  { [SYMBOL]: "Es", [ATOMIC_NUMBER]: 99, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 619.0 },
  { [SYMBOL]: "Fm", [ATOMIC_NUMBER]: 100, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 627.0 },
  { [SYMBOL]: "Md", [ATOMIC_NUMBER]: 101, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 635.0 },
  { [SYMBOL]: "No", [ATOMIC_NUMBER]: 102, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 642.0 },
  { [SYMBOL]: "Lr", [ATOMIC_NUMBER]: 103, [GROUP]: null, [PERIOD]: 7, [IONIZATION]: 470.0 },];

// Plot: reads only data and the constants above
const GREY_TILE = window.ANYPLOT_THEME === "light" ? "#C4C3BC" : "#3C3C38";
const stops = t.seqFields; // [position, hex] stops of the Imprint sequential ramp for filled cells

const values = data.map((d) => d[IONIZATION]).filter((v) => v != null);
const vMin = Math.min(...values);
const vMax = Math.max(...values);

// Samples the ramp at x in [0, 1]
const rampAt = (x) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Dark ink on light tiles, light ink on dark tiles, by relative luminance
const textOn = (hex) => {
  const lin = (k) => {
    const s = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2) > 0.3 ? "#1A1A17" : "#F0EFE8";
};

// Square tiles: the table is 18 wide and 9.5 rows tall, so the height sets the size on a landscape canvas
const ML = 56, MR = 16, MT = 80, MB = 14;
const TS = Math.floor(Math.min((W - ML - MR) / N_GROUPS, (H - MT - MB) / N_ROWS));
const GAP = Math.max(2, Math.round(TS * 0.04));
const ox = ML + Math.floor((W - ML - MR - TS * N_GROUPS) / 2);
const oy = MT;

// Column and row of an element: f-block members by atomic number, the rest by group and period
const place = (d) => {
  const z = d[ATOMIC_NUMBER];
  if (z >= LANTHANIDE_FIRST && z < LANTHANIDE_FIRST + F_BLOCK_LENGTH) return { col: z - LANTHANIDE_FIRST + 2, row: F_ROW_LANTHANIDE };
  if (z >= ACTINIDE_FIRST && z < ACTINIDE_FIRST + F_BLOCK_LENGTH) return { col: z - ACTINIDE_FIRST + 2, row: F_ROW_ACTINIDE };
  return { col: d[GROUP] - 1, row: d[PERIOD] - 1 };
};
const tileBox = (col, row) => ({
  x: ox + col * TS + GAP,
  y: oy + row * TS + GAP,
  w: TS - 2 * GAP,
  h: TS - 2 * GAP,
  cx: ox + col * TS + TS / 2,
  cy: oy + row * TS + TS / 2,
});

const symFont = `bold ${Math.floor(TS * 0.34)}px sans-serif`;
const smallFont = `${Math.floor(TS * 0.18)}px sans-serif`;
const labelFont = `${Math.floor(TS * 0.2)}px sans-serif`;

const graphic = [];

// Period numbers and f-block row names on the left
const rowLabels = [0, 1, 2, 3, 4, 5, 6].map((p) => ({ text: String(p + 1), row: p }))
  .concat([{ text: "Ln", row: F_ROW_LANTHANIDE }, { text: "An", row: F_ROW_ACTINIDE }]);
// Row and group labels center on their row or column; zrender aligns vertically with verticalAlign
for (const { text, row } of rowLabels) {
  graphic.push({ type: "text", style: { x: ox - 8, y: oy + row * TS + TS / 2, text, font: labelFont, fill: t.inkSoft, textAlign: "right", verticalAlign: "middle" } });
}

// Group numbers 1 to 18 in one row above the columns
for (let g = 1; g <= N_GROUPS; g++) {
  graphic.push({ type: "text", style: { x: ox + (g - 0.5) * TS, y: oy - 0.2 * TS, text: String(g), font: labelFont, fill: t.inkSoft, textAlign: "center", verticalAlign: "middle" } });
}

// Element tiles: one custom series, one point per element [column, row, value, symbol, atomic number]
const tiles = data.map((d) => {
  const { col, row } = place(d);
  return [col, row, d[IONIZATION], d[SYMBOL], d[ATOMIC_NUMBER]];
});
const renderTile = (params, api) => {
  const [px, py] = api.coord([api.value(0), api.value(1)]);
  const v = api.value(2);
  const hasValue = v != null && Number.isFinite(v);
  // visualMap colors the tile; the ink is chosen from the same ramp position (api.visual returns rgb(), not hex)
  const fill = hasValue ? api.visual("color") : GREY_TILE;
  const ink = textOn(hasValue ? rampAt((v - vMin) / (vMax - vMin)) : GREY_TILE);
  const x = px + GAP, y = py + GAP, w = TS - 2 * GAP, h = TS - 2 * GAP;
  const label = (text, tx, ty, font, align, base) => ({
    type: "text", silent: true, style: { x: tx, y: ty, text, font, fill: ink, textAlign: align, verticalAlign: base } });
  return {
    type: "group",
    children: [
      { type: "rect", shape: { x, y, width: w, height: h }, style: { fill } },
      label(String(api.value(4)), x + 3, y + 2, smallFont, "left", "top"),
      // the symbol is centered on the tile; the value sits 0.1 TS above the tile edge
      label(api.value(3), px + TS / 2, py + TS / 2, symFont, "center", "middle"),
      ...(hasValue ? [label(v.toFixed(0), px + TS / 2, y + h - TS * 0.1, smallFont, "center", "bottom")] : []),
    ],
  };
};

// Dashed reference tiles at group 3 of periods 6 and 7 stand in for the detached rows
const refs = [
  { row: 5, label: `${LANTHANIDE_FIRST}–${LANTHANIDE_FIRST + F_BLOCK_LENGTH - 1}` },
  { row: 6, label: `${ACTINIDE_FIRST}–${ACTINIDE_FIRST + F_BLOCK_LENGTH - 1}` },
];
for (const { row, label } of refs) {
  const { x, y, w, h, cx, cy } = tileBox(2, row);
  graphic.push({ type: "rect", shape: { x, y, width: w, height: h }, style: { fill: "none", stroke: t.inkSoft, lineWidth: 1.5, lineDash: [4, 3] } });
  graphic.push({ type: "text", style: { x: cx, y: cy, text: label, font: smallFont, fill: t.inkSoft, textAlign: "center", verticalAlign: "middle" } });
}

// Colorbar in the empty top of the table (groups 4 to 11), titled with the property and its unit
const cbX = ox + 3 * TS;
const cbW = 8 * TS;
const cbY = oy + 0.6 * TS;
const cbH = Math.round(TS * 0.3);
graphic.push({ type: "text", style: { x: cbX + cbW / 2, y: oy + 0.3 * TS, text: IONIZATION, font: `bold ${Math.floor(TS * 0.22)}px sans-serif`, fill: t.ink, textAlign: "center", verticalAlign: "middle" } });
graphic.push({ type: "rect", shape: { x: cbX, y: cbY, width: cbW, height: cbH },
  style: { fill: new echarts.graphic.LinearGradient(0, 0, 1, 0, stops.map(([offset, color]) => ({ offset, color }))), stroke: t.inkSoft, lineWidth: 1 } });
// Round ticks inside the range: a step of 1, 2 or 5 times a power of ten that gives about four intervals
const rawStep = (vMax - vMin) / 4;
const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= rawStep);
for (let v = Math.ceil(vMin / step) * step; v <= vMax; v += step) {
  const f = (v - vMin) / (vMax - vMin);
  graphic.push({ type: "rect", shape: { x: cbX + f * cbW - 0.75, y: cbY + cbH, width: 1.5, height: 5 }, style: { fill: t.inkSoft } });
  graphic.push({ type: "text", style: { x: cbX + f * cbW, y: cbY + cbH + 8, text: String(v), font: labelFont, fill: t.inkSoft, textAlign: "center", verticalAlign: "top" } });
}

const even = Array.from({ length: 256 }, (_, k) => rampAt(k / 255));
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  tooltip: { trigger: "item", confine: true, formatter: (p) => `<b>${p.value[3]}</b> (Z = ${p.value[4]})<br/>${IONIZATION}: ${p.value[2] == null ? "no value" : p.value[2]}` },
  backgroundColor: t.pageBg,
  title: { text: "heatmap-periodic-table · javascript · echarts · anyplot.ai", left: "center", top: 14,
           textStyle: { color: t.ink, fontSize: 28, fontWeight: "bold" } },
  grid: { left: ox, top: oy, width: TS * N_GROUPS, height: TS * N_ROWS },
  xAxis: { type: "value", min: 0, max: N_GROUPS, show: false },
  yAxis: { type: "value", min: 0, max: N_ROWS, inverse: true, show: false },
  visualMap: { show: false, type: "continuous", dimension: 2, min: vMin, max: vMax, inRange: { color: even } },
  series: [{ type: "custom", name: IONIZATION, coordinateSystem: "cartesian2d", renderItem: renderTile, data: tiles }],
  graphic,
});
