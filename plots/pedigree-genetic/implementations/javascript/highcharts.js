// anyplot.ai
// pedigree-genetic: Pedigree Chart for Genetic Inheritance
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0]; // Imprint palette position 1 — the one data color: affected

// Constants
const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"];
const SHAPES = { male: "square", female: "circle" }; // any other sex value draws a diamond
const SEX_LABELS = { male: "Male", female: "Female", unknown: "Unknown sex" };
const R = 20; // symbol radius in CSS px
const MARGIN = { top: 100, right: 50, bottom: 110, left: 130 };

// Columns: set these to your data's column names
const ANIMAL = "Animal ID"; // role: person_id
const SIRE = "Sire ID"; // role: father_id
const DAM = "Dam ID"; // role: mother_id
const SEX = "Sex"; // role: sex
const AFFECTED = "Leucistic coat"; // role: affected
const DECEASED = "Deceased"; // role: deceased
const PROBAND = "Proband"; // role: proband

// Data: replace this block with your own records, one object per row
const row = (id, sire, dam, sex, affected, deceased, proband) => ({
  [ANIMAL]: id, [SIRE]: sire, [DAM]: dam, [SEX]: sex,
  [AFFECTED]: affected, [DECEASED]: deceased, [PROBAND]: proband,
});
const data = [
  row("I-1", null, null, "male", false, true, false),
  row("I-2", null, null, "female", true, true, false),
  row("II-1", null, null, "male", false, false, false),
  row("II-2", "I-1", "I-2", "female", false, false, false),
  row("II-3", "I-1", "I-2", "male", true, false, false),
  row("II-4", "I-1", "I-2", "female", false, true, false),
  row("II-5", "I-1", "I-2", "male", false, false, false),
  row("II-6", null, null, "female", false, false, false),
  row("III-1", "II-1", "II-2", "female", false, false, false),
  row("III-2", "II-1", "II-2", "female", true, false, true),
  row("III-3", "II-1", "II-2", "male", true, true, false),
  row("III-4", "II-1", "II-2", "unknown", false, true, false),
  row("III-5", "II-5", "II-6", "male", false, false, false),
  row("III-6", null, null, "female", true, false, false),
  row("IV-1", "III-5", "III-6", "female", true, false, false),
  row("IV-2", "III-5", "III-6", "male", false, false, false),
  row("IV-3", "III-5", "III-6", "male", true, false, false),
];

// Plot: reads only data and the constants above
const people = data.filter((d) => d[ANIMAL] != null);
const byId = new Map(people.map((d) => [d[ANIMAL], d]));
const genOf = (id) => ROMAN.indexOf(String(id).split("-")[0]);
const numOf = (id) => Number(String(id).split("-")[1]);
const parentKey = (d) => (byId.has(d[SIRE]) && byId.has(d[DAM]) ? `${d[SIRE]}|${d[DAM]}` : null);

// Couples follow from shared children
const couples = new Map();
people.forEach((d) => {
  const key = parentKey(d);
  if (key) couples.set(key, [...(couples.get(key) ?? []), d[ANIMAL]]);
});
const partnerOf = new Map();
couples.forEach((_, key) => {
  const [sire, dam] = key.split("|");
  partnerOf.set(sire, dam);
  partnerOf.set(dam, sire);
});

// Layout: rows top-down, siblings centred under their parents, a partner without parents beside the spouse,
// order within a row by ID and at least one unit between neighbours
const gens = [...new Set(people.map((d) => genOf(d[ANIMAL])))].sort((a, b) => a - b);
const xPos = new Map();
gens.forEach((g) => {
  const rowPeople = people.filter((d) => genOf(d[ANIMAL]) === g).sort((a, b) => numOf(a[ANIMAL]) - numOf(b[ANIMAL]));
  const want = new Map();
  rowPeople.forEach((d) => {
    const key = parentKey(d);
    const [sire, dam] = key ? key.split("|") : [];
    if (key && xPos.has(sire) && xPos.has(dam)) {
      const sibs = couples.get(key);
      want.set(d[ANIMAL], (xPos.get(sire) + xPos.get(dam)) / 2 + sibs.indexOf(d[ANIMAL]) - (sibs.length - 1) / 2);
    }
  });
  rowPeople.forEach((d, i) => {
    const partner = partnerOf.get(d[ANIMAL]);
    if (!want.has(d[ANIMAL]) && want.has(partner)) {
      const partnerIndex = rowPeople.findIndex((p) => p[ANIMAL] === partner);
      want.set(d[ANIMAL], want.get(partner) + (i < partnerIndex ? -1 : 1));
    }
  });
  let prev = -Infinity;
  rowPeople.forEach((d) => {
    const x = Math.max(want.get(d[ANIMAL]) ?? prev + 1, prev + 1);
    xPos.set(d[ANIMAL], Number.isFinite(x) ? x : 0);
    prev = xPos.get(d[ANIMAL]);
  });
});

const xs = [...xPos.values()];
const xMin = Math.min(...xs) - 0.7;
const xMax = Math.max(...xs) + 0.7;
const yMin = gens[0] - 0.5;
const yMax = gens[gens.length - 1] + 0.5;
const plotW = window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right;
const plotH = window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom;
const ux = (px) => (px * (xMax - xMin)) / plotW; // CSS px → x units
const uy = (px) => (px * (yMax - yMin)) / plotH; // CSS px → y units (the axis runs downward)
const at = (id) => [xPos.get(id), genOf(id)];

// Mating lines, drops and sibship lines, all at right angles; null breaks the path
const links = [];
couples.forEach((kids, key) => {
  const [sire, dam] = key.split("|");
  const [xs1, y] = at(sire);
  const [xd] = at(dam);
  const mid = (xs1 + xd) / 2;
  const kidXs = kids.map((k) => xPos.get(k));
  const ySib = genOf(kids[0]) - 0.5;
  links.push([xs1, y], [xd, y], null, [mid, y], [mid, ySib], null);
  links.push([Math.min(mid, ...kidXs), ySib], [Math.max(mid, ...kidXs), ySib], null);
  kidXs.forEach((x) => links.push([x, ySib], [x, ySib + 0.5], null));
});

// Pedigree markings as marker symbols, so the legend shows the same glyph as the chart:
// a diagonal stroke across the symbol for the deceased, an arrow from the lower left for the proband
Highcharts.SVGRenderer.prototype.symbols.slash = (x, y, w, h) => [["M", x, y + h], ["L", x + w, y]];
Highcharts.SVGRenderer.prototype.symbols.arrow = (x, y, w, h) => [
  ["M", x, y + h], ["L", x + w, y],
  ["M", x + 0.55 * w, y], ["L", x + w, y], ["L", x + w, y + 0.45 * h],
];
const ARROW_R = 22;
const arrowShift = (R + 5) * Math.SQRT1_2 + ARROW_R; // arrow tip ends just outside the symbol
const slashes = people.filter((d) => d[DECEASED] === true).map((d) => at(d[ANIMAL]));
const arrows = people.filter((d) => d[PROBAND] === true).map((d) => {
  const [x, y] = at(d[ANIMAL]);
  return [x - ux(arrowShift), y + uy(arrowShift)];
});

const sexes = [...new Set(people.map((d) => d[SEX]))];
const lineStyle = { type: "line", color: t.ink, lineWidth: 2.5, marker: { enabled: false }, enableMouseTracking: false, cropThreshold: Infinity };
const markStyle = {
  type: "scatter", zIndex: 4, enableMouseTracking: false, dataLabels: { enabled: false },
  marker: { lineWidth: 3, lineColor: t.ink, fillColor: "none" },
};
const title = "Coat Colour in a Lynx Line · pedigree-genetic · javascript · highcharts · anyplot.ai";

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: title,
    style: { color: t.ink, fontSize: `${Math.max(15, Math.round((22 * 67) / Math.max(67, title.length)))}px`, fontWeight: "600" },
  },
  subtitle: {
    text: `${AFFECTED}: filled symbol · ${people.length} animals in ${gens.length} generations`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: { visible: false, min: xMin, max: xMax, startOnTick: false, endOnTick: false },
  yAxis: {
    reversed: true,
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 1,
    gridLineWidth: 0,
    title: { text: "Generation", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: {
      formatter() {
        return ROMAN[this.value] ?? "";
      },
      style: { color: t.ink, fontSize: "20px", fontWeight: "600" },
    },
  },
  legend: {
    align: "center",
    verticalAlign: "bottom",
    itemDistance: 36,
    symbolWidth: 34,
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: `<b>{point.id}</b><br/>${SEX}: {point.sex}<br/>${AFFECTED}: {point.affected}`,
  },
  plotOptions: {
    series: { animation: false, states: { inactive: { opacity: 1 } } },
    scatter: {
      zIndex: 3,
      marker: { radius: R, lineWidth: 2.5, lineColor: t.ink, fillColor: t.pageBg },
      dataLabels: {
        enabled: true,
        format: "{point.num}",
        verticalAlign: "top",
        y: R - 4,
        crop: false,
        overflow: "allow",
        allowOverlap: true,
        style: { color: t.inkSoft, fontSize: "15px", fontWeight: "normal", textOutline: "none" },
      },
    },
  },
  series: [
    { ...lineStyle, name: "Lines of descent", data: links, showInLegend: false, zIndex: 1 },
    ...sexes.map((sex) => ({
      type: "scatter",
      name: SEX_LABELS[sex] ?? String(sex),
      marker: { symbol: SHAPES[sex] ?? "diamond" },
      data: people
        .filter((d) => d[SEX] === sex)
        .map((d) => ({
          x: xPos.get(d[ANIMAL]),
          y: genOf(d[ANIMAL]),
          id: d[ANIMAL],
          num: numOf(d[ANIMAL]),
          sex: SEX_LABELS[sex] ?? String(sex),
          affected: d[AFFECTED] === true ? "yes" : "no",
          marker: { fillColor: d[AFFECTED] === true ? BRAND : t.pageBg },
        })),
    })),
    {
      type: "scatter",
      name: `Affected (${AFFECTED.toLowerCase()})`,
      marker: { symbol: "square", fillColor: BRAND },
      dataLabels: { enabled: false },
      data: [],
    },
    ...(slashes.length ? [{ ...markStyle, name: DECEASED, data: slashes, marker: { ...markStyle.marker, symbol: "slash", radius: R * 1.3 } }] : []),
    ...(arrows.length ? [{ ...markStyle, name: PROBAND, data: arrows, marker: { ...markStyle.marker, symbol: "arrow", radius: ARROW_R, lineWidth: 3.5 } }] : []),
  ],
});
