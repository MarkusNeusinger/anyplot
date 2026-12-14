// anyplot.ai
// heatmap-periodic-table: Periodic Table Property Heatmap
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const isDark = t.theme === "dark";

// Columns: set these to your data's column names
const SYMBOL = "Symbol"; // role: symbol
const NUMBER = "Atomic number"; // role: atomic_number
const GROUP = "Group"; // role: group
const PERIOD = "Period"; // role: period
const IE = "First ionization energy (kJ/mol)"; // role: value

// Data: replace this block with your own records, one object per element.
// Group is null for the lanthanides and actinides, which sit in the two detached rows;
// IE is null where no value is known.
const elements = [
  ["H", 1, 1, 1, 1312], ["He", 2, 18, 1, 2372],
  ["Li", 3, 1, 2, 520], ["Be", 4, 2, 2, 900], ["B", 5, 13, 2, 800], ["C", 6, 14, 2, 1086],
  ["N", 7, 15, 2, 1402], ["O", 8, 16, 2, 1314], ["F", 9, 17, 2, 1681], ["Ne", 10, 18, 2, 2081],
  ["Na", 11, 1, 3, 496], ["Mg", 12, 2, 3, 738], ["Al", 13, 13, 3, 578], ["Si", 14, 14, 3, 786],
  ["P", 15, 15, 3, 1012], ["S", 16, 16, 3, 1000], ["Cl", 17, 17, 3, 1251], ["Ar", 18, 18, 3, 1521],
  ["K", 19, 1, 4, 419], ["Ca", 20, 2, 4, 590], ["Sc", 21, 3, 4, 633], ["Ti", 22, 4, 4, 659],
  ["V", 23, 5, 4, 651], ["Cr", 24, 6, 4, 653], ["Mn", 25, 7, 4, 717], ["Fe", 26, 8, 4, 762],
  ["Co", 27, 9, 4, 760], ["Ni", 28, 10, 4, 737], ["Cu", 29, 11, 4, 745], ["Zn", 30, 12, 4, 906],
  ["Ga", 31, 13, 4, 579], ["Ge", 32, 14, 4, 762], ["As", 33, 15, 4, 947], ["Se", 34, 16, 4, 941],
  ["Br", 35, 17, 4, 1140], ["Kr", 36, 18, 4, 1351],
  ["Rb", 37, 1, 5, 403], ["Sr", 38, 2, 5, 550], ["Y", 39, 3, 5, 600], ["Zr", 40, 4, 5, 640],
  ["Nb", 41, 5, 5, 652], ["Mo", 42, 6, 5, 684], ["Tc", 43, 7, 5, 702], ["Ru", 44, 8, 5, 711],
  ["Rh", 45, 9, 5, 720], ["Pd", 46, 10, 5, 804], ["Ag", 47, 11, 5, 731], ["Cd", 48, 12, 5, 868],
  ["In", 49, 13, 5, 558], ["Sn", 50, 14, 5, 709], ["Sb", 51, 15, 5, 834], ["Te", 52, 16, 5, 869],
  ["I", 53, 17, 5, 1008], ["Xe", 54, 18, 5, 1170],
  ["Cs", 55, 1, 6, 376], ["Ba", 56, 2, 6, 503],
  ["La", 57, null, 6, 538], ["Ce", 58, null, 6, 528], ["Pr", 59, null, 6, 523], ["Nd", 60, null, 6, 530],
  ["Pm", 61, null, 6, 536], ["Sm", 62, null, 6, 543], ["Eu", 63, null, 6, 547], ["Gd", 64, null, 6, 593],
  ["Tb", 65, null, 6, 565], ["Dy", 66, null, 6, 572], ["Ho", 67, null, 6, 581], ["Er", 68, null, 6, 589],
  ["Tm", 69, null, 6, 597], ["Yb", 70, null, 6, 603], ["Lu", 71, null, 6, 524],
  ["Hf", 72, 4, 6, 659], ["Ta", 73, 5, 6, 761], ["W", 74, 6, 6, 770], ["Re", 75, 7, 6, 760],
  ["Os", 76, 8, 6, 840], ["Ir", 77, 9, 6, 880], ["Pt", 78, 10, 6, 870], ["Au", 79, 11, 6, 890],
  ["Hg", 80, 12, 6, 1007], ["Tl", 81, 13, 6, 589], ["Pb", 82, 14, 6, 716], ["Bi", 83, 15, 6, 703],
  ["Po", 84, 16, 6, 812], ["At", 85, 17, 6, 930], ["Rn", 86, 18, 6, 1037],
  ["Fr", 87, 1, 7, 380], ["Ra", 88, 2, 7, 509],
  ["Ac", 89, null, 7, 499], ["Th", 90, null, 7, 587], ["Pa", 91, null, 7, 568], ["U", 92, null, 7, 598],
  ["Np", 93, null, 7, 605], ["Pu", 94, null, 7, 585], ["Am", 95, null, 7, 578], ["Cm", 96, null, 7, 581],
  ["Bk", 97, null, 7, 601], ["Cf", 98, null, 7, 608], ["Es", 99, null, 7, 619], ["Fm", 100, null, 7, 627],
  ["Md", 101, null, 7, 635], ["No", 102, null, 7, 642], ["Lr", 103, null, 7, 479],
  ["Rf", 104, 4, 7, 580], ["Db", 105, 5, 7, null], ["Sg", 106, 6, 7, null], ["Bh", 107, 7, 7, null],
  ["Hs", 108, 8, 7, null], ["Mt", 109, 9, 7, null], ["Ds", 110, 10, 7, null], ["Rg", 111, 11, 7, null],
  ["Cn", 112, 12, 7, 1155], ["Nh", 113, 13, 7, null], ["Fl", 114, 14, 7, null], ["Mc", 115, 15, 7, null],
  ["Lv", 116, 16, 7, null], ["Ts", 117, 17, 7, null], ["Og", 118, 18, 7, null],
];
const data = elements.map(([symbol, number, group, period, ie]) => ({
  [SYMBOL]: symbol,
  [NUMBER]: number,
  [GROUP]: group,
  [PERIOD]: period,
  [IE]: ie,
}));

// Plot: reads only data and the constants above
const PITCH = 64; // CSS px between tile centres
const TILE = PITCH - 2; // 2 px gap between tiles
const F_GAP = 0.55; // extra rows of space before the detached f-block rows
const GREY = isDark ? "#383834" : "#C0BFB8";
const GREY_TEXT = isDark ? "#8A8A83" : "#6B6A63";

// Columns and rows are the ranks of the distinct groups and periods, so the grid follows the table
const sortedUnique = (values) => [...new Set(values)].sort((a, b) => a - b);
const groupValues = sortedUnique(data.filter((d) => d[GROUP] != null).map((d) => d[GROUP]));
const periodValues = sortedUnique(data.map((d) => d[PERIOD]));
const nGroups = groupValues.length;
const nPeriods = periodValues.length;
const fPeriods = sortedUnique(data.filter((d) => d[GROUP] == null).map((d) => d[PERIOD]));
const F_FIRST_GROUP = Math.min(3, nGroups); // the f-block rows start under group 3

// Cell of each element: column = group (f-block: running position from group 3), row = period
// (f-block: detached rows below the main body)
const fRank = {};
const cells = data
  .slice()
  .sort((a, b) => a[NUMBER] - b[NUMBER])
  .map((d) => {
    if (d[GROUP] != null) return { d, x: groupValues.indexOf(d[GROUP]) + 1, y: periodValues.indexOf(d[PERIOD]) + 1, f: false };
    fRank[d[PERIOD]] = (fRank[d[PERIOD]] ?? -1) + 1;
    return { d, x: F_FIRST_GROUP + fRank[d[PERIOD]], y: nPeriods + F_GAP + 1 + fPeriods.indexOf(d[PERIOD]), f: true };
  });
const lastRow = nPeriods + F_GAP + fPeriods.length;
const known = data.map((d) => d[IE]).filter((v) => v != null);
const minIE = Math.min(...known);
const maxIE = Math.max(...known);

// Dark text on light tiles, light text on dark tiles, from the tile's own luminance
function inkOn(hex) {
  const lin = (c) => ((c /= 255) <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  const [r, g, b] = [1, 3, 5].map((i) => lin(parseInt(hex.slice(i, i + 2), 16)));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.18 ? "#1A1A17" : "#F0EFE8";
}
// The theme's Imprint field ramp (t.seqFields: [position, hex] stops), sampled at a value
function rampAt(value) {
  const f = (value - minIE) / (maxIE - minIE);
  const stops = t.seqFields;
  const hi = Math.max(1, stops.findIndex(([pos]) => pos >= f));
  const [p0, c0] = stops[hi - 1];
  const [p1, c1] = stops[hi];
  const k = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  const ch = (c, i) => parseInt(c.slice(i, i + 2), 16);
  return "#" + [1, 3, 5].map((i) => Math.round(ch(c0, i) + (ch(c1, i) - ch(c0, i)) * k).toString(16).padStart(2, "0")).join("");
}

const tileLabels = (fmt, style, extra) => ({
  enabled: true,
  allowOverlap: true,
  crop: false,
  overflow: "allow",
  useHTML: true,
  formatter: fmt,
  style: { textOutline: "none", ...style },
  ...extra,
});
const hasValue = (c) => c.d[IE] != null;

// One scatter series of square markers: position and size come from the table layout, the color from the value
const tilePoints = cells.map((c) => ({
  x: c.x,
  y: c.y,
  value: c.d[IE],
  color: hasValue(c) ? rampAt(c.d[IE]) : GREY,
  custom: { symbol: c.d[SYMBOL], number: c.d[NUMBER], ink: hasValue(c) ? inkOn(rampAt(c.d[IE])) : GREY_TEXT },
}));

// Grey stand-ins in the main body where the f-block rows are detached: "57–71", "89–103"
const standIns = fPeriods.map((per) => {
  const nums = cells.filter((c) => c.f && c.d[PERIOD] === per).map((c) => c.d[NUMBER]);
  return { x: F_FIRST_GROUP, y: periodValues.indexOf(per) + 1, color: GREY, custom: { label: Math.min(...nums) + "–" + Math.max(...nums) } };
});

const plotW = nGroups * PITCH;
const plotH = lastRow * PITCH;
const marginLR = Math.round((window.ANYPLOT_SIZE.width - plotW) / 2);
const marginTop = 205;
const marginBottom = window.ANYPLOT_SIZE.height - marginTop - Math.round(plotH);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginLeft: marginLR,
    marginRight: marginLR,
    marginTop,
    marginBottom,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "First Ionization Energy · heatmap-periodic-table · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "20px", fontWeight: "600" },
    y: 70,
  },
  tooltip: { enabled: false },
  xAxis: {
    min: 0.5,
    max: nGroups + 0.5,
    opposite: true,
    tickPositions: Array.from({ length: nGroups }, (_, i) => i + 1),
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "13px" }, y: -10, formatter() { return String(groupValues[this.value - 1] ?? ""); } },
  },
  yAxis: {
    min: 0.5,
    max: lastRow + 0.5,
    reversed: true,
    startOnTick: false,
    endOnTick: false,
    tickPositions: [
      ...Array.from({ length: nPeriods }, (_, i) => i + 1),
      ...fPeriods.map((_, i) => nPeriods + F_GAP + 1 + i),
    ],
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    title: { text: null },
    labels: {
      style: { color: t.inkSoft, fontSize: "13px" },
      x: -10,
      formatter() {
        return this.value <= nPeriods ? String(periodValues[this.value - 1]) : ["Ln", "An"][Math.round(this.value - nPeriods - F_GAP - 1)] ?? "";
      },
    },
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
    scatter: { marker: { symbol: "square", radius: TILE / 2, lineWidth: 0, states: { hover: { enabled: false } } } },
  },
  series: [
    {
      name: "Elements",
      colorKey: "value",
      showInLegend: false,
      data: tilePoints,
      dataLabels: tileLabels(
        function () {
          return `<span style="color:${this.point.options.custom.ink}">${this.point.options.custom.symbol}</span>`;
        },
        { fontSize: "18px", fontWeight: "700" },
        { y: 9 },
      ),
    },
    {
      name: "Tile numbers",
      showInLegend: false,
      enableMouseTracking: false,
      color: "transparent",
      marker: { enabled: false, states: { hover: { enabled: false } } },
      data: tilePoints.map((p) => ({ ...p, color: undefined })),
      dataLabels: tileLabels(
        function () {
          return `<span style="color:${this.point.options.custom.ink}">${this.point.options.custom.number}</span>`;
        },
        { fontSize: "11px", fontWeight: "400" },
        { align: "left", verticalAlign: "middle", x: -TILE / 2 + 4, y: -TILE / 2 + 11 },
      ),
    },
    {
      name: "Detached rows",
      showInLegend: false,
      enableMouseTracking: false,
      data: standIns,
      dataLabels: tileLabels(
        function () {
          return this.point.options.custom.label;
        },
        { fontSize: "12px", fontWeight: "400", color: GREY_TEXT },
        { y: 2 },
      ),
    },
  ],
}, (chart) => {
  // Colorbar below the table: the Imprint ramp with value ticks and the property name
  const r = chart.renderer;
  const w = Math.round(plotW * 0.6);
  const x0 = Math.round((chart.chartWidth - w) / 2);
  const y0 = chart.plotTop + chart.plotHeight + 50;
  const steps = 80;
  for (let i = 0; i < steps; i++) {
    r.rect(x0 + (i * w) / steps, y0, w / steps + 1, 24, 0)
      .attr({ fill: rampAt(minIE + ((maxIE - minIE) * i) / (steps - 1)) }).add();
  }
  r.rect(x0, y0, w, 24, 0).attr({ fill: "none", stroke: t.inkSoft, "stroke-width": 1 }).add();
  const ticks = [minIE, ...[1000, 1500, 2000].filter((v) => v > minIE && v < maxIE), maxIE];
  ticks.forEach((v) => {
    const x = x0 + ((v - minIE) / (maxIE - minIE)) * w;
    r.path(["M", x, y0 + 24, "L", x, y0 + 30]).attr({ stroke: t.inkSoft, "stroke-width": 1 }).add();
    r.text(String(v), x, y0 + 48).attr({ align: "center" }).css({ color: t.inkSoft, fontSize: "14px" }).add();
  });
  r.text(IE, chart.chartWidth / 2, y0 + 78).attr({ align: "center" })
    .css({ color: t.inkSoft, fontSize: "16px" }).add();
});
