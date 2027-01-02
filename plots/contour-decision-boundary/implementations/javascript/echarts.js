// anyplot.ai
// contour-decision-boundary: Decision Boundary Classifier Visualization
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const K = 9; // neighbors that vote in the k-NN classifier
const MESH_X = 800; // mesh columns for the decision surface (cells about 4 px wide)
const MESH_Y = 400; // mesh rows for the decision surface

// Columns: set these to your data's column names
const LENGTH = "Petal Length (cm)"; // role: X1
const WIDTH = "Petal Width (cm)"; // role: X2
const CULTIVAR = "Cultivar"; // role: y

// Data: replace this block with your own records, one object per row
// (class labels as strings, features as numbers)
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const gaussian = (mean, std) => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const classSpecs = [
  { name: "Silvane", n: 50, lengthMean: 1.5, lengthStd: 0.18, widthMean: 0.25, widthStd: 0.09 },
  { name: "Marveth", n: 50, lengthMean: 4.3, lengthStd: 0.5, widthMean: 1.3, widthStd: 0.2 },
  { name: "Orlenne", n: 50, lengthMean: 5.6, lengthStd: 0.55, widthMean: 2.0, widthStd: 0.27 },
];
const data = classSpecs.flatMap((spec) =>
  Array.from({ length: spec.n }, () => ({
    [LENGTH]: Math.max(0.1, gaussian(spec.lengthMean, spec.lengthStd)),
    [WIDTH]: Math.max(0.05, gaussian(spec.widthMean, spec.widthStd)),
    [CULTIVAR]: spec.name,
  })),
);

// Plot: reads only data and the constants above
const classes = [...new Set(data.map((d) => d[CULTIVAR]))];
const classColors = classes.map((_, i) => t.palette[i % t.palette.length]);
const labels = data.map((d) => classes.indexOf(d[CULTIVAR]));

const blend = (hex, bgHex, weight) => {
  const c1 = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const c2 = [1, 3, 5].map((i) => parseInt(bgHex.slice(i, i + 2), 16));
  const [r, g, b] = c1.map((v, i) => Math.round(v * weight + c2[i] * (1 - weight)));
  return [r, g, b];
};

// k-nearest-neighbors classifier trained on every row of data; excludeIdx
// supports leave-one-out evaluation so a training point never votes for itself
const knnPredict = (px, py, excludeIdx) => {
  // keep only the K nearest rows, sorted by distance (cheap on a 320k-cell mesh)
  const neighbors = [];
  for (let i = 0; i < data.length; i++) {
    if (i === excludeIdx) continue;
    const dx = data[i][LENGTH] - px;
    const dy = data[i][WIDTH] - py;
    const dist = dx * dx + dy * dy;
    if (neighbors.length === K && dist >= neighbors[K - 1].d) continue;
    let pos = neighbors.length === K ? K - 1 : neighbors.length;
    neighbors[pos] = { d: dist, label: labels[i] };
    while (pos > 0 && neighbors[pos - 1].d > neighbors[pos].d) {
      [neighbors[pos - 1], neighbors[pos]] = [neighbors[pos], neighbors[pos - 1]];
      pos--;
    }
  }
  const votes = new Map();
  let bestLabel = neighbors[0].label;
  let bestVotes = -1;
  for (let i = 0; i < Math.min(K, neighbors.length); i++) {
    const label = neighbors[i].label;
    const count = (votes.get(label) || 0) + 1;
    votes.set(label, count);
    if (count > bestVotes) {
      bestVotes = count;
      bestLabel = label;
    }
  }
  return bestLabel;
};

// Decision surface: dense mesh classified by the trained model
const lengths = data.map((d) => d[LENGTH]);
const widths = data.map((d) => d[WIDTH]);
const xMin = Math.floor((Math.min(...lengths) - 0.6) * 2) / 2;
const xMax = Math.ceil((Math.max(...lengths) + 0.6) * 2) / 2;
const yMin = Math.max(0, Math.floor((Math.min(...widths) - 0.35) * 2) / 2);
const yMax = Math.ceil((Math.max(...widths) + 0.35) * 2) / 2;
const cellW = (xMax - xMin) / MESH_X;
const cellH = (yMax - yMin) / MESH_Y;

// Pre-blended flat colors (not canvas alpha) so the regions stay quiet tints
// of the class colors; the mesh is painted into one off-screen raster.
const regionColors = classColors.map((c) => blend(c, t.pageBg, 0.32));
const meshCanvas = document.createElement("canvas");
meshCanvas.width = MESH_X;
meshCanvas.height = MESH_Y;
const meshCtx = meshCanvas.getContext("2d");
const meshImage = meshCtx.createImageData(MESH_X, MESH_Y);
for (let ix = 0; ix < MESH_X; ix++) {
  const mx = xMin + (ix + 0.5) * cellW;
  for (let iy = 0; iy < MESH_Y; iy++) {
    const my = yMin + (iy + 0.5) * cellH;
    const [r, g, b] = regionColors[knnPredict(mx, my, -1)];
    const o = ((MESH_Y - 1 - iy) * MESH_X + ix) * 4; // row 0 is the top (yMax)
    meshImage.data.set([r, g, b, 255], o);
  }
}
meshCtx.putImageData(meshImage, 0, 0);

// Training points split per class, plus leave-one-out errors
const pointsByClass = classes.map(() => []);
const misclassified = [];
data.forEach((d, idx) => {
  const point = [d[LENGTH], d[WIDTH]];
  pointsByClass[labels[idx]].push({ value: point, cultivar: d[CULTIVAR] });
  if (knnPredict(point[0], point[1], idx) !== labels[idx]) {
    misclassified.push({ value: point, cultivar: d[CULTIVAR], itemStyle: { color: classColors[labels[idx]] } });
  }
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: [...classColors, t.amber],
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink, fontSize: 16 },
    formatter: (p) =>
      `<b>${p.data.cultivar}</b>${p.seriesName === "Misclassified" ? " (misclassified)" : ""}<br/>` +
      `${LENGTH}: ${p.value[0].toFixed(2)}<br/>${WIDTH}: ${p.value[1].toFixed(2)}`,
  },
  title: {
    text: "contour-decision-boundary · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: [...classes, "Misclassified"],
    top: 58,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 110, right: 60, top: 140, bottom: 90 },
  xAxis: {
    type: "value",
    name: LENGTH,
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: xMin,
    max: xMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: WIDTH,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: yMin,
    max: yMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  series: [
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      encode: { x: 0, y: 1 },
      silent: true,
      animation: false,
      z: 1,
      tooltip: { show: false },
      renderItem: (params, api) => {
        const topLeft = api.coord([xMin, yMax]);
        const bottomRight = api.coord([xMax, yMin]);
        return {
          type: "image",
          style: {
            image: meshCanvas,
            x: topLeft[0],
            y: topLeft[1],
            width: bottomRight[0] - topLeft[0],
            height: bottomRight[1] - topLeft[1],
          },
        };
      },
      data: [[xMin, yMax]],
    },
    ...classes.map((name, classIdx) => ({
      name,
      type: "scatter",
      z: 3,
      symbol: "circle",
      symbolSize: 20,
      itemStyle: { color: classColors[classIdx], borderColor: t.pageBg, borderWidth: 1.5 },
      data: pointsByClass[classIdx],
    })),
    {
      name: "Misclassified",
      type: "scatter",
      z: 4,
      symbol: "diamond",
      symbolSize: 26,
      itemStyle: { color: t.pageBg, borderColor: t.amber, borderWidth: 3 },
      data: misclassified,
    },
  ],
});
