// anyplot.ai
// column-stratigraphic: Stratigraphic Column with Lithology Patterns
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const INK = t.ink;
const INK_SOFT = t.inkSoft;

// Constants
const UNCONFORMITY_DEPTH = 220; // angular unconformity (Jurassic over Triassic), in metres

// Columns: set these to your data's column names
const TOP = "Top (m)"; // role: top
const BOTTOM = "Bottom (m)"; // role: bottom
const LITHOLOGY = "Lithology"; // role: lithology
const FORMATION = "Formation"; // role: formation
const AGE = "Age"; // role: age

// Data: synthetic borehole BH-01, surface downward (depth increases down)
const data = [
  { [TOP]: 0, [BOTTOM]: 42, [LITHOLOGY]: "Sandstone", [FORMATION]: "Dune Sandstone", [AGE]: "Neogene" },
  { [TOP]: 42, [BOTTOM]: 106, [LITHOLOGY]: "Shale", [FORMATION]: "Larkspur Shale", [AGE]: "Paleogene" },
  { [TOP]: 106, [BOTTOM]: 156, [LITHOLOGY]: "Limestone", [FORMATION]: "Hawk Ridge Limestone", [AGE]: "Cretaceous" },
  { [TOP]: 156, [BOTTOM]: 192, [LITHOLOGY]: "Siltstone", [FORMATION]: "Amber Mesa Siltstone", [AGE]: "Cretaceous" },
  { [TOP]: 192, [BOTTOM]: 220, [LITHOLOGY]: "Conglomerate", [FORMATION]: "Ironcliff Conglomerate", [AGE]: "Jurassic" },
  { [TOP]: 220, [BOTTOM]: 278, [LITHOLOGY]: "Limestone", [FORMATION]: "Heron Hill Limestone", [AGE]: "Triassic" },
  { [TOP]: 278, [BOTTOM]: 324, [LITHOLOGY]: "Sandstone", [FORMATION]: "Echo Sandstone", [AGE]: "Permian" },
  { [TOP]: 324, [BOTTOM]: 378, [LITHOLOGY]: "Shale", [FORMATION]: "Slate Creek Shale", [AGE]: "Permian" },
  { [TOP]: 378, [BOTTOM]: 418, [LITHOLOGY]: "Siltstone", [FORMATION]: "Foundation Siltstone", [AGE]: "Carboniferous" },
];

// Plot: reads only data and the constants above
// --- Lithology types (FGDC-style fill patterns) -----------------------------
// Lithologies take Imprint positions in order of appearance (the first, sandstone, is #009E73).
const KIND_BY_NAME = { Sandstone: "dots", Shale: "hlines", Limestone: "brick", Siltstone: "dashes", Conglomerate: "pebbles" };
const KINDS = ["dots", "hlines", "brick", "dashes", "pebbles"];
const LITHOS = [...new Set(data.map((d) => d[LITHOLOGY]))].map((name, i) => ({
  key: name,
  label: name,
  color: t.palette[i % t.palette.length],
  kind: KIND_BY_NAME[name] ?? KINDS[i % KINDS.length],
}));

const layers = data.map((d) => ({
  formation: d[FORMATION],
  litho: d[LITHOLOGY],
  thickness: d[BOTTOM] - d[TOP],
  age: d[AGE],
}));

// Angular unconformity sits at the bottom of the layer that ends at that depth.
const UNCONFORMITY_BELOW = data.findIndex((d) => d[BOTTOM] === UNCONFORMITY_DEPTH);

const totalDepth = Math.max(...data.map((d) => d[BOTTOM]));

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);
const ctx2d = canvas.getContext("2d");

// --- Lithology fill patterns (canvas tiles -> CanvasPattern) ----------------
const hexA = (hex, a) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};

const makePattern = (color, kind) => {
  const s = 24;
  const tile = document.createElement("canvas");
  tile.width = s;
  tile.height = s;
  const c = tile.getContext("2d");
  c.fillStyle = hexA(color, 0.2); // faint colour wash so the block reads as colour + texture
  c.fillRect(0, 0, s, s);
  c.strokeStyle = color;
  c.fillStyle = color;
  c.lineWidth = 1.6;
  c.lineCap = "round";

  if (kind === "dots") {
    // sandstone — stipple dots
    [[6, 6], [18, 7], [12, 13], [5, 19], [19, 19]].forEach(([x, y]) => {
      c.beginPath();
      c.arc(x, y, 1.8, 0, Math.PI * 2);
      c.fill();
    });
  } else if (kind === "hlines") {
    // shale — horizontal dashes
    [5, 12, 19].forEach((y) => {
      c.beginPath();
      c.moveTo(0, y);
      c.lineTo(s, y);
      c.stroke();
    });
  } else if (kind === "brick") {
    // limestone — offset brick courses
    for (let y = 0; y <= s; y += 8) {
      c.beginPath();
      c.moveTo(0, y);
      c.lineTo(s, y);
      c.stroke();
    }
    let row = 0;
    for (let y = 0; y < s; y += 8) {
      const xs = row % 2 === 0 ? [0, 12, 24] : [6, 18];
      xs.forEach((x) => {
        c.beginPath();
        c.moveTo(x, y);
        c.lineTo(x, y + 8);
        c.stroke();
      });
      row += 1;
    }
  } else if (kind === "dashes") {
    // siltstone — short random dashes
    [[3, 5, 9, 6], [14, 8, 21, 9], [5, 15, 11, 17], [16, 17, 22, 18], [8, 20, 14, 22]].forEach(
      ([x1, y1, x2, y2]) => {
        c.beginPath();
        c.moveTo(x1, y1);
        c.lineTo(x2, y2);
        c.stroke();
      }
    );
  } else if (kind === "pebbles") {
    // conglomerate — outlined pebbles
    c.lineWidth = 1.4;
    [[7, 7, 4], [17, 9, 3], [12, 17, 4.5], [21, 19, 2.4], [3, 19, 2.6]].forEach(([x, y, r]) => {
      c.beginPath();
      c.arc(x, y, r, 0, Math.PI * 2);
      c.stroke();
    });
  }
  return ctx2d.createPattern(tile, "repeat");
};

const patterns = {};
LITHOS.forEach((l) => {
  patterns[l.key] = makePattern(l.color, l.kind);
});

// --- Datasets: one stacked segment per layer (thickness on a reversed depth axis)
const datasets = layers.map((l) => ({
  label: l.formation,
  data: [l.thickness],
  backgroundColor: patterns[l.litho],
  borderColor: INK,
  borderWidth: 1.6,
  borderSkipped: false,
  categoryPercentage: 0.92,
  barPercentage: 0.65,
}));

// --- Plugin: formation / age / thickness labels, unconformity --------------
const annotate = {
  id: "strataLabels",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const first = chart.getDatasetMeta(0).data[0];
    if (!first) return;
    const colX = first.x;
    const halfW = first.width / 2;
    const leftEdge = colX - halfW;
    const rightEdge = colX + halfW;

    ctx.save();
    ctx.textBaseline = "middle";

    layers.forEach((layer, i) => {
      const bar = chart.getDatasetMeta(i).data[0];
      if (!bar) return;
      const top = Math.min(bar.y, bar.base);
      const bot = Math.max(bar.y, bar.base);
      const cy = (top + bot) / 2;

      // Age label — left of the column
      ctx.fillStyle = INK_SOFT;
      ctx.textAlign = "right";
      ctx.font = "500 15px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillText(layer.age, leftEdge - 18, cy);

      // Formation name + thickness — right of the column
      ctx.textAlign = "left";
      ctx.fillStyle = INK;
      ctx.font = "600 16px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillText(layer.formation, rightEdge + 18, cy - 9);
      ctx.fillStyle = INK_SOFT;
      ctx.font = "400 13px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillText(`${layer.thickness} m`, rightEdge + 18, cy + 11);
    });

    // Angular unconformity — wavy boundary line drawn over the straight border
    const uncBar = UNCONFORMITY_BELOW >= 0 ? chart.getDatasetMeta(UNCONFORMITY_BELOW).data[0] : null;
    if (uncBar) {
      const yU = Math.max(uncBar.y, uncBar.base);
      ctx.strokeStyle = INK;
      ctx.lineWidth = 3;
      ctx.beginPath();
      const amp = 4;
      const period = 26;
      for (let x = leftEdge; x <= rightEdge; x += 2) {
        const y = yU + amp * Math.sin(((x - leftEdge) / period) * Math.PI * 2);
        x === leftEdge ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.fillStyle = INK_SOFT;
      ctx.textAlign = "left";
      ctx.font = "italic 13px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillText("~ angular unconformity", rightEdge + 18, yU);
    }
    ctx.restore();
  },
};

// --- Chart ------------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: { labels: ["BH-01 · Onshore Basin"], datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 6, right: 24, bottom: 6, left: 12 } },
    plugins: {
      title: {
        display: true,
        text: "column-stratigraphic · javascript · chartjs · anyplot.ai",
        color: INK,
        font: { size: 22, weight: "600" },
        padding: { bottom: 14 },
      },
      legend: {
        position: "top",
        onClick: () => {},
        labels: {
          color: INK,
          font: { size: 15 },
          boxWidth: 26,
          boxHeight: 15,
          padding: 20,
          generateLabels: () =>
            LITHOS.map((l) => ({
              text: l.label,
              fillStyle: patterns[l.key],
              fontColor: INK,
              strokeStyle: INK,
              lineWidth: 1.4,
            })),
        },
      },
      tooltip: {
        callbacks: {
          title: (items) => layers[items[0].datasetIndex].formation,
          label: (item) => {
            const d = data[item.datasetIndex];
            return [`${d[LITHOLOGY]} · ${d[AGE]}`, `${d[TOP]}–${d[BOTTOM]} m (${d[BOTTOM] - d[TOP]} m thick)`];
          },
        },
      },
    },
    scales: {
      x: {
        stacked: true,
        grid: { display: false },
        ticks: { color: INK_SOFT, font: { size: 15 } },
      },
      y: {
        stacked: true,
        reverse: true,
        min: 0,
        max: totalDepth,
        title: { display: true, text: "Depth below surface (m)", color: INK, font: { size: 16 } },
        ticks: { color: INK_SOFT, font: { size: 14 }, stepSize: 50 },
        // No gridlines: they would cross the age, name and thickness labels.
        grid: { drawOnChartArea: false, drawTicks: true, tickColor: INK, tickLength: 8, tickWidth: 1.5 },
        border: { display: true, color: INK, width: 2 },
      },
    },
  },
  plugins: [annotate],
});
