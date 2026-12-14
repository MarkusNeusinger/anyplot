// anyplot.ai
// ternary-density: Ternary Density Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants: the geometry of an equilateral ternary triangle
// Vertices: A (top), B (bottom-left), C (bottom-right)
const H = Math.sqrt(3) / 2;
function baryToCart(a, b, c) {
  return [0.5 * a + c, a * H];
}
function cartToBary(x, y) {
  const a = y / H;
  const c = x - 0.5 * a;
  return [a, 1 - a - c, c];
}

// Columns: set these to your data's column names
const SAND = "Sand"; // role: component_a
const SILT = "Silt"; // role: component_b
const CLAY = "Clay"; // role: component_c
const SOIL_CLASS = "Soil class"; // role: extra

// Data: replace this block with your own records, one object per row (percent of each component)
const data = (() => {
  // Small fixed-seed PRNG (LCG) + Box-Muller gaussian
  let s = 42;
  const rng = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rng(), 1e-12))) * Math.cos(2 * Math.PI * rng());
  // Soil texture: three sample clusters, centres as fractions of 1
  const clusters = [
    { name: "Sandy loam", a: 0.62, b: 0.3, c: 0.08, n: 300, sigma: 0.055 },
    { name: "Silty clay loam", a: 0.12, b: 0.55, c: 0.33, n: 250, sigma: 0.045 },
    { name: "Clay-rich", a: 0.2, b: 0.15, c: 0.65, n: 150, sigma: 0.05 },
  ];
  const rows = [];
  clusters.forEach((cl) => {
    const [cx, cy] = baryToCart(cl.a, cl.b, cl.c);
    for (let i = 0; i < cl.n; i++) {
      const [a, b, c] = cartToBary(cx + gaussian() * cl.sigma, cy + gaussian() * cl.sigma).map((v) => Math.max(v, 0));
      const total = a + b + c;
      rows.push({
        [SAND]: (100 * a) / total,
        [SILT]: (100 * b) / total,
        [CLAY]: (100 * c) / total,
        [SOIL_CLASS]: cl.name,
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const TITLE = "Soil Texture Composition · ternary-density · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length)));

// Samples as Cartesian points, grouped; each row is rescaled to its own total
const groupNames = [...new Set(data.map((d) => d[SOIL_CLASS] ?? ""))];
const samplesByGroup = groupNames.map((g) =>
  data
    .filter((d) => (d[SOIL_CLASS] ?? "") === g)
    .map((d) => {
      const total = d[SAND] + d[SILT] + d[CLAY];
      return baryToCart(d[SAND] / total, d[SILT] / total, d[CLAY] / total);
    }),
);

// Kernel density estimate on a fine grid, clipped to the triangle.
// Each group's field is normalized to its own peak before combining (max across
// groups), so every mode reads with comparable weight whatever its sample count.
const nx = 68;
const dx = 1 / nx;
const dy = dx;
const ny = Math.ceil(H / dy);
const bandwidth = 0.05;
const twoH2 = 2 * bandwidth * bandwidth;
const groupPeaks = samplesByGroup.map(() => 0);
const cellRows = [];
for (let iy = 0; iy < ny; iy++) {
  const cy = (iy + 0.5) * dy;
  for (let ix = 0; ix < nx; ix++) {
    const cx = (ix + 0.5) * dx;
    const [a, b, c] = cartToBary(cx, cy);
    if (a < -1e-6 || b < -1e-6 || c < -1e-6) continue;
    const groupDensities = samplesByGroup.map((pts, gi) => {
      let density = 0;
      for (let k = 0; k < pts.length; k++) {
        const ddx = cx - pts[k][0];
        const ddy = cy - pts[k][1];
        density += Math.exp(-(ddx * ddx + ddy * ddy) / twoH2);
      }
      density /= pts.length;
      if (density > groupPeaks[gi]) groupPeaks[gi] = density;
      return density;
    });
    cellRows.push([cx, cy, groupDensities]);
  }
}
const cells = cellRows.map(([cx, cy, groupDensities]) => [
  cx,
  cy,
  Math.max(...groupDensities.map((d, gi) => d / groupPeaks[gi])),
]);
const maxDensity = Math.max(...cells.map((c) => c[2]));

// Ternary grid lines (20% intervals), drawn beneath the density layer
const gridSegments = [];
[0.2, 0.4, 0.6, 0.8].forEach((k) => {
  gridSegments.push([baryToCart(k, 1 - k, 0), baryToCart(k, 0, 1 - k)]); // constant sand
  gridSegments.push([baryToCart(1 - k, k, 0), baryToCart(0, k, 1 - k)]); // constant silt
  gridSegments.push([baryToCart(1 - k, 0, k), baryToCart(0, 1 - k, k)]); // constant clay
});

// Imprint sequential ramp (fields stops: colored cells fill the plot), sampled at 256 even steps
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const seqRamp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: TITLE,
    left: "center",
    top: 34,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 600 },
  },
  // width : height = x span : y span, so the triangle stays equilateral
  grid: { left: 100, top: 190, width: 940, height: 886 },
  xAxis: { type: "value", min: -0.0545, max: 1.0545, show: false },
  yAxis: { type: "value", min: -0.09, max: 0.956, show: false },
  visualMap: {
    type: "continuous",
    seriesIndex: 1,
    dimension: 2,
    min: 0,
    max: maxDensity,
    calculable: false,
    orient: "vertical",
    right: 24,
    top: "middle",
    itemWidth: 20,
    itemHeight: 280,
    text: ["High", "Low"],
    textGap: 14,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: seqRamp },
  },
  series: [
    {
      // Ternary grid lines, semi-transparent, beneath the density fill
      type: "custom",
      data: gridSegments.map(() => 0),
      renderItem: (params, api) => {
        const seg = gridSegments[params.dataIndex];
        return {
          type: "polyline",
          shape: { points: [api.coord(seg[0]), api.coord(seg[1])] },
          style: { stroke: t.grid, lineWidth: 1.5 },
        };
      },
      silent: true,
      z: 1,
    },
    {
      // KDE density heatmap over the compositional simplex
      type: "custom",
      data: cells,
      renderItem: (params, api) => {
        const pt = api.coord([api.value(0), api.value(1)]);
        const size = api.size([dx, dy]);
        const norm = api.value(2) / maxDensity;
        // Integer edges: neighbouring translucent cells neither overlap nor leave seams
        const x0 = Math.round(pt[0] - size[0] / 2);
        const y0 = Math.round(pt[1] - size[1] / 2);
        const x1 = Math.round(pt[0] + size[0] / 2);
        const y1 = Math.round(pt[1] + size[1] / 2);
        return {
          type: "rect",
          shape: { x: x0, y: y0, width: x1 - x0, height: y1 - y0 },
          // Keep the density inside the triangle's edges
          clipPath: {
            type: "polygon",
            shape: { points: [baryToCart(1, 0, 0), baryToCart(0, 1, 0), baryToCart(0, 0, 1)].map((p) => api.coord(p)) },
          },
          style: { fill: api.visual("color"), opacity: 0.06 + 0.88 * Math.pow(norm, 1.3) },
        };
      },
      silent: true,
      z: 2,
    },
    {
      // Triangle border
      type: "custom",
      data: [0],
      renderItem: (params, api) => ({
        type: "polygon",
        shape: {
          points: [baryToCart(1, 0, 0), baryToCart(0, 1, 0), baryToCart(0, 0, 1)].map((p) => api.coord(p)),
        },
        style: { fill: "none", stroke: t.inkSoft, lineWidth: 2.5 },
      }),
      silent: true,
      z: 3,
    },
    {
      // Vertex labels, named after the component columns
      type: "custom",
      data: [baryToCart(1, 0, 0), baryToCart(0, 1, 0), baryToCart(0, 0, 1)],
      renderItem: (params, api) => {
        const idx = params.dataIndex;
        const labels = [SAND, SILT, CLAY];
        const offsets = [
          [0, -34],
          [-46, 26],
          [46, 26],
        ];
        const aligns = ["center", "right", "left"];
        const pt = api.coord([api.value(0), api.value(1)]);
        return {
          type: "text",
          style: {
            text: labels[idx],
            x: pt[0] + offsets[idx][0],
            y: pt[1] + offsets[idx][1],
            fill: t.ink,
            fontSize: 24,
            fontWeight: "bold",
            align: aligns[idx],
            verticalAlign: "middle",
          },
        };
      },
      silent: true,
      z: 4,
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
