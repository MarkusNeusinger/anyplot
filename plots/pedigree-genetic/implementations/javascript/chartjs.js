// anyplot.ai
// pedigree-genetic: Pedigree Chart for Genetic Inheritance
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 91/100 | Created: 2026-12-23
const t = window.ANYPLOT_TOKENS;

// Constants: pedigree notation and layout spacing (one slot per person, rows one unit apart)
const SHAPES = { male: "rect", female: "circle" }; // any other sex draws as a diamond
const SEX_NAMES = { male: "Male", female: "Female" };
const FAMILY_GAP = 0.6; // extra room around a couple's children so neighbouring sibships stay apart
const ROMAN = [[10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
const toRoman = (n) => ROMAN.reduce((s, [v, r]) => { while (n >= v) { s += r; n -= v; } return s; }, "");

// Columns: set these to your data's column names
const PERSON = "Person";  // role: person_id
const FATHER = "Father";  // role: father_id
const MOTHER = "Mother";  // role: mother_id
const SEX = "Sex";  // role: sex
const AFFECTED = "Affected";  // role: affected
const DECEASED = "Deceased";  // role: deceased
const PROBAND = "Proband";  // role: proband

// Data: replace this block with your own records, one object per row
// An invented family with an X-linked recessive inability to sweat (heat intolerance)
const data = [
  { [PERSON]: "I-1", [FATHER]: null, [MOTHER]: null, [SEX]: "male", [AFFECTED]: true, [DECEASED]: true, [PROBAND]: false },
  { [PERSON]: "I-2", [FATHER]: null, [MOTHER]: null, [SEX]: "female", [AFFECTED]: false, [DECEASED]: true, [PROBAND]: false },
  { [PERSON]: "II-1", [FATHER]: null, [MOTHER]: null, [SEX]: "male", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "II-2", [FATHER]: "I-1", [MOTHER]: "I-2", [SEX]: "female", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "II-3", [FATHER]: "I-1", [MOTHER]: "I-2", [SEX]: "male", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "II-4", [FATHER]: null, [MOTHER]: null, [SEX]: "male", [AFFECTED]: false, [DECEASED]: true, [PROBAND]: false },
  { [PERSON]: "II-5", [FATHER]: "I-1", [MOTHER]: "I-2", [SEX]: "female", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "III-1", [FATHER]: "II-1", [MOTHER]: "II-2", [SEX]: "male", [AFFECTED]: true, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "III-2", [FATHER]: null, [MOTHER]: null, [SEX]: "male", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "III-3", [FATHER]: "II-1", [MOTHER]: "II-2", [SEX]: "female", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "III-4", [FATHER]: "II-1", [MOTHER]: "II-2", [SEX]: "male", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "III-5", [FATHER]: "II-4", [MOTHER]: "II-5", [SEX]: "male", [AFFECTED]: true, [DECEASED]: false, [PROBAND]: true },
  { [PERSON]: "III-6", [FATHER]: null, [MOTHER]: null, [SEX]: "male", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "III-7", [FATHER]: "II-4", [MOTHER]: "II-5", [SEX]: "female", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "III-8", [FATHER]: "II-4", [MOTHER]: "II-5", [SEX]: "unknown", [AFFECTED]: false, [DECEASED]: true, [PROBAND]: false },
  { [PERSON]: "III-9", [FATHER]: "II-4", [MOTHER]: "II-5", [SEX]: "male", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "IV-1", [FATHER]: "III-2", [MOTHER]: "III-3", [SEX]: "male", [AFFECTED]: true, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "IV-2", [FATHER]: "III-2", [MOTHER]: "III-3", [SEX]: "female", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "IV-3", [FATHER]: "III-2", [MOTHER]: "III-3", [SEX]: "female", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "IV-4", [FATHER]: "III-6", [MOTHER]: "III-7", [SEX]: "male", [AFFECTED]: false, [DECEASED]: false, [PROBAND]: false },
  { [PERSON]: "IV-5", [FATHER]: "III-6", [MOTHER]: "III-7", [SEX]: "male", [AFFECTED]: true, [DECEASED]: false, [PROBAND]: false },
];

// Plot: reads only data and the constants above
const people = data.filter((d) => d[PERSON] != null).map((d) => ({ ...d, [PERSON]: String(d[PERSON]) }));
const byId = new Map(people.map((d) => [d[PERSON], d]));
const byIdOrder = (a, b) => a.localeCompare(b, "en", { numeric: true });
const parentsIn = (id) => [byId.get(id)[FATHER], byId.get(id)[MOTHER]].map((p) => (p == null ? null : String(p))).filter((p) => byId.has(p));

// Couples follow from shared children; the father stands on the left
const couples = new Map();
people.forEach((d) => {
  const parents = parentsIn(d[PERSON]);
  if (!parents.length) return;
  const key = parents.join("|");
  if (!couples.has(key)) couples.set(key, { partners: parents, children: [] });
  couples.get(key).children.push(d[PERSON]);
});
const coupleOf = new Map();
couples.forEach((c) => {
  c.children.sort(byIdOrder);
  c.partners.forEach((p) => { if (!coupleOf.has(p)) coupleOf.set(p, c); });
  c.owner = c.partners.find((p) => parentsIn(p).length) ?? c.partners[0];
});
const ledCouple = (id) => (coupleOf.get(id)?.owner === id ? coupleOf.get(id) : null);

// Width of a person's branch: their couple, or the summed branches of their children
const branchWidth = (id) => {
  const c = ledCouple(id);
  if (!c) return 1;
  const kids = c.children.reduce((s, k) => s + branchWidth(k), 0);
  return kids ? Math.max(c.partners.length, kids + FAMILY_GAP) : c.partners.length;
};

// Place each branch top-down: the couple centred over the room its children need
const pos = new Map();
const placedCouples = [];
const placeBranch = (id, left, gen) => {
  const c = ledCouple(id);
  const center = left + branchWidth(id) / 2;
  if (!c) { pos.set(id, { x: center, gen }); return; }
  c.partners.forEach((p, i) => pos.set(p, { x: center + i - (c.partners.length - 1) / 2, gen }));
  placedCouples.push({ couple: c, mid: center, gen });
  let start = center - c.children.reduce((s, k) => s + branchWidth(k), 0) / 2;
  c.children.forEach((k) => { if (!pos.has(k)) placeBranch(k, start, gen + 1); start += branchWidth(k); });
};
let cursor = 0;
people
  .map((d) => d[PERSON])
  .filter((id) => !parentsIn(id).length && (coupleOf.get(id)?.owner ?? id) === id)
  .sort(byIdOrder)
  .forEach((id) => { placeBranch(id, cursor, 1); cursor += branchWidth(id) + 1; });
people.forEach((d) => { if (!pos.has(d[PERSON])) { placeBranch(d[PERSON], cursor, 1); cursor += branchWidth(d[PERSON]) + 1; } });

// Number each person within the row, rising from left to right
const gens = [...new Set([...pos.values()].map((p) => p.gen))].sort((a, b) => a - b);
const rank = new Map();
gens.forEach((g) => people.filter((d) => pos.get(d[PERSON]).gen === g)
  .sort((a, b) => pos.get(a[PERSON]).x - pos.get(b[PERSON]).x)
  .forEach((d, i) => rank.set(d[PERSON], i + 1)));

// Mating lines, descent lines, sibship lines and drops, all at right angles; a NaN point breaks the line
const GAP = { x: NaN, y: NaN };
const connectors = [];
placedCouples.forEach(({ couple, mid, gen }) => {
  const xs = couple.partners.map((p) => pos.get(p).x);
  if (xs.length > 1) connectors.push({ x: Math.min(...xs), y: gen }, { x: Math.max(...xs), y: gen }, GAP);
  const kidXs = couple.children.map((k) => pos.get(k).x);
  connectors.push({ x: mid, y: gen }, { x: mid, y: gen + 0.5 }, GAP);
  connectors.push({ x: Math.min(mid, ...kidXs), y: gen + 0.5 }, { x: Math.max(mid, ...kidXs), y: gen + 0.5 }, GAP);
  couple.children.forEach((k) => connectors.push({ x: pos.get(k).x, y: gen + 0.5 }, { x: pos.get(k).x, y: pos.get(k).gen }, GAP));
});

// One dataset per sex and status, so the legend explains every marking in use
const R = 17; // circle radius in CSS px; squares and diamonds take the same width
const sexOf = (d) => String(d[SEX] ?? "").toLowerCase();
const groups = [];
[true, false].forEach((aff) => [...Object.keys(SHAPES), "other"].forEach((sex) => {
  const members = people.filter((d) => Boolean(d[AFFECTED]) === aff && (SHAPES[sexOf(d)] ? sexOf(d) === sex : sex === "other"));
  if (!members.length) return;
  const shape = SHAPES[sex] ?? "rectRot";
  groups.push({
    label: `${SEX_NAMES[sex] ?? "Unknown sex"}, ${aff ? "" : "not "}${AFFECTED.toLowerCase()}`,
    data: members.map((d) => ({ x: pos.get(d[PERSON]).x, y: pos.get(d[PERSON]).gen, id: d[PERSON] })),
    pointStyle: shape,
    pointRadius: shape === "circle" ? R : R * Math.SQRT2,
    pointHoverRadius: shape === "circle" ? R + 2 : R * Math.SQRT2 + 2,
    backgroundColor: aff ? t.palette[0] : t.pageBg,
    borderColor: t.ink,
    borderWidth: 2.5,
    order: 1,
  });
}));

const deceased = people.filter((d) => d[DECEASED]).map((d) => ({ x: pos.get(d[PERSON]).x, y: pos.get(d[PERSON]).gen }));
const probands = people.filter((d) => d[PROBAND]).map((d) => pos.get(d[PERSON]));
const ARROW_TAIL = [-0.62, 0.42]; // offsets from the proband's symbol, in slots and rows
const ARROW_TIP = [-0.2, 0.13];
const arrowShaft = probands.flatMap((p) => [
  { x: p.x + ARROW_TAIL[0], y: p.gen + ARROW_TAIL[1] },
  { x: p.x + ARROW_TIP[0] * 1.1, y: p.gen + ARROW_TIP[1] * 1.1 },
  GAP,
]);
const arrowTips = probands.map((p) => ({ x: p.x + ARROW_TIP[0], y: p.gen + ARROW_TIP[1] }));

// The key's proband glyph: a small arrow pointing up and to the right, drawn at twice its size for a sharp edge
const ICON = 26;
const iconCanvas = document.createElement("canvas");
iconCanvas.width = iconCanvas.height = ICON * 2;
const ic = iconCanvas.getContext("2d");
ic.scale(2, 2);
ic.strokeStyle = ic.fillStyle = t.ink;
ic.lineWidth = 3;
ic.beginPath(); ic.moveTo(3, ICON - 3); ic.lineTo(ICON - 9, 9); ic.stroke();
ic.beginPath(); ic.moveTo(ICON - 2, 2); ic.lineTo(ICON - 4, 13); ic.lineTo(ICON - 13, 4); ic.closePath(); ic.fill();
const arrowIcon = new Image(ICON, ICON);
arrowIcon.src = iconCanvas.toDataURL();

// Person numbers under each symbol
const personNumbers = {
  id: "personNumbers",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = t.inkSoft;
    ctx.font = "600 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    pos.forEach((p, id) => ctx.fillText(String(rank.get(id)), scales.x.getPixelForValue(p.x), scales.y.getPixelForValue(p.gen) + R + 9));
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "Inherited Heat Intolerance · pedigree-genetic · javascript · chartjs · anyplot.ai";
const xs = [...pos.values()].map((p) => p.x);

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...groups,
      {
        label: DECEASED,
        data: deceased,
        pointStyle: "line",
        rotation: -50,
        pointRadius: R * 1.75,
        pointHoverRadius: R * 1.75,
        borderColor: t.ink,
        backgroundColor: t.ink,
        borderWidth: 3,
        order: 0,
      },
      {
        label: PROBAND,
        data: arrowTips,
        pointStyle: "triangle",
        // the head turns along the shaft as drawn in pixels
        rotation: (ctx) => {
          const { x, y } = ctx.chart.scales;
          const dx = x.getPixelForValue(ARROW_TIP[0]) - x.getPixelForValue(ARROW_TAIL[0]);
          const dy = y.getPixelForValue(ARROW_TIP[1]) - y.getPixelForValue(ARROW_TAIL[1]);
          return (Math.atan2(dy, dx) * 180) / Math.PI + 90;
        },
        pointRadius: 9,
        pointHoverRadius: 9,
        borderColor: t.ink,
        backgroundColor: t.ink,
        borderWidth: 1,
        order: 0,
      },
      {
        label: "arrow",
        data: arrowShaft,
        showLine: true,
        spanGaps: false,
        pointRadius: 0,
        pointHoverRadius: 0,
        borderColor: t.ink,
        borderWidth: 3,
        order: 0,
      },
      {
        label: "lines",
        data: connectors,
        showLine: true,
        spanGaps: false,
        pointRadius: 0,
        pointHoverRadius: 0,
        borderColor: t.inkSoft,
        borderWidth: 2.5,
        order: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 16, left: 8 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: Math.round(22 * Math.min(1, 67 / title.length)), weight: "600" }, padding: { top: 6, bottom: 4 } },
      subtitle: {
        display: true,
        text: "Affected sons of unaffected carrier mothers, no father-to-son passing: an X-linked recessive pattern",
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 14 },
      },
      legend: {
        position: "right",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          padding: 18,
          // the proband arrow points up and to the right in the key, as on the chart
          generateLabels: (chart) => Chart.defaults.plugins.legend.labels.generateLabels(chart)
            .filter((item) => !["lines", "arrow"].includes(item.text))
            .map((item) => (item.text === PROBAND ? { ...item, pointStyle: arrowIcon, rotation: 0 } : item)),
        },
      },
      tooltip: {
        filter: (item) => item.dataset.label !== "lines" && item.dataset.label !== "arrow",
        callbacks: { label: (item) => `${item.raw.id ?? ""} ${item.dataset.label}`.trim() },
      },
    },
    scales: {
      x: { display: false, min: Math.min(...xs) - 0.8, max: Math.max(...xs) + 0.5 },
      y: {
        reverse: true,
        min: Math.min(...gens) - 0.35,
        max: Math.max(...gens) + 0.4,
        afterBuildTicks: (axis) => { axis.ticks = gens.map((g) => ({ value: g })); },
        ticks: { color: t.ink, font: { size: 20, weight: "600" }, padding: 12, callback: (v) => toRoman(v) },
        grid: { display: false },
        border: { display: false },
        title: { display: true, text: "Generation", color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [personNumbers],
});
// the icon decodes after the first draw; redraw the key once it is ready
arrowIcon.decode().then(() => chart.update("none"));
