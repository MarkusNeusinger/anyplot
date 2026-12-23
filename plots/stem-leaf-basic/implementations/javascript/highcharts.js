// anyplot.ai
// stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const LEAF_COLUMNS = 13; // leaf columns each side keeps, so the digits sit at a compact, even pitch

// Columns: set these to your data's column names
const EGGS = "Clutch size (eggs per nest)"; // role: value
const BEACH = "Nesting beach"; // role: group

// Data: replace this block with your own records, one object per row
const pelicanPoint = [
  112, 97, 131, 105, 89, 118, 124, 108, 142, 101, 115, 78, 126, 110, 134, 103, 121, 94, 117, 108, 129, 151, 113,
  122, 138,
];
const sandbarCove = [
  104, 91, 116, 64, 99, 123, 86, 107, 132, 95, 111, 72, 102, 119, 88, 145, 93, 104, 127, 83, 109, 96, 114, 100,
];
const data = [
  ...pelicanPoint.map((v) => ({ [BEACH]: "Pelican Point", [EGGS]: v })),
  ...sandbarCove.map((v) => ({ [BEACH]: "Sandbar Cove", [EGGS]: v })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[EGGS]));
const values = rows.map((d) => d[EGGS]);
const span = Math.max(...values) - Math.min(...values) || 1;
// stem unit: the power of ten that gives at most about 15 stem rows; the leaf is the next digit
const stemUnit = 10 ** Math.ceil(Math.log10(span / 15));
const leafUnit = stemUnit / 10;
const decimals = Math.max(0, -Math.round(Math.log10(leafUnit)));
const split = (v) => {
  const scaled = Math.round(v / leafUnit);
  const stem = Math.floor(scaled / 10);
  return { stem, leaf: scaled - stem * 10 };
};
const leaves = rows.map((d) => ({ group: d[BEACH] ?? "", ...split(d[EGGS]) }));
const stems = leaves.map((l) => l.stem);
const [minStem, maxStem] = [Math.min(...stems), Math.max(...stems)];
const stemRows = Array.from({ length: maxStem - minStem + 1 }, (_, i) => minStem + i);

// two groups sit back to back (first on the left); one group, or any other count, fills the right side
const groups = [...new Set(leaves.map((l) => l.group))];
const sides = groups.length === 2 ? [{ names: [groups[0]], dir: -1 }, { names: [groups[1]], dir: 1 }] : [{ names: groups, dir: 1 }];
const sideSeries = sides.map((side, s) => {
  const points = [];
  for (const stem of stemRows) {
    const row = leaves
      .filter((l) => l.stem === stem && side.names.includes(l.group))
      .map((l) => l.leaf)
      .sort((a, b) => a - b);
    row.forEach((leaf, i) => points.push({ x: side.dir * (i + 1), y: stem, leaf }));
  }
  return { side, color: t.palette[sides.length === 2 ? s : 0], points };
});
const reach = Math.max(1, ...sideSeries.map((ss) => Math.max(0, ...ss.points.map((p) => Math.abs(p.x)))));
// a fixed digit pitch: each side keeps room for at least LEAF_COLUMNS leaves
const halfWidth = Math.max(reach, LEAF_COLUMNS);
const leftReach = sides.length === 2 ? halfWidth : 2;
const headerY = minStem - 1;

const keyLeaf = leaves[0];
const keyValue = ((keyLeaf.stem * 10 + keyLeaf.leaf) * leafUnit).toFixed(decimals);
const groupLabel = (names) => (names.length === 1 && names[0] !== "" ? names[0] : EGGS);

const digitLabels = (color) => ({
  enabled: true,
  format: "{point.leaf}",
  align: "center",
  verticalAlign: "middle",
  y: 0,
  crop: false,
  overflow: "allow",
  style: { color, fontSize: "34px", fontWeight: "600", textOutline: "none" },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginLeft: 40,
    marginRight: 40,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "stem-leaf-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${EGGS} by ${BEACH.toLowerCase()} · Key: ${keyLeaf.stem} | ${keyLeaf.leaf} = ${keyValue}`,
    style: { color: t.inkSoft, fontSize: "18px" },
  },
  legend: { enabled: false },
  tooltip: {
    headerFormat: "",
    pointFormatter() {
      const value = ((this.y * 10 + this.leaf) * leafUnit).toFixed(decimals);
      return `${this.series.name}: <b>${value}</b>`;
    },
  },
  xAxis: {
    visible: false,
    min: -leftReach - 0.6,
    max: halfWidth + 0.6,
    startOnTick: false,
    endOnTick: false,
  },
  yAxis: {
    visible: false,
    reversed: true,
    min: headerY - 0.4,
    max: maxStem + 0.5,
    startOnTick: false,
    endOnTick: false,
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false }, states: { inactive: { opacity: 1 } } },
  },
  series: [
    ...sideSeries.map((ss) => ({
      name: groupLabel(ss.side.names),
      color: ss.color,
      data: ss.points,
      dataLabels: digitLabels(ss.color),
    })),
    // the dividing line between the stem column and each side's leaves
    ...sideSeries.map((ss) => ({
      type: "line",
      name: "Divider",
      color: t.inkSoft,
      lineWidth: 2,
      enableMouseTracking: false,
      data: [
        [ss.side.dir * 0.6, minStem - 0.5],
        [ss.side.dir * 0.6, maxStem + 0.5],
      ],
    })),
    {
      name: "Stem",
      color: t.ink,
      enableMouseTracking: false,
      data: stemRows.map((stem) => ({ x: 0, y: stem, leaf: stem })),
      dataLabels: digitLabels(t.ink),
    },
    {
      name: "Group",
      enableMouseTracking: false,
      data: sideSeries.map((ss) => ({
        x: ss.side.dir * 0.9,
        y: headerY,
        name: groupLabel(ss.side.names),
        dataLabels: { align: ss.side.dir < 0 ? "right" : "left", style: { color: ss.color } },
      })),
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        verticalAlign: "middle",
        y: 0,
        crop: false,
        overflow: "allow",
        style: { color: t.ink, fontSize: "20px", fontWeight: "600", textOutline: "none" },
      },
    },
  ],
});
