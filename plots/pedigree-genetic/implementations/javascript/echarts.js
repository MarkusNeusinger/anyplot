// anyplot.ai
// pedigree-genetic: Pedigree Chart for Genetic Inheritance
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const ROMAN = [["M", 1000], ["CM", 900], ["D", 500], ["CD", 400], ["C", 100], ["XC", 90],
  ["L", 50], ["XL", 40], ["X", 10], ["IX", 9], ["V", 5], ["IV", 4], ["I", 1]];
const toRoman = (n) => ROMAN.reduce((s, [r, v]) => { while (n >= v) { s += r; n -= v; } return s; }, "");
const fromRoman = (s) => ROMAN.reduce((acc, [r, v]) => { while (acc.rest.startsWith(r)) { acc.n += v; acc.rest = acc.rest.slice(r.length); } return acc; }, { n: 0, rest: s }).n;
const SYMBOL_SIZE = 50;  // px, one common size for every person
// Standard pedigree notation: squares for males, circles for females, diamonds for any other or unknown sex
const SHAPES = [
  { sex: "male", symbol: "rect", label: "male" },
  { sex: "female", symbol: "circle", label: "female" },
  { sex: null, symbol: "diamond", label: "unknown sex" },
];

// Columns: set these to your data's column names
const PERSON = "Person";  // role: person_id
const FATHER = "Father";  // role: father_id
const MOTHER = "Mother";  // role: mother_id
const SEX = "Sex";  // role: sex
const AFFECTED = "Hearing loss";  // role: affected
const DECEASED = "Deceased";  // role: deceased
const PROBAND = "Proband";  // role: proband

// Data: replace this block with your own records, one object per row
// An invented family of orchestral players with a fully penetrant, autosomal dominant hearing loss
const row = (id, father, mother, sex, affected, deceased = false, proband = false) =>
  ({ [PERSON]: id, [FATHER]: father, [MOTHER]: mother, [SEX]: sex, [AFFECTED]: affected, [DECEASED]: deceased, [PROBAND]: proband });
const data = [
  row("I-1", null, null, "male", true, true),
  row("I-2", null, null, "female", false, true),
  row("II-1", null, null, "male", false, true),
  row("II-2", "I-1", "I-2", "female", true),
  row("II-3", "I-1", "I-2", "male", false, true),
  row("II-4", "I-1", "I-2", "male", true),
  row("II-5", null, null, "female", false),
  row("III-1", null, null, "male", false),
  row("III-2", "II-1", "II-2", "female", true),
  row("III-3", "II-1", "II-2", "male", false),
  row("III-4", "II-4", "II-5", "female", false),
  row("III-5", "II-4", "II-5", "male", true),
  row("III-6", null, null, "female", false),
  row("III-7", "II-4", "II-5", "female", true),
  row("IV-1", "III-1", "III-2", "male", true, false, true),
  row("IV-2", "III-1", "III-2", "female", false),
  row("IV-3", "III-1", "III-2", "unknown", false),
  row("IV-4", "III-5", "III-6", "female", true),
  row("IV-5", "III-5", "III-6", "male", false),
];

// Plot: reads only data and the constants above
// Generation from the Roman numeral of the ID, position in the row from its Arabic number
const people = data
  .filter((d) => d[PERSON] != null)
  .map((d, i) => {
    const [gen, num] = String(d[PERSON]).split("-");
    return { ...d, gen: fromRoman(gen.toUpperCase()) || 1, num: Number(num) || i + 1 };
  })
  .sort((a, b) => a.gen - b.gen || a.num - b.num);
const byId = new Map(people.map((p) => [p[PERSON], p]));
const parentsOf = (p) => [p[FATHER], p[MOTHER]].filter((id) => id != null && byId.has(id)).map((id) => byId.get(id));

// Couples follow from shared children; a partner without parents in the chart sits beside the other
const couples = new Map();
people.forEach((p) => {
  const parents = parentsOf(p);
  if (parents.length === 0) return;
  const key = parents.map((q) => q[PERSON]).join("|");
  if (!couples.has(key)) couples.set(key, { parents, children: [] });
  couples.get(key).children.push(p);
});
const partnerOf = new Map();
couples.forEach(({ parents }) => {
  if (parents.length === 2) {
    partnerOf.set(parents[0][PERSON], parents[1]);
    partnerOf.set(parents[1][PERSON], parents[0]);
  }
});

// Layout row by row: siblings centred under their parents, a married-in partner next to the spouse,
// then a left-to-right sweep keeps one unit between neighbours in birth order
const generations = [...new Set(people.map((p) => p.gen))];
generations.forEach((g) => {
  const rowPeople = people.filter((p) => p.gen === g);
  couples.forEach(({ parents, children }) => {
    const kids = children.filter((c) => c.gen === g);
    const mid = parents.reduce((s, q) => s + (q.x ?? 0), 0) / parents.length;
    kids.forEach((c, k) => { c.want = mid + k - (kids.length - 1) / 2; });
  });
  rowPeople.forEach((p) => {
    const partner = partnerOf.get(p[PERSON]);
    if (p.want == null && partner?.want != null) p.want = partner.want + (p.num < partner.num ? -1 : 1);
  });
  rowPeople.forEach((p, i) => {
    const prev = rowPeople[i - 1];
    p.x = prev ? Math.max(p.want ?? -Infinity, prev.x + 1) : (p.want ?? 0);
  });
});

// Mating lines, the drop to each sibship line and the short drop to each child, all at right angles
const segments = [];
couples.forEach(({ parents, children }) => {
  const parentY = parents[0].gen;
  const xs = parents.map((q) => q.x);
  const mid = xs.reduce((s, v) => s + v, 0) / xs.length;
  const sibY = parentY + 0.5;
  const kidXs = children.map((c) => c.x);
  if (parents.length === 2) segments.push([[Math.min(...xs), parentY], [Math.max(...xs), parentY]]);
  segments.push([[mid, parentY], [mid, sibY]]);
  segments.push([[Math.min(mid, ...kidXs), sibY], [Math.max(mid, ...kidXs), sibY]]);
  children.forEach((c) => segments.push([[c.x, sibY], [c.x, c.gen]]));
});

// One series per symbol in use: shape from sex, filled when affected, open when not
const shapeOf = (p) => SHAPES.find((s) => s.sex === String(p[SEX] ?? "").toLowerCase()) ?? SHAPES[2];
const personSeries = SHAPES.flatMap((shape) => [true, false].map((affected) => ({
  type: "scatter",
  name: `${affected ? "Affected" : "Unaffected"} ${shape.label}`,
  symbol: shape.symbol,
  symbolSize: SYMBOL_SIZE,
  z: 3,
  itemStyle: { color: affected ? t.palette[0] : t.pageBg, borderColor: t.ink, borderWidth: 3, opacity: 1 },
  label: { show: true, position: "bottom", distance: 8, color: t.inkSoft, fontSize: 16,
           formatter: (d) => d.value[2] },
  data: people.filter((p) => shapeOf(p) === shape && Boolean(p[AFFECTED]) === affected)
    .map((p) => [p.x, p.gen, p.num]),
}))).filter((s) => s.data.length > 0);

const deceased = people.filter((p) => p[DECEASED] === true);
const probands = people.filter((p) => p[PROBAND] === true);
const markerSeries = [
  {
    type: "scatter",
    name: DECEASED,
    symbol: "path://M0,40 L40,0",
    symbolSize: SYMBOL_SIZE * 1.45,
    z: 4,
    itemStyle: { color: "transparent", borderColor: t.ink, borderWidth: 3.5 },
    data: deceased.map((p) => [p.x, p.gen]),
  },
  {
    type: "scatter",
    name: PROBAND,
    symbol: "path://M40,0 L35,19 L29,13 L5,37 L3,35 L27,11 L21,5 Z",
    symbolSize: SYMBOL_SIZE * 0.95,
    symbolOffset: [-SYMBOL_SIZE * 0.95, SYMBOL_SIZE * 0.8],
    z: 4,
    itemStyle: { color: t.ink, borderColor: t.ink, borderWidth: 1 },
    data: probands.map((p) => [p.x, p.gen]),
  },
].filter((s) => s.data.length > 0);

const allX = people.map((p) => p.x);
const lastGen = Math.max(...generations);
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Hereditary Hearing Loss · pedigree-genetic · javascript · echarts · anyplot.ai",
    subtext: `A family of orchestral players, ${probands.length ? "proband marked by the arrow, " : ""}affected members filled`,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 19, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    data: [...personSeries, ...markerSeries].map((s) => s.name),
    bottom: 22,
    itemWidth: 28,
    itemHeight: 28,
    itemGap: 30,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid: { left: 110, right: 70, top: 100, bottom: 120 },
  xAxis: {
    type: "value",
    min: Math.min(...allX) - 0.8,
    max: Math.max(...allX) + 0.8,
    show: false,
  },
  yAxis: {
    type: "value",
    inverse: true,
    min: Math.min(...generations) - 0.35,
    max: lastGen + 0.35,
    interval: 1,
    name: "Generation",
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
    axisLabel: {
      color: t.ink,
      fontSize: 22,
      fontWeight: 600,
      customValues: generations,
      formatter: (v) => toRoman(v),
    },
  },
  series: [
    {
      type: "lines",
      name: "Lines of descent",
      coordinateSystem: "cartesian2d",
      z: 1,
      lineStyle: { color: t.ink, width: 3, opacity: 1 },
      data: segments.map((coords) => ({ coords })),
    },
    ...personSeries,
    ...markerSeries,
  ],
});
