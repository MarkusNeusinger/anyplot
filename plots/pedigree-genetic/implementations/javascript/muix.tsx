// anyplot.ai
// pedigree-genetic: Pedigree Chart for Genetic Inheritance
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0]; // Imprint position 1 fills the affected symbols

// Constants
// Pedigree notation: the symbol of each sex code; any other code is drawn as unknown sex
const SEX_SHAPE = { male: "square", female: "circle" };
const SHAPE_LABEL = { square: "Male", circle: "Female", diamond: "Unknown sex" };
const LEFT_PARTNER_SHAPE = "square"; // by custom the male stands left of his partner

// Columns: set these to your data's column names
const PERSON = "Person"; // role: person_id
const FATHER = "Father"; // role: father_id
const MOTHER = "Mother"; // role: mother_id
const SEX = "Sex"; // role: sex
const AFFECTED = "Affected"; // role: affected
const DECEASED = "Deceased"; // role: deceased
const PROBAND = "Proband"; // role: proband

// Data: replace this block with your own records, one object per row
// An invented family with X-linked recessive red-green colour vision deficiency;
// the proband failed the wire-colour screening at the start of an apprenticeship.
const rows = [
  ["I-1", null, null, "male", true, true, false],
  ["I-2", null, null, "female", false, true, false],
  ["II-1", null, null, "male", false, true, false],
  ["II-2", "I-1", "I-2", "female", false, false, false],
  ["II-3", "I-1", "I-2", "male", false, false, false],
  ["II-4", null, null, "female", false, false, false],
  ["II-5", null, null, "male", false, false, false],
  ["II-6", "I-1", "I-2", "female", false, false, false],
  ["II-7", "I-1", "I-2", "male", false, true, false],
  ["III-1", "II-1", "II-2", "male", true, false, false],
  ["III-2", null, null, "male", false, false, false],
  ["III-3", "II-1", "II-2", "female", false, false, false],
  ["III-4", "II-1", "II-2", "male", false, false, false],
  ["III-5", "II-3", "II-4", "female", false, false, false],
  ["III-6", "II-3", "II-4", "male", false, false, false],
  ["III-7", "II-5", "II-6", "male", true, false, false],
  ["III-8", null, null, "female", false, false, false],
  ["III-9", "II-5", "II-6", "female", false, false, false],
  ["IV-1", "III-2", "III-3", "male", true, false, true],
  ["IV-2", "III-2", "III-3", "female", false, false, false],
  ["IV-3", "III-2", "III-3", "male", false, false, false],
  ["IV-4", "III-7", "III-8", "female", false, false, false],
  ["IV-5", "III-7", "III-8", "male", false, false, false],
  ["IV-6", "III-7", "III-8", "unknown", false, false, false],
];
const data = rows.map(([person, father, mother, sex, affected, deceased, proband]) => ({
  [PERSON]: person,
  [FATHER]: father,
  [MOTHER]: mother,
  [SEX]: sex,
  [AFFECTED]: affected,
  [DECEASED]: deceased,
  [PROBAND]: proband,
}));

// Plot: reads only data and the constants above
const TITLE = "X-linked colour blindness · pedigree-genetic · javascript · muix · anyplot.ai";
const TITLE_SIZE = Math.round(22 * Math.min(1, 67 / TITLE.length));
const TITLE_H = 64;
const FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';
const SYMBOL = 21; // half the side of a symbol, in CSS px
const STROKE = 3;

const isTrue = (v) => v === true || v === "true" || v === 1;
const byId = new Map(data.filter((d) => d[PERSON] != null).map((d) => [String(d[PERSON]), d]));
const inChart = (id) => (id != null && byId.has(String(id)) ? String(id) : null);
const idOrder = (a, b) => a.localeCompare(b, undefined, { numeric: true });

// Couples follow from shared children; each couple keeps its children in ID order
const partnerOf = new Map();
const childrenOf = new Map();
for (const d of byId.values()) {
  const father = inChart(d[FATHER]);
  const mother = inChart(d[MOTHER]);
  if (father == null && mother == null) continue;
  if (father != null && mother != null) {
    if (!partnerOf.has(father)) partnerOf.set(father, mother);
    if (!partnerOf.has(mother)) partnerOf.set(mother, father);
  }
  const key = [father, mother].join("|");
  childrenOf.set(key, [...(childrenOf.get(key) ?? []), String(d[PERSON])]);
}
for (const kids of childrenOf.values()) kids.sort(idOrder);

const hasParents = (id) => inChart(byId.get(id)[FATHER]) != null || inChart(byId.get(id)[MOTHER]) != null;
const shapeOf = (sex) => SEX_SHAPE[String(sex).toLowerCase()] ?? "diamond";
const isMale = (id) => shapeOf(byId.get(id)[SEX]) === LEFT_PARTNER_SHAPE;
const coupleOf = (id) => {
  const partner = partnerOf.get(id);
  if (partner == null) return [id];
  return isMale(id) || !isMale(partner) ? [id, partner] : [partner, id];
};
const kidsOf = (couple) => {
  const [a, b] = couple;
  const keys = b == null ? [`${a}|`, `|${a}`] : [`${a}|${b}`, `${b}|${a}`];
  return keys.flatMap((k) => childrenOf.get(k) ?? []);
};

// Generation: one below the parents; a partner who married in shares the row of the spouse
const generation = new Map();
const genOf = (id) => {
  if (generation.has(id)) return generation.get(id);
  generation.set(id, 1);
  const d = byId.get(id);
  const parents = [inChart(d[FATHER]), inChart(d[MOTHER])].filter((p) => p != null);
  const partner = partnerOf.get(id);
  let g = 1;
  if (parents.length > 0) g = 1 + Math.max(...parents.map(genOf));
  else if (partner != null && hasParents(partner)) g = genOf(partner);
  generation.set(id, g);
  return g;
};
for (const id of byId.keys()) genOf(id);

// Layout: each family unit gets the width its descendants need, the couple centred above them
const unitWidth = new Map();
const widthOf = (id) => {
  if (unitWidth.has(id)) return unitWidth.get(id);
  unitWidth.set(id, 1);
  const couple = coupleOf(id);
  const kidsSpan = kidsOf(couple).reduce((s, k) => s + widthOf(k), 0);
  const w = Math.max(couple.length, kidsSpan);
  for (const p of couple) unitWidth.set(p, w);
  return w;
};
const xOf = new Map();
const placeUnit = (id, left) => {
  const couple = coupleOf(id);
  if (couple.some((p) => xOf.has(p))) return;
  const w = widthOf(id);
  const kids = kidsOf(couple).filter((k) => !xOf.has(k));
  const kidsSpan = kids.reduce((s, k) => s + widthOf(k), 0);
  let cursor = left + (w - kidsSpan) / 2;
  for (const k of kids) {
    placeUnit(k, cursor);
    cursor += widthOf(k);
  }
  const placedKids = kids.filter((k) => xOf.has(k)).map((k) => xOf.get(k));
  const mid = placedKids.length ? (Math.min(...placedKids) + Math.max(...placedKids)) / 2 : left + w / 2;
  const centre = Math.min(left + w - couple.length / 2, Math.max(left + couple.length / 2, mid));
  couple.forEach((p, i) => xOf.set(p, centre + i - (couple.length - 1) / 2));
};
const founders = [...byId.keys()].filter((id) => !hasParents(id) && !(partnerOf.has(id) && hasParents(partnerOf.get(id))));
let nextLeft = 0;
for (const id of founders) {
  if (xOf.has(id)) continue;
  placeUnit(id, nextLeft);
  nextLeft += widthOf(id) + 0.5;
}
const people = [...byId.keys()].map((id) => ({ id, x: xOf.get(id), y: genOf(id), d: byId.get(id) }));

// Arabic numbers rise from left to right within each row
const numberOf = new Map();
const generations = [...new Set(people.map((p) => p.y))].sort((a, b) => a - b);
for (const g of generations) {
  people.filter((p) => p.y === g).sort((a, b) => a.x - b.x).forEach((p, i) => numberOf.set(p.id, i + 1));
}
const roman = (n) =>
  [[10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]].reduce((acc, [v, s]) => {
    while (n >= v) {
      acc += s;
      n -= v;
    }
    return acc;
  }, "");

// Connector lines as one line series, broken by nulls: mating, descent, sibship and child drops
const SIB_DROP = 0.42;
const lineX = [];
const lineY = [];
const segment = (pts) => {
  for (const [x, y] of pts) {
    lineX.push(x);
    lineY.push(y);
  }
  lineX.push(pts[pts.length - 1][0]);
  lineY.push(null);
};
const seenCouples = new Set();
for (const p of people) {
  const couple = coupleOf(p.id);
  const key = couple.join("|");
  if (seenCouples.has(key)) continue;
  seenCouples.add(key);
  const kids = kidsOf(couple).filter((k) => xOf.has(k));
  const xs = couple.map((c) => xOf.get(c));
  const g = genOf(couple[0]);
  if (couple.length === 2) segment([[xs[0], g], [xs[1], g]]);
  if (kids.length === 0) continue;
  const mid = (Math.min(...xs) + Math.max(...xs)) / 2;
  const sibY = g + SIB_DROP;
  const kidX = kids.map((k) => xOf.get(k));
  segment([[mid, g], [mid, sibY]]);
  segment([[Math.min(mid, ...kidX), sibY], [Math.max(mid, ...kidX), sibY]]);
  for (const k of kids) segment([[xOf.get(k), sibY], [xOf.get(k), genOf(k)]]);
}

// Symbol series: one per sex and affection status that the family has
const groups = [];
for (const shape of Object.keys(SHAPE_LABEL)) {
  for (const affected of [false, true]) {
    const members = people.filter((p) => shapeOf(p.d[SEX]) === shape && isTrue(p.d[AFFECTED]) === affected);
    if (members.length) groups.push({ id: `${shape}-${affected ? "affected" : "unaffected"}`, shape, affected, members });
  }
}
const deceasedPeople = people.filter((p) => isTrue(p.d[DECEASED]));
const probands = people.filter((p) => isTrue(p.d[PROBAND]));
const groupById = new Map(groups.map((g) => [g.id, g]));

const symbolPath = (shape, cx, cy, r) =>
  shape === "square"
    ? `M${cx - r},${cy - r}h${2 * r}v${2 * r}h${-2 * r}Z`
    : shape === "circle"
      ? `M${cx - r},${cy}a${r},${r} 0 1,0 ${2 * r},0a${r},${r} 0 1,0 ${-2 * r},0Z`
      : `M${cx},${cy - r * 1.25}l${r * 1.25},${r * 1.25}l${-r * 1.25},${r * 1.25}l${-r * 1.25},${-r * 1.25}Z`;

// Scatter marker slot: draws each person's symbol, row number, deceased slash or proband arrow
function PedigreeMarker({ seriesId, dataIndex, x, y }) {
  if (seriesId === "deceased") {
    const r = SYMBOL * 1.55;
    return <line x1={x - r} y1={y + r} x2={x + r} y2={y - r} stroke={t.ink} strokeWidth={STROKE} strokeLinecap="round" />;
  }
  if (seriesId === "proband") {
    const tipX = x - SYMBOL * 1.15;
    const tipY = y + SYMBOL * 1.15;
    const tail = SYMBOL * 1.9;
    const head = 11;
    return (
      <g stroke={t.ink} fill={t.ink} strokeWidth={STROKE} strokeLinecap="round">
        <line x1={tipX - tail} y1={tipY + tail} x2={tipX - 4} y2={tipY + 4} />
        <path d={`M${tipX},${tipY}l${-head * 1.2},${head * 0.25}l${head * 0.95},${head * 0.95}Z`} strokeWidth={1} />
      </g>
    );
  }
  const group = groupById.get(seriesId);
  const person = group.members[dataIndex];
  return (
    <g>
      <path
        d={symbolPath(group.shape, x, y, SYMBOL)}
        fill={group.affected ? BRAND : t.pageBg}
        stroke={t.ink}
        strokeWidth={STROKE}
      />
      <text x={x} y={y + SYMBOL * 1.25 + 22} textAnchor="middle" fontSize={16} fontFamily={FONT} fill={t.inkSoft}>
        {numberOf.get(person.id)}
      </text>
    </g>
  );
}

const legendMark = (shape, affected) =>
  function LegendSymbol() {
    return (
      <svg width={24} height={24} viewBox="0 0 24 24">
        <path d={symbolPath(shape, 12, 12, 8)} fill={affected ? BRAND : t.pageBg} stroke={t.ink} strokeWidth={2} />
      </svg>
    );
  };
function DeceasedMark() {
  return (
    <svg width={24} height={24} viewBox="0 0 24 24">
      <path d={symbolPath("square", 12, 12, 7)} fill={t.pageBg} stroke={t.inkSoft} strokeWidth={1.5} />
      <line x1={2} y1={22} x2={22} y2={2} stroke={t.ink} strokeWidth={2.5} strokeLinecap="round" />
    </svg>
  );
}
function ProbandMark() {
  return (
    <svg width={24} height={24} viewBox="0 0 24 24">
      <line x1={3} y1={21} x2={15} y2={9} stroke={t.ink} strokeWidth={2.5} strokeLinecap="round" />
      <path d="M20,4l-9,2l7,7Z" fill={t.ink} />
    </svg>
  );
}

const idFormatter = (members) => (_v, { dataIndex }) => {
  const p = members[dataIndex];
  return `${p.id}, generation ${roman(p.y)}`;
};
const series = [
  {
    type: "line",
    id: "connectors",
    xAxisId: "lines",
    data: lineY,
    color: t.ink,
    connectNulls: false,
    curve: "linear",
    showMark: false,
  },
  ...groups.map((g) => ({
    type: "scatter",
    id: g.id,
    xAxisId: "people",
    label: `${SHAPE_LABEL[g.shape]}, ${g.affected ? "affected" : "unaffected"}`,
    labelMarkType: legendMark(g.shape, g.affected),
    color: g.affected ? BRAND : t.inkSoft,
    markerSize: SYMBOL,
    data: g.members.map((p) => ({ x: p.x, y: p.y, id: p.id })),
    valueFormatter: idFormatter(g.members),
  })),
  ...(deceasedPeople.length
    ? [{ type: "scatter", id: "deceased", xAxisId: "people", label: DECEASED, labelMarkType: DeceasedMark,
        color: t.ink, markerSize: SYMBOL, data: deceasedPeople.map((p) => ({ x: p.x, y: p.y, id: p.id })),
        valueFormatter: idFormatter(deceasedPeople) }]
    : []),
  ...(probands.length
    ? [{ type: "scatter", id: "proband", xAxisId: "people", label: PROBAND, labelMarkType: ProbandMark,
        color: t.ink, markerSize: SYMBOL, data: probands.map((p) => ({ x: p.x, y: p.y, id: p.id })),
        valueFormatter: idFormatter(probands) }]
    : []),
];
const xs = people.map((p) => p.x);
const xMin = Math.min(...xs) - 0.9;
const xMax = Math.max(...xs) + 0.6;
const gMax = Math.max(...generations);

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartH = height - TITLE_H;

  return (
    <div style={{ width, height, background: t.pageBg, display: "flex", flexDirection: "column", fontFamily: FONT }}>
      <div
        style={{
          height: TITLE_H,
          display: "flex",
          alignItems: "flex-end",
          justifyContent: "center",
          fontSize: TITLE_SIZE,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsDataProvider
        width={width - 290}
        height={chartH}
        margin={{ top: 40, right: 24, bottom: 36, left: 24 }}
        skipAnimation
        series={series}
        xAxis={[
          { id: "people", scaleType: "linear", min: xMin, max: xMax, position: "none" },
          { id: "lines", scaleType: "linear", data: lineX, min: xMin, max: xMax, position: "none" },
        ]}
        yAxis={[
          {
            id: "generation",
            scaleType: "linear",
            reverse: true,
            min: 0.6,
            max: gMax + 0.55,
            tickInterval: generations,
            valueFormatter: (v) => roman(v),
            disableLine: true,
            disableTicks: true,
            width: 64,
            tickLabelStyle: { fontSize: 22, fontWeight: 600, fill: t.ink },
          },
        ]}
      >
        <ChartsWrapper legendPosition={{ vertical: "middle", horizontal: "end" }} legendDirection="vertical">
          <ChartsLegend
            sx={{
              fontSize: 17,
              color: t.inkSoft,
              gap: 1.5,
              flexDirection: "column",
              flexWrap: "nowrap",
              alignItems: "flex-start",
              "& .MuiChartsLabelMark-root": { width: 24, height: 24 },
            }}
          />
          <ChartsSurface sx={{ "& .MuiLineChart-line": { strokeWidth: STROKE, strokeLinecap: "square" } }}>
            <LinePlot />
            <ScatterPlot slots={{ marker: PedigreeMarker }} />
            <ChartsYAxis axisId="generation" />
          </ChartsSurface>
          <ChartsTooltip trigger="item" />
        </ChartsWrapper>
      </ChartsDataProvider>
    </div>
  );
}
