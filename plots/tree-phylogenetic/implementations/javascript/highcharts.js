// anyplot.ai
// tree-phylogenetic: Phylogenetic Tree Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NODE = "Node"; // role: species_names
const PARENT = "Parent"; // role: newick_string
const DISTANCE = "Distance from root (substitutions per site)"; // role: branch_lengths
const CLADE = "Clade";

// Data: replace this block with your own records, one object per row.
// Simplified primate phylogeny (mitochondrial DNA); each lineage has evolved
// at its own rate, so the tips end at different distances. DISTANCE is the
// cumulative distance of a node; CLADE names a highlighted clade that starts at
// that node and covers everything below it. Children keep the order of the rows.
const data = [
  { [NODE]: "Anthropoidea", [PARENT]: null, [DISTANCE]: 0, [CLADE]: null },
  { [NODE]: "Catarrhini", [PARENT]: "Anthropoidea", [DISTANCE]: 0.025, [CLADE]: null },
  { [NODE]: "Hominoidea", [PARENT]: "Catarrhini", [DISTANCE]: 0.045, [CLADE]: null },
  { [NODE]: "Hominidae", [PARENT]: "Hominoidea", [DISTANCE]: 0.06, [CLADE]: "Hominidae" },
  { [NODE]: "Homininae", [PARENT]: "Hominidae", [DISTANCE]: 0.072, [CLADE]: null },
  { [NODE]: "Hominini", [PARENT]: "Homininae", [DISTANCE]: 0.082, [CLADE]: "Hominini" },
  { [NODE]: "Human", [PARENT]: "Hominini", [DISTANCE]: 0.098, [CLADE]: null },
  { [NODE]: "Pan", [PARENT]: "Hominini", [DISTANCE]: 0.09, [CLADE]: null },
  { [NODE]: "Chimpanzee", [PARENT]: "Pan", [DISTANCE]: 0.101, [CLADE]: null },
  { [NODE]: "Bonobo", [PARENT]: "Pan", [DISTANCE]: 0.103, [CLADE]: null },
  { [NODE]: "Gorilla", [PARENT]: "Homininae", [DISTANCE]: 0.108, [CLADE]: null },
  { [NODE]: "Orangutan", [PARENT]: "Hominidae", [DISTANCE]: 0.113, [CLADE]: null },
  { [NODE]: "Gibbon", [PARENT]: "Hominoidea", [DISTANCE]: 0.119, [CLADE]: null },
  { [NODE]: "Rhesus Macaque", [PARENT]: "Catarrhini", [DISTANCE]: 0.122, [CLADE]: null },
  { [NODE]: "Marmoset", [PARENT]: "Anthropoidea", [DISTANCE]: 0.126, [CLADE]: null },
];

// Plot: reads only data and the constants above
// y = leaf order (depth-first), internal nodes take the midpoint of their
// children's y; x is the evolutionary distance itself.
const nodes = new Map(data.map((d) => [d[NODE], { name: d[NODE], x: d[DISTANCE], children: [], clade: d[CLADE] }]));
let root = null;
data.forEach((d) => {
  if (d[PARENT] == null) root = nodes.get(d[NODE]);
  else nodes.get(d[PARENT]).children.push(nodes.get(d[NODE]));
});

let nextY = 0;
const assignY = (node, inherited) => {
  node.clades = node.clade ? [...inherited, node.clade] : inherited;
  if (!node.children.length) {
    node.y = nextY++;
    return node.y;
  }
  const ys = node.children.map((child) => assignY(child, node.clades));
  node.y = (ys[0] + ys[ys.length - 1]) / 2;
  return node.y;
};
assignY(root, []);

// One right-angled branch per child: parent -> (parent x, child y) -> child
const branches = [...nodes.values()].flatMap((node) =>
  node.children.map((child) => ({
    clades: child.clades,
    points: [
      [node.x, node.y],
      [node.x, child.y],
      [child.x, child.y],
    ],
  })),
);
const leaves = [...nodes.values()].filter((node) => !node.children.length);

// Highlighted clades, outermost first, each spanning the rows of its leaves
const cladeNames = [...new Set(data.map((d) => d[CLADE]).filter((c) => c != null))];
const cladeBands = cladeNames.map((name, i) => {
  const members = leaves.filter((leaf) => leaf.clades.includes(name));
  return {
    from: Math.min(...members.map((m) => m.y)) - 0.5,
    to: Math.max(...members.map((m) => m.y)) + 0.5,
    label: members.length < leaves.length / 2 && i > 0 ? members.map((m) => m.name).join(" / ") : name,
    opacity: 0.06 + 0.08 * i,
  };
});

// Muted semantic anchor (theme-adaptive; not exposed by the harness tokens)
const MUTED = t.theme === "dark" ? "#A8A79F" : "#6B6A63";
const colorOf = (clades) => (clades.length ? t.palette[0] : MUTED);

const branchSeries = branches.map((branch) => ({
  type: "line",
  data: branch.points,
  color: colorOf(branch.clades),
  lineWidth: branch.clades.length > 1 ? 3.5 : 2.5,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
}));

const leafSeries = {
  type: "scatter",
  name: "Species",
  data: leaves.map((leaf) => ({
    x: leaf.x,
    y: leaf.y,
    name: leaf.name,
    color: colorOf(leaf.clades),
    marker: { radius: leaf.clades.length > 1 ? 6.5 : 5 },
  })),
  marker: { radius: 5, symbol: "circle", lineColor: t.pageBg, lineWidth: 1 },
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    align: "left",
    x: 10,
    crop: false,
    overflow: "allow",
    style: { color: t.ink, fontSize: "14px", fontWeight: "500", textOutline: "none" },
  },
  tooltip: {
    pointFormat: "<b>{point.name}</b><br/>Distance from root: {point.x}",
  },
  showInLegend: false,
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacingRight: 30,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "tree-phylogenetic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Brand green marks the great-ape clade (${cladeNames[0]}); muted grey marks the other primates`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: 0,
    max: Math.max(...leaves.map((leaf) => leaf.x)) * 1.25,
    title: {
      text: "Evolutionary distance (substitutions per site)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: -0.8,
    max: nextY - 0.2,
    startOnTick: false,
    endOnTick: false,
    title: null,
    labels: { enabled: false },
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    // In-plot clade callouts (core plotBands), nested outermost first
    plotBands: cladeBands.map((band) => ({
      from: band.from,
      to: band.to,
      color: Highcharts.color(t.palette[0]).setOpacity(band.opacity).get(),
      label: {
        text: band.label,
        align: "left",
        x: 8,
        verticalAlign: "top",
        y: 16,
        style: { color: t.palette[0], fontSize: "14px", fontWeight: "600" },
      },
    })),
  },
  legend: { enabled: false },
  tooltip: { enabled: true },
  plotOptions: { series: { animation: false } },
  series: [...branchSeries, leafSeries],
});
