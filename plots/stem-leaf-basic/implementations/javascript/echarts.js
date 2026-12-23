// anyplot.ai
// stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const RUNNING_TIME = "Running time (min)";  // role: value
const PROGRAMME = "Programme";  // role: group

// Data: replace this block with your own records, one object per row
const documentaries = [92, 74, 108, 85, 68, 97, 81, 119, 89, 76, 104, 93, 85, 133, 79, 101, 90, 112, 87, 95, 78, 124, 83, 98, 106, 115];
const fiction = [104, 89, 121, 99, 112, 146, 94, 107, 101, 162, 118, 92, 110, 127, 96, 105, 138, 86, 113, 102, 131, 98, 116, 124, 108];
const data = [
  ...documentaries.map((v) => ({ [RUNNING_TIME]: v, [PROGRAMME]: "Documentary" })),
  ...fiction.map((v) => ({ [RUNNING_TIME]: v, [PROGRAMME]: "Fiction" })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[RUNNING_TIME]));
const values = rows.map((d) => d[RUNNING_TIME]);
const lo = Math.min(...values);
const hi = Math.max(...values);

// Leaf unit: the smallest power of ten that keeps the data's range within twenty stems
const leafUnit = 10 ** Math.ceil(Math.log10(Math.max(hi - lo, 1e-9) / 200) - 1e-9);
const split = (v) => {
  const scaled = Math.round(v / leafUnit);
  return [Math.floor(scaled / 10), ((scaled % 10) + 10) % 10];
};
const firstStem = split(lo)[0];
const lastStem = split(hi)[0];
const stems = Array.from({ length: lastStem - firstStem + 1 }, (_, i) => String(firstStem + i));

// Group order from the records; with one group the leaves go on the right only
const groups = [...new Set(rows.map((d) => d[PROGRAMME] ?? ""))];
const sideOf = (gi) => (groups.length > 1 && gi === 0 ? -1 : 1);

const leafRows = groups.map((group) => {
  const byStem = new Map(stems.map((s) => [s, []]));
  rows.filter((d) => (d[PROGRAMME] ?? "") === group).forEach((d) => {
    const [stem, leaf] = split(d[RUNNING_TIME]);
    byStem.get(String(stem)).push(leaf);
  });
  byStem.forEach((leaves) => leaves.sort((a, b) => a - b));
  return byStem;
});
const widths = leafRows.map((byStem) => Math.max(0, ...[...byStem.values()].map((l) => l.length)));

// Leaf slots run outward from the stem column, which spans STEM_HALF slots on each side of 0
const STEM_HALF = 1.1;
const SLOT_PX = 60;

// A further group on the same side starts one slot past the widest row of the one before it
const starts = groups.map((_, gi) => widths.slice(0, gi).reduce((acc, w, k) => acc + (sideOf(k) === sideOf(gi) ? w + 1 : 0), 0));
const leafSeries = groups.map((group, gi) => {
  const points = [];
  leafRows[gi].forEach((leaves, stem) => {
    leaves.forEach((leaf, k) => points.push({ value: [sideOf(gi) * (STEM_HALF + 0.5 + starts[gi] + k), stem], leaf }));
  });
  return { group, points, reach: starts[gi] + widths[gi] };
});
const reach = Math.max(4, ...leafSeries.map((s) => s.reach)) + STEM_HALF + 0.5;
const hasLeft = groups.length > 1;
const xMin = hasLeft ? -reach : -STEM_HALF - 0.5;

const [keyStem, keyLeaf] = split(values[0]);
const keyValue = +((keyStem * 10 + keyLeaf) * leafUnit).toPrecision(12);
const title = "Film Festival Running Times · stem-leaf-basic · javascript · echarts · anyplot.ai";
const digitFont = "'DejaVu Sans Mono', 'Liberation Mono', monospace";

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: title,
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: Math.round(22 * Math.min(1, 67 / title.length)), fontWeight: 600 },
  },
  graphic: [
    {
      type: "text",
      left: "center",
      bottom: 24,
      style: {
        text: `Key: ${keyStem} | ${keyLeaf} = ${keyValue} · ${RUNNING_TIME}`,
        fill: t.inkSoft,
        font: `18px ${digitFont}`,
      },
    },
  ],
  // One fixed slot per leaf digit, so a row's length reads as its count
  grid: { left: "center", width: Math.min(1480, (reach - xMin) * SLOT_PX), top: 140, bottom: 80 },
  xAxis: { type: "value", min: xMin, max: reach, show: false },
  yAxis: { type: "category", data: stems, inverse: true, show: false },
  series: [
    {
      type: "scatter",
      name: "Stem",
      symbolSize: 1,
      itemStyle: { color: "transparent", opacity: 1 },
      data: stems.map((s) => [0, s]),
      label: { show: true, position: "inside", formatter: (p) => p.value[1], color: t.ink, fontSize: 34, fontWeight: 700, fontFamily: digitFont },
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, width: 2.5, type: "solid" },
        label: { show: true, position: "start", distance: 14, color: t.ink, fontSize: 22, fontWeight: 600 },
        data: [
          ...(hasLeft ? [{ xAxis: -STEM_HALF, label: { formatter: groups[0], align: "right", offset: [-12, 0] } }] : []),
          { xAxis: STEM_HALF, label: { formatter: groups.slice(hasLeft ? 1 : 0).join(" · "), align: "left", offset: [12, 0] } },
        ],
      },
    },
    ...leafSeries.map((s, gi) => ({
      type: "scatter",
      name: s.group,
      symbolSize: 1,
      // scatter draws at 0.8 opacity by default, which the digit labels would inherit
      itemStyle: { color: "transparent", opacity: 1 },
      data: s.points,
      label: {
        show: true,
        position: "inside",
        formatter: (p) => String(p.data.leaf),
        color: t.palette[gi],
        fontSize: 34,
        fontWeight: 600,
        fontFamily: digitFont,
      },
    })),
  ],
});
