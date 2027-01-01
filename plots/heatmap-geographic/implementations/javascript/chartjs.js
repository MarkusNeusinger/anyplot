// anyplot.ai
// heatmap-geographic: Geographic Heatmap for Spatial Density
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-23

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: the map frame (13 km by 7 km around the town centre) and the density layer
const LAT0 = 42.135; // centre latitude, degrees north
const LON0 = -101.9; // centre longitude, degrees east (negative = west)
const WIDTH_KM = 13;
const HEIGHT_KM = 7;
const KM_PER_DEG_LAT = 111.195;
const KM_PER_DEG_LON = KM_PER_DEG_LAT * Math.cos((LAT0 * Math.PI) / 180); // 1 km is equal both ways
const CELL_KM = 0.05; // one scatter point per cell of this size
const BANDWIDTH_KM = 0.3; // smoothing of the kernel density
const OPACITY_GAIN = 2.5; // opacity = gain x relative density, so empty places stay clear
const MIN_OPACITY = 0.01; // cells fainter than this are not drawn
const N_INCIDENTS = 900;
const SPREAD_KM = 0.5; // spread of each hot spot
const RIVER_WIDTH_KM = 0.25;

// Four invented districts; centres in km east / north of the town centre
const HOTSPOTS = [
  { name: "Old Town", x: -4.0, y: 0.8, share: 0.42 },
  { name: "Station Quarter", x: 0.4, y: 1.9, share: 0.24 },
  { name: "Riverside", x: 0.5, y: -1.9, share: 0.2 },
  { name: "University Hill", x: 4.3, y: 0.4, share: 0.14 },
];
const riverY = (kx) => -0.75 + 0.45 * Math.sin(kx * 0.5); // the river's centre line, km north

// Seeded generator (32-bit LCG) and a normal draw from it
const makeLcg = (seed) => () => {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
};
const gaussian = (rand) => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());

// Columns: set these to your data's column names
const DISTRICT = "District"; // role: group
const LAT = "Latitude"; // role: y
const LON = "Longitude"; // role: x
const SEVERITY = "Severity"; // role: weight

// Data: 900 invented incident reports, none in the river, severity 0.6 to 1
const rand = makeLcg(42);
const data = [];
for (const h of HOTSPOTS) {
  const n = Math.round(N_INCIDENTS * h.share);
  for (let k = 0; k < n; ) {
    const kx = h.x + SPREAD_KM * gaussian(rand);
    const ky = h.y + SPREAD_KM * gaussian(rand);
    const outside = Math.abs(kx) > WIDTH_KM / 2 || Math.abs(ky) > HEIGHT_KM / 2;
    if (outside || Math.abs(ky - riverY(kx)) < RIVER_WIDTH_KM / 2) continue;
    data.push({
      [DISTRICT]: h.name,
      [LAT]: LAT0 + ky / KM_PER_DEG_LAT,
      [LON]: LON0 + kx / KM_PER_DEG_LON,
      [SEVERITY]: 0.6 + 0.4 * rand(),
    });
    k++;
  }
}

// Plot: reads only data and the constants above
const valid = data.filter((d) => [d[LAT], d[LON], d[SEVERITY]].every(Number.isFinite));

// Kernel density on a grid of CELL_KM cells, in severity-weighted incidents per km²
const NX = Math.round(WIDTH_KM / CELL_KM);
const NY = Math.round(HEIGHT_KM / CELL_KM);
const reach = Math.ceil((4 * BANDWIDTH_KM) / CELL_KM);
const density = new Float64Array(NX * NY);
for (const d of valid) {
  const px = (d[LON] - LON0) * KM_PER_DEG_LON;
  const py = (d[LAT] - LAT0) * KM_PER_DEG_LAT;
  const ci = Math.floor((px + WIDTH_KM / 2) / CELL_KM);
  const cj = Math.floor((py + HEIGHT_KM / 2) / CELL_KM);
  for (let i = Math.max(0, ci - reach); i <= Math.min(NX - 1, ci + reach); i++) {
    for (let j = Math.max(0, cj - reach); j <= Math.min(NY - 1, cj + reach); j++) {
      const dx = (i + 0.5) * CELL_KM - WIDTH_KM / 2 - px;
      const dy = (j + 0.5) * CELL_KM - HEIGHT_KM / 2 - py;
      density[i * NY + j] += (d[SEVERITY] * Math.exp(-(dx * dx + dy * dy) / (2 * BANDWIDTH_KM ** 2))) / (2 * Math.PI * BANDWIDTH_KM ** 2);
    }
  }
}
const maxDensity = density.reduce((m, v) => Math.max(m, v), 0) || 1;

// Imprint sequential field stops, blended with the page colour by an opacity that rises from zero
const channels = (hex) => [0, 1, 2].map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16));
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  return channels(c0).map((c, k) => c + (channels(c1)[k] - c) * f);
};
const opacityAt = (share) => Math.min(1, OPACITY_GAIN * share);
const mixedColor = (share) => {
  const a = opacityAt(share);
  const page = channels(t.pageBg);
  const [r, g, b] = rampAt(t.seqFields, share).map((c, k) => Math.round(page[k] + (c - page[k]) * a));
  return `rgb(${r}, ${g}, ${b})`;
};

// One scatter point per cell, column by column from west to east (sorted by x, as parsing off needs)
const cells = [];
const cellColors = [];
for (let i = 0; i < NX; i++) {
  for (let j = 0; j < NY; j++) {
    const share = density[i * NY + j] / maxDensity;
    if (opacityAt(share) < MIN_OPACITY) continue;
    cells.push({
      x: LON0 + ((i + 0.5) * CELL_KM - WIDTH_KM / 2) / KM_PER_DEG_LON,
      y: LAT0 + ((j + 0.5) * CELL_KM - HEIGHT_KM / 2) / KM_PER_DEG_LAT,
      density: density[i * NY + j],
    });
    cellColors.push(mixedColor(share));
  }
}

// District labels: centroid and share of the incidents, placed beside the hot spot
const districts = [...new Set(valid.map((d) => d[DISTRICT]))].map((name) => {
  const rows = valid.filter((d) => d[DISTRICT] === name);
  const kx = (rows.reduce((s, d) => s + d[LON], 0) / rows.length - LON0) * KM_PER_DEG_LON;
  const ky = (rows.reduce((s, d) => s + d[LAT], 0) / rows.length - LAT0) * KM_PER_DEG_LAT;
  return { text: `${name} (${Math.round((100 * rows.length) / valid.length)} %)`, kx, ky, below: ky < riverY(kx) };
});

// Basemap geometry in km: ring road, street grids around each hot spot, avenues between them
const ringRoad = Array.from({ length: 73 }, (_, i) => [6.2 * Math.cos((i * Math.PI) / 36), 3.35 * Math.sin((i * Math.PI) / 36)]);
const streets = [];
HOTSPOTS.forEach((h, n) => {
  const [c, s] = [Math.cos(0.3 * n), Math.sin(0.3 * n)];
  for (let k = -3; k <= 3; k++) {
    for (const [ux, uy] of [[c, s], [-s, c]]) {
      const [ox, oy] = [h.x + 0.45 * k * -uy, h.y + 0.45 * k * ux];
      streets.push([[ox - 1.5 * ux, oy - 1.5 * uy], [ox + 1.5 * ux, oy + 1.5 * uy]]);
    }
  }
  const next = HOTSPOTS[(n + 1) % HOTSPOTS.length];
  streets.push([[h.x, h.y], [next.x, next.y]]);
});
const river = Array.from({ length: 57 }, (_, i) => [-7 + i * 0.25, riverY(-7 + i * 0.25)]);

const basemapPlugin = {
  id: "basemap",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: ca, scales: { x, y } } = chart;
    const toPx = ([kx, ky]) => [x.getPixelForValue(LON0 + kx / KM_PER_DEG_LON), y.getPixelForValue(LAT0 + ky / KM_PER_DEG_LAT)];
    const kmPx = Math.abs(x.getPixelForValue(LON0 + 1 / KM_PER_DEG_LON) - x.getPixelForValue(LON0));
    const trace = (pts) => {
      ctx.beginPath();
      pts.map(toPx).forEach(([px, py], i) => (i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py)));
    };
    const rgba = (hex, a) => `rgba(${channels(hex).join(", ")}, ${a})`;

    ctx.save();
    ctx.beginPath();
    ctx.rect(ca.left, ca.top, ca.right - ca.left, ca.bottom - ca.top);
    ctx.clip();
    ctx.lineJoin = "round";
    ctx.lineCap = "round";

    ctx.strokeStyle = rgba(t.ink, 0.35);
    ctx.lineWidth = 1.2;
    streets.forEach((s) => {
      trace(s);
      ctx.stroke();
    });
    ctx.strokeStyle = rgba(t.ink, 0.6);
    ctx.lineWidth = 3.5;
    trace(ringRoad);
    ctx.stroke();

    ctx.strokeStyle = rgba(t.palette[2], 0.85);
    ctx.lineWidth = RIVER_WIDTH_KM * kmPx;
    trace(river);
    ctx.stroke();
    ctx.fillStyle = rgba(t.ink, 0.9);
    ctx.font = "italic 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const [rx, ry] = toPx([-1.8, riverY(-1.8) - 0.45]);
    ctx.fillText("River Orr", rx, ry);

    ctx.font = "bold 17px sans-serif";
    ctx.lineWidth = 5;
    ctx.strokeStyle = t.pageBg;
    districts.forEach((dist) => {
      const [px, py] = toPx([dist.kx, dist.ky + (dist.below ? -0.95 : 0.95)]);
      ctx.strokeText(dist.text, px, py);
      ctx.fillStyle = t.ink;
      ctx.fillText(dist.text, px, py);
    });
    ctx.restore();
  },
};

// Colour bar drawn from the same blend as the cells
const colorbarPlugin = {
  id: "colorbar",
  afterDraw(chart) {
    const { ctx, chartArea: ca } = chart;
    const barX = ca.right + 24;
    const barW = 22;
    const barH = ca.bottom - ca.top;
    ctx.save();
    const grad = ctx.createLinearGradient(0, ca.bottom, 0, ca.top);
    for (let s = 0; s <= 20; s++) grad.addColorStop(s / 20, mixedColor(s / 20));
    ctx.fillStyle = grad;
    ctx.fillRect(barX, ca.top, barW, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, ca.top, barW, barH);

    ctx.fillStyle = t.ink;
    ctx.font = "bold 16px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Incident density", barX + barW / 2, ca.top - 14);

    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("High", barX + barW + 8, ca.top + 10);
    ctx.fillText("Low", barX + barW + 8, ca.bottom - 10);
    ctx.restore();
  },
};

// Radius so that a square point covers exactly one cell at the present scale (+ 0.5 px to close seams)
const cellRadius = (ctx) => {
  const sx = ctx.chart.scales.x;
  return Math.abs(sx.getPixelForValue(LON0 + CELL_KM / KM_PER_DEG_LON) - sx.getPixelForValue(LON0)) / Math.SQRT2 + 0.5;
};
const hemisphere = (v, pos, neg) => `${Math.abs(v).toFixed(2)}° ${v >= 0 ? pos : neg}`;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Incident density",
        data: cells,
        parsing: false,
        normalized: true,
        pointStyle: "rect",
        pointRadius: cellRadius,
        pointHoverRadius: cellRadius,
        backgroundColor: cellColors,
        hoverBackgroundColor: cellColors,
        borderWidth: 0,
        hoverBorderWidth: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 110, top: 32, bottom: 4 } },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "Incidents in Orrinvale, an invented town · heatmap-geographic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: {
        displayColors: false,
        titleFont: { size: 15 },
        bodyFont: { size: 15 },
        callbacks: {
          title: (items) => `${hemisphere(items[0].raw.y, "N", "S")}, ${hemisphere(items[0].raw.x, "E", "W")}`,
          label: (item) => `Incident density: ${item.raw.density.toFixed(1)} incidents/km² (severity-weighted)`,
        },
      },
    },
    scales: {
      x: {
        min: LON0 - WIDTH_KM / 2 / KM_PER_DEG_LON,
        max: LON0 + WIDTH_KM / 2 / KM_PER_DEG_LON,
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => hemisphere(v, "E", "W") },
        grid: { display: false },
        title: { display: true, text: LON, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: LAT0 - HEIGHT_KM / 2 / KM_PER_DEG_LAT,
        max: LAT0 + HEIGHT_KM / 2 / KM_PER_DEG_LAT,
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => hemisphere(v, "N", "S") },
        grid: { display: false },
        title: { display: true, text: LAT, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [basemapPlugin, colorbarPlugin],
});

// Size the plot area to the km proportions (1 km equal both ways); spare room goes to the margins
{
  const { left, right, top, bottom } = chart.chartArea;
  const [w, h] = [right - left, bottom - top];
  const wanted = WIDTH_KM / HEIGHT_KM;
  const pad = chart.options.layout.padding;
  if (w / h > wanted) {
    pad.right += w - h * wanted;
  } else {
    pad.top += (h - w / wanted) / 2;
    pad.bottom += (h - w / wanted) / 2;
  }
  chart.update("none");
}

// Zoom & pan (native wheel / drag): the same factor on both axes keeps 1 km equal both ways
canvas.style.cursor = "grab";
let isPanning = false;
let lastX = 0;
let lastY = 0;
canvas.addEventListener("mousedown", (evt) => {
  isPanning = true;
  lastX = evt.offsetX;
  lastY = evt.offsetY;
  canvas.style.cursor = "grabbing";
});
canvas.addEventListener("mousemove", (evt) => {
  if (!isPanning) return;
  const { x: xScale, y: yScale } = chart.scales;
  const dLon = xScale.getValueForPixel(lastX) - xScale.getValueForPixel(evt.offsetX);
  const dLat = yScale.getValueForPixel(lastY) - yScale.getValueForPixel(evt.offsetY);
  xScale.options.min += dLon;
  xScale.options.max += dLon;
  yScale.options.min += dLat;
  yScale.options.max += dLat;
  lastX = evt.offsetX;
  lastY = evt.offsetY;
  chart.update("none");
});
["mouseup", "mouseleave"].forEach((name) =>
  canvas.addEventListener(name, () => {
    isPanning = false;
    canvas.style.cursor = "grab";
  }),
);
canvas.addEventListener(
  "wheel",
  (evt) => {
    evt.preventDefault();
    const { x: xScale, y: yScale } = chart.scales;
    const zoom = evt.deltaY < 0 ? 0.9 : 1.1;
    const cursorLon = xScale.getValueForPixel(evt.offsetX);
    const cursorLat = yScale.getValueForPixel(evt.offsetY);
    xScale.options.min = cursorLon + (xScale.min - cursorLon) * zoom;
    xScale.options.max = cursorLon + (xScale.max - cursorLon) * zoom;
    yScale.options.min = cursorLat + (yScale.min - cursorLat) * zoom;
    yScale.options.max = cursorLat + (yScale.max - cursorLat) * zoom;
    chart.update("none");
  },
  { passive: false },
);
