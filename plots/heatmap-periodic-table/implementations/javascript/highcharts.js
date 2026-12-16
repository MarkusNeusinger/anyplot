// anyplot.ai
// heatmap-periodic-table: Periodic Table Property Heatmap
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === 'dark';

// Columns
const SYMBOL = 'Symbol'; // role: symbol
const NUMBER = 'Atomic number'; // role: atomic_number
const GROUP = 'Group'; // role: group
const PERIOD = 'Period'; // role: period
const IE = 'First ionization energy (kJ/mol)'; // role: value

// Data: [symbol, Z, group, period, IE1 kJ/mol | null]; periods 8 and 9 are the lanthanide and actinide rows
const rows = [
  ['H', 1, 1, 1, 1312], ['He', 2, 18, 1, 2372],
  ['Li', 3, 1, 2, 520], ['Be', 4, 2, 2, 900], ['B', 5, 13, 2, 800], ['C', 6, 14, 2, 1086],
  ['N', 7, 15, 2, 1402], ['O', 8, 16, 2, 1314], ['F', 9, 17, 2, 1681], ['Ne', 10, 18, 2, 2081],
  ['Na', 11, 1, 3, 496], ['Mg', 12, 2, 3, 738], ['Al', 13, 13, 3, 578], ['Si', 14, 14, 3, 786],
  ['P', 15, 15, 3, 1012], ['S', 16, 16, 3, 1000], ['Cl', 17, 17, 3, 1251], ['Ar', 18, 18, 3, 1521],
  ['K', 19, 1, 4, 419], ['Ca', 20, 2, 4, 590], ['Sc', 21, 3, 4, 633], ['Ti', 22, 4, 4, 659],
  ['V', 23, 5, 4, 651], ['Cr', 24, 6, 4, 653], ['Mn', 25, 7, 4, 717], ['Fe', 26, 8, 4, 762],
  ['Co', 27, 9, 4, 760], ['Ni', 28, 10, 4, 737], ['Cu', 29, 11, 4, 745], ['Zn', 30, 12, 4, 906],
  ['Ga', 31, 13, 4, 579], ['Ge', 32, 14, 4, 762], ['As', 33, 15, 4, 947], ['Se', 34, 16, 4, 941],
  ['Br', 35, 17, 4, 1140], ['Kr', 36, 18, 4, 1351],
  ['Rb', 37, 1, 5, 403], ['Sr', 38, 2, 5, 550], ['Y', 39, 3, 5, 600], ['Zr', 40, 4, 5, 640],
  ['Nb', 41, 5, 5, 652], ['Mo', 42, 6, 5, 684], ['Tc', 43, 7, 5, 702], ['Ru', 44, 8, 5, 711],
  ['Rh', 45, 9, 5, 720], ['Pd', 46, 10, 5, 804], ['Ag', 47, 11, 5, 731], ['Cd', 48, 12, 5, 868],
  ['In', 49, 13, 5, 558], ['Sn', 50, 14, 5, 709], ['Sb', 51, 15, 5, 834], ['Te', 52, 16, 5, 869],
  ['I', 53, 17, 5, 1008], ['Xe', 54, 18, 5, 1170],
  ['Cs', 55, 1, 6, 376], ['Ba', 56, 2, 6, 503],
  ['Hf', 72, 4, 6, 659], ['Ta', 73, 5, 6, 761], ['W', 74, 6, 6, 770], ['Re', 75, 7, 6, 760],
  ['Os', 76, 8, 6, 840], ['Ir', 77, 9, 6, 880], ['Pt', 78, 10, 6, 870], ['Au', 79, 11, 6, 890],
  ['Hg', 80, 12, 6, 1007], ['Tl', 81, 13, 6, 589], ['Pb', 82, 14, 6, 716], ['Bi', 83, 15, 6, 703],
  ['Po', 84, 16, 6, 812], ['At', 85, 17, 6, 930], ['Rn', 86, 18, 6, 1037],
  ['Fr', 87, 1, 7, 380], ['Ra', 88, 2, 7, 509],
  ['Rf', 104, 4, 7, 580], ['Db', 105, 5, 7, null], ['Sg', 106, 6, 7, null], ['Bh', 107, 7, 7, null],
  ['Hs', 108, 8, 7, null], ['Mt', 109, 9, 7, null], ['Ds', 110, 10, 7, null], ['Rg', 111, 11, 7, null],
  ['Cn', 112, 12, 7, 1155], ['Nh', 113, 13, 7, null], ['Fl', 114, 14, 7, null], ['Mc', 115, 15, 7, null],
  ['Lv', 116, 16, 7, null], ['Ts', 117, 17, 7, null], ['Og', 118, 18, 7, null],
  ['La', 57, 3, 8, 538], ['Ce', 58, 4, 8, 528], ['Pr', 59, 5, 8, 523], ['Nd', 60, 6, 8, 530],
  ['Pm', 61, 7, 8, 536], ['Sm', 62, 8, 8, 543], ['Eu', 63, 9, 8, 547], ['Gd', 64, 10, 8, 593],
  ['Tb', 65, 11, 8, 565], ['Dy', 66, 12, 8, 572], ['Ho', 67, 13, 8, 581], ['Er', 68, 14, 8, 589],
  ['Tm', 69, 15, 8, 597], ['Yb', 70, 16, 8, 603], ['Lu', 71, 17, 8, 524],
  ['Ac', 89, 3, 9, 499], ['Th', 90, 4, 9, 587], ['Pa', 91, 5, 9, 568], ['U', 92, 6, 9, 598],
  ['Np', 93, 7, 9, 605], ['Pu', 94, 8, 9, 585], ['Am', 95, 9, 9, 578], ['Cm', 96, 10, 9, 581],
  ['Bk', 97, 11, 9, 601], ['Cf', 98, 12, 9, 608], ['Es', 99, 13, 9, 619], ['Fm', 100, 14, 9, 627],
  ['Md', 101, 15, 9, 635], ['No', 102, 16, 9, 642], ['Lr', 103, 17, 9, 479],
];
const data = rows.map((r) => ({ [SYMBOL]: r[0], [NUMBER]: r[1], [GROUP]: r[2], [PERIOD]: r[3], [IE]: r[4] }));

// Plot
const PITCH = 72; // CSS px per grid unit, both directions
const TILE_PX = PITCH - 2;
const F_GAP = 0.6; // extra rows of space before the f-block
const rowOf = (p) => (p > 7 ? p + F_GAP : p);
const ieValues = data.map((d) => d[IE]).filter((v) => v != null);
const minIE = Math.min(...ieValues);
const maxIE = Math.max(...ieValues);
const noValueFill = isDark ? '#383834' : '#C0BFB8';
const noValueInk = isDark ? '#9A998F' : '#6B6A63';
const lastRow = rowOf(Math.max(...data.map((d) => d[PERIOD])));
const periodRows = [...new Set(data.map((d) => d[PERIOD]))].map(rowOf);
const periodNames = Object.fromEntries(periodRows.map((r, i) => [r, i < 7 ? String(i + 1) : i === 7 ? 'Ln' : 'An']));

// The theme's field ramp, sampled between its stops
const colorAt = (v) => {
  const f = (v - minIE) / (maxIE - minIE);
  const i = Math.max(1, t.seqFields.findIndex(([p]) => p >= f));
  const [p0, c0] = t.seqFields[i - 1];
  const [p1, c1] = t.seqFields[i];
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), (f - p0) / (p1 - p0));
};
const inkOn = (c) => {
  const [r, g, b] = Highcharts.color(c).rgba;
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 140 ? '#1A1A17' : '#F0EFE8';
};
const paint = (p) => {
  const fill = p.value == null ? noValueFill : colorAt(p.value);
  return { ...p, color: fill, ink: p.value == null ? noValueInk : inkOn(fill) };
};

// Group 3 of periods 6 and 7 holds the stand-in for the detached rows
const standIns = [
  { x: 3, y: 6, name: '57–71' },
  { x: 3, y: 7, name: '89–103' },
];
const tiles = [
  ...data.map((d) => ({ x: d[GROUP], y: rowOf(d[PERIOD]), name: d[SYMBOL], number: String(d[NUMBER]), value: d[IE] })),
  ...standIns.map((s) => ({ ...s, number: '', value: null })),
].map(paint);

// Colorbar: a row of square points along the value range, ticks as data labels
const CB_N = 100;
const CB_ROW = lastRow + 1.25;
const CB_FROM = 4.5;
const CB_TO = 14.5;
const cbTicks = [minIE, 1000, 1500, 2000, maxIE];
const cbPoints = Array.from({ length: CB_N }, (_, i) => {
  const v = minIE + (i * (maxIE - minIE)) / (CB_N - 1);
  const tick = cbTicks.find((k) => Math.round(((k - minIE) / (maxIE - minIE)) * (CB_N - 1)) === i);
  return {
    x: CB_FROM + (i * (CB_TO - CB_FROM)) / (CB_N - 1),
    y: CB_ROW,
    color: colorAt(v),
    ...(tick != null ? { dataLabels: { enabled: true, format: String(tick) } } : {}),
  };
});

const labelStyle = { fontFamily: 'inherit', textOutline: 'none' };

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    type: 'scatter',
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [90, (1600 - 18 * PITCH) / 2, 20, (1600 - 18 * PITCH) / 2],
    spacing: [0, 0, 0, 0],
  },
  credits: { enabled: false },
  title: {
    text: 'First Ionization Energy · heatmap-periodic-table · javascript · highcharts · anyplot.ai',
    style: { color: t.ink, fontSize: '22px', fontWeight: '600' },
    margin: 0,
    y: 36,
  },
  xAxis: {
    min: 0.5,
    max: 18.5,
    tickPositions: Array.from({ length: 18 }, (_, i) => i + 1),
    opposite: true,
    lineWidth: 0,
    tickLength: 0,
    labels: { style: { color: t.inkSoft, fontSize: '14px' }, y: -8 },
    title: { text: null },
  },
  yAxis: {
    min: 0.5,
    max: 0.5 + (900 - 90 - 20) / PITCH,
    reversed: true,
    tickPositions: periodRows,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    startOnTick: false,
    endOnTick: false,
    labels: {
      style: { color: t.inkSoft, fontSize: '14px' },
      x: -(TILE_PX / 2 + 8),
      formatter() {
        return periodNames[this.value];
      },
    },
    title: { text: null },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, states: { inactive: { enabled: false } } },
    scatter: { marker: { symbol: 'square', lineWidth: 0, states: { hover: { enabled: false } } } },
  },
  series: [
    {
      name: 'Element',
      marker: { radius: TILE_PX / 2 },
      // Stand-in tiles carry a range, not a symbol: smaller text keeps it inside the tile
      data: tiles.map((p) => ({
        ...p,
        dataLabels: { style: { ...labelStyle, color: p.ink, ...(p.number === '' ? { fontSize: '14px' } : {}) } },
      })),
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: 'allow',
        y: 12,
        style: { ...labelStyle, fontSize: '21px', fontWeight: '700' },
        formatter() {
          return this.point.name;
        },
      },
    },
    {
      name: NUMBER,
      marker: { enabled: false },
      data: tiles.map((p) => ({ x: p.x, y: p.y, name: p.number, dataLabels: { style: { ...labelStyle, color: p.ink } } })),
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: 'allow',
        align: 'left',
        verticalAlign: 'top',
        x: -(TILE_PX / 2) + 4,
        y: -(TILE_PX / 2) + 3,
        style: { ...labelStyle, fontSize: '12px', fontWeight: '400' },
        formatter() {
          return this.point.name;
        },
      },
    },
    {
      name: 'Colorbar',
      marker: { radius: ((CB_TO - CB_FROM) / (CB_N - 1)) * PITCH * 0.5 + 1 },
      data: cbPoints,
      dataLabels: {
        enabled: false,
        y: 28,
        allowOverlap: true,
        style: { ...labelStyle, color: t.inkSoft, fontSize: '14px', fontWeight: '400' },
      },
    },
    {
      name: 'Colorbar title',
      marker: { enabled: false },
      data: [{ x: (CB_FROM + CB_TO) / 2, y: CB_ROW }],
      dataLabels: {
        enabled: true,
        y: -26,
        format: 'First Ionization Energy (kJ/mol)',
        style: { ...labelStyle, color: t.inkSoft, fontSize: '16px', fontWeight: '400' },
      },
    },
  ],
});
