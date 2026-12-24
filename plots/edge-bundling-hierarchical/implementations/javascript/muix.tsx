// anyplot.ai
// edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const BUNDLING = 0.85; // 0 = straight lines, 1 = full bundling along the hierarchy
const GROUP_RADIUS = 0.5; // where a group's control point sits between the center and its leaves
const GROUP_GAP = 1.6; // empty leaf slots between two groups on the circle
const SAMPLES = 10; // points per B-spline segment

// Uniform cubic B-spline through control points pulled toward the straight chord by `beta`
const bundledCurve = (pts: number[][], beta: number) => {
  const n = pts.length;
  const [a, b] = [pts[0], pts[n - 1]];
  const ctrl = pts.map(([x, y], i) => [
    beta * x + (1 - beta) * (a[0] + ((b[0] - a[0]) * i) / (n - 1)),
    beta * y + (1 - beta) * (a[1] + ((b[1] - a[1]) * i) / (n - 1)),
  ]);
  const q = [ctrl[0], ctrl[0], ...ctrl, ctrl[n - 1], ctrl[n - 1]];
  const out: number[][] = [];
  for (let k = 0; k + 3 < q.length; k++) {
    for (let s = k === 0 ? 0 : 1; s <= SAMPLES; s++) {
      const u = s / SAMPLES;
      const w = [(1 - u) ** 3, 3 * u ** 3 - 6 * u ** 2 + 4, -3 * u ** 3 + 3 * u ** 2 + 3 * u + 1, u ** 3];
      out.push([0, 1].map((c) => w.reduce((sum, wi, j) => sum + wi * q[k + j][c], 0) / 6));
    }
  }
  return out;
};

// Columns: set these to your data's column names
const CONSUMER = "Consumer"; // role: source
const CONSUMER_GROUP = "Consumer group"; // role: source_group
const FOOD = "Food"; // role: target
const FOOD_GROUP = "Food group"; // role: target_group
const IMPORTANCE = "Diet importance (1–5)"; // role: weight

// Data: replace this block with your own records, one object per row
const data = (() => {
  const groupOf: Record<string, string> = {};
  const species = {
    Plants: ["nettle", "oak", "beech", "hazel", "bramble", "rowan", "meadow grass", "clover"],
    Insects: ["aphid", "caterpillar", "leaf beetle", "ground beetle", "ant", "moth", "grasshopper", "dragonfly", "mosquito"],
    Amphibians: ["common frog", "common toad", "smooth newt", "fire salamander", "tree frog"],
    Reptiles: ["sand lizard", "slow worm", "wall lizard", "grass snake", "adder"],
    Birds: ["blue tit", "great tit", "robin", "wren", "song thrush", "jay", "woodpigeon", "tawny owl", "sparrowhawk", "buzzard"],
    Mammals: ["bank vole", "wood mouse", "red squirrel", "hedgehog", "common shrew", "roe deer", "red fox", "badger", "weasel", "pipistrelle"],
  };
  Object.entries(species).forEach(([g, names]) => names.forEach((n) => (groupOf[n] = g)));
  // Each consumer's food, main item first; importance falls with the rank in the diet
  const diets: Record<string, string[]> = {
    aphid: ["nettle", "rowan", "bramble", "oak"],
    caterpillar: ["oak", "beech", "nettle", "bramble", "hazel"],
    "leaf beetle": ["clover", "nettle", "beech"],
    "ground beetle": ["aphid", "caterpillar", "ant"],
    ant: ["aphid", "caterpillar", "leaf beetle"],
    moth: ["bramble", "clover", "rowan"],
    grasshopper: ["meadow grass", "clover"],
    dragonfly: ["mosquito", "moth", "aphid"],
    "common frog": ["mosquito", "moth", "ground beetle", "caterpillar", "grasshopper"],
    "common toad": ["ant", "ground beetle", "caterpillar", "leaf beetle"],
    "smooth newt": ["mosquito", "aphid", "common frog"],
    "fire salamander": ["ground beetle", "caterpillar", "moth"],
    "tree frog": ["mosquito", "moth", "grasshopper", "aphid"],
    "sand lizard": ["grasshopper", "ground beetle", "ant", "caterpillar"],
    "slow worm": ["caterpillar", "ground beetle"],
    "wall lizard": ["ant", "grasshopper", "moth", "aphid"],
    "grass snake": ["common frog", "common toad", "smooth newt", "tree frog"],
    adder: ["bank vole", "wood mouse", "common shrew", "sand lizard", "common frog"],
    "blue tit": ["caterpillar", "aphid", "beech", "hazel"],
    "great tit": ["caterpillar", "leaf beetle", "beech", "hazel"],
    robin: ["ground beetle", "caterpillar", "bramble", "rowan"],
    wren: ["aphid", "ant", "moth", "leaf beetle"],
    "song thrush": ["rowan", "bramble", "ground beetle", "caterpillar"],
    jay: ["oak", "beech", "hazel", "caterpillar", "blue tit"],
    woodpigeon: ["oak", "beech", "clover", "meadow grass"],
    "tawny owl": ["bank vole", "wood mouse", "common shrew", "robin", "common frog", "ground beetle"],
    sparrowhawk: ["blue tit", "great tit", "robin", "wren", "song thrush", "woodpigeon"],
    buzzard: ["bank vole", "wood mouse", "adder", "slow worm", "grass snake", "common toad"],
    "bank vole": ["meadow grass", "clover", "hazel", "bramble", "beech"],
    "wood mouse": ["oak", "beech", "hazel", "bramble", "ground beetle", "caterpillar"],
    "red squirrel": ["hazel", "beech", "oak", "rowan"],
    hedgehog: ["ground beetle", "caterpillar", "leaf beetle", "slow worm", "common frog"],
    "common shrew": ["ground beetle", "caterpillar", "ant", "grasshopper"],
    "roe deer": ["bramble", "oak", "hazel", "meadow grass", "clover"],
    "red fox": ["bank vole", "wood mouse", "woodpigeon", "bramble", "grasshopper"],
    badger: ["ground beetle", "oak", "bramble", "wood mouse", "hedgehog", "common toad"],
    weasel: ["bank vole", "wood mouse", "common shrew", "wren"],
    pipistrelle: ["mosquito", "moth"],
  };
  return Object.entries(diets).flatMap(([eater, foods]) =>
    foods.map((food, rank) => ({
      [CONSUMER]: eater,
      [CONSUMER_GROUP]: groupOf[eater],
      [FOOD]: food,
      [FOOD_GROUP]: groupOf[food],
      [IMPORTANCE]: Math.max(1, 5 - rank),
    })),
  );
})();

// Plot: reads only data and the constants above
const links = data.filter((d) => d[CONSUMER] != null && d[FOOD] != null);
const leafGroup = new Map<string, string>();
links.forEach((d) => {
  if (!leafGroup.has(d[FOOD])) leafGroup.set(d[FOOD], d[FOOD_GROUP]);
  if (!leafGroup.has(d[CONSUMER])) leafGroup.set(d[CONSUMER], d[CONSUMER_GROUP]);
});
const groups = [...new Set(leafGroup.values())];
const color = new Map(groups.map((g, i) => [g, t.palette[i]]));

// Leaves of one group side by side, a gap before the next group, clockwise from the top
const slots = new Map<string, number>();
const groupSpan = new Map<string, number[]>();
let slot = 0;
groups.forEach((g) => {
  const members = [...leafGroup].filter(([, lg]) => lg === g).map(([leaf]) => leaf);
  groupSpan.set(g, [slot, slot + members.length - 1]);
  members.forEach((leaf) => slots.set(leaf, slot++));
  slot += GROUP_GAP;
});
const angleAt = (s: number) => Math.PI / 2 - (2 * Math.PI * s) / slot;
const polar = (r: number, a: number) => [r * Math.cos(a), r * Math.sin(a)];
const groupAngle = new Map(groups.map((g) => [g, angleAt((groupSpan.get(g)[0] + groupSpan.get(g)[1]) / 2)]));

// Path leaf → group → center → group → leaf (a link inside one group skips the center)
const weights = links.map((d) => d[IMPORTANCE]).filter((w) => w != null);
const [wMin, wMax] = [Math.min(...weights), Math.max(...weights)];
const widthOf = (w: number | null) => (w == null || wMax === wMin ? 1.6 : 0.7 + (2.8 * (w - wMin)) / (wMax - wMin));
const curves = links.map((d, i) => {
  const [gs, gt] = [leafGroup.get(d[CONSUMER]), leafGroup.get(d[FOOD])];
  const start = polar(1, angleAt(slots.get(d[CONSUMER])));
  const end = polar(1, angleAt(slots.get(d[FOOD])));
  const route =
    gs === gt
      ? [start, polar(GROUP_RADIUS, groupAngle.get(gs)), end]
      : [start, polar(GROUP_RADIUS, groupAngle.get(gs)), [0, 0], polar(GROUP_RADIUS, groupAngle.get(gt)), end];
  return { id: `link-${i}`, pts: bundledCurve(route, BUNDLING), color: color.get(gs), width: widthOf(d[IMPORTANCE]) };
});
const arcs = groups.map((g) => {
  const [s0, s1] = groupSpan.get(g);
  const steps = Math.max(2, Math.ceil((s1 - s0 + 0.8) * 6));
  const pts = Array.from({ length: steps + 1 }, (_, k) => polar(1.035, angleAt(s0 - 0.4 + ((s1 - s0 + 0.8) * k) / steps)));
  return { id: `arc-${g}`, pts, color: color.get(g), width: 7 };
});
const lineStyle = new Map([...curves, ...arcs].map((c) => [c.id, c]));

// Room for the longest leaf name outside the circle
const longest = Math.max(...[...slots.keys()].map((l) => String(l).length));
const EXTENT = 1.12 + longest * 0.022;
const TITLE = "Forest Food Web · edge-bundling-hierarchical · javascript · muix · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / TITLE.length));
const chartHeight = SIZE.height - 150;
const side = chartHeight - 20;

const xAxis = [
  { id: "base", min: -EXTENT, max: EXTENT, position: "none" as const },
  ...[...curves, ...arcs].map((c) => ({
    id: c.id,
    data: c.pts.map((p) => p[0]),
    min: -EXTENT,
    max: EXTENT,
    position: "none" as const,
  })),
];
const series = [
  ...[...curves, ...arcs].map((c) => ({
    type: "line" as const,
    id: c.id,
    xAxisId: c.id,
    data: c.pts.map((p) => p[1]),
    color: c.color,
    curve: "linear" as const,
    showMark: false,
  })),
  ...groups.map((g) => ({
    type: "scatter" as const,
    id: `leaves-${g}`,
    label: g,
    xAxisId: "base",
    color: color.get(g),
    markerSize: 4,
    data: [...slots]
      .filter(([leaf]) => leafGroup.get(leaf) === g)
      .map(([leaf, s]) => {
        const [x, y] = polar(1, angleAt(s));
        return { x, y, id: leaf };
      }),
  })),
];

// Leaf names outside the circle, rotated along the radius (left half flipped to read left to right)
function LeafLabels() {
  const xs = useXScale("base");
  const ys = useYScale();
  return (
    <g>
      {[...slots].map(([leaf, s]) => {
        const a = angleAt(s);
        const [x, y] = polar(1.075, a);
        const flip = Math.cos(a) < -1e-9;
        const deg = (-a * 180) / Math.PI + (flip ? 180 : 0);
        return (
          <text
            key={leaf}
            transform={`translate(${xs(x)},${ys(y)}) rotate(${deg})`}
            textAnchor={flip ? "end" : "start"}
            dominantBaseline="central"
            fontSize={14}
            fill={t.ink}
          >
            {leaf}
          </text>
        );
      })}
    </g>
  );
}

export default function Chart() {
  return (
    <Box sx={{ width: SIZE.width, height: SIZE.height, pt: 2 }}>
      <Typography align="center" sx={{ fontSize: titleSize, fontWeight: 600, color: t.ink }}>
        {TITLE}
      </Typography>
      <Typography align="center" sx={{ fontSize: 16, color: t.inkSoft, mt: 0.5 }}>
        Each curve runs from a {CONSUMER.toLowerCase()} to its {FOOD.toLowerCase()}, colored by the {CONSUMER_GROUP.toLowerCase()};
        width shows {IMPORTANCE.toLowerCase()}
      </Typography>
      <ChartsDataProvider
        width={SIZE.width}
        height={chartHeight}
        margin={{ top: 10, bottom: 10, left: (SIZE.width - side) / 2, right: (SIZE.width - side) / 2 }}
        series={series}
        xAxis={xAxis}
        yAxis={[{ id: "y", min: -EXTENT, max: EXTENT, position: "none" }]}
        skipAnimation
      >
        <ChartsWrapper legendPosition={{ vertical: "bottom", horizontal: "center" }} legendDirection="horizontal">
          <ChartsSurface>
            <LinePlot
              skipAnimation
              slotProps={{
                line: ({ seriesId }) => {
                  const c = lineStyle.get(String(seriesId));
                  const isArc = String(seriesId).startsWith("arc-");
                  return { strokeWidth: c?.width ?? 1, strokeOpacity: isArc ? 1 : 0.42, strokeLinecap: isArc ? "butt" : "round" };
                },
              }}
            />
            <ScatterPlot />
            <LeafLabels />
          </ChartsSurface>
          <ChartsLegend sx={{ fontSize: 16, mt: 1 }} />
        </ChartsWrapper>
      </ChartsDataProvider>
    </Box>
  );
}
