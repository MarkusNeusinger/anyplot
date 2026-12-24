// anyplot.ai
// map-route-path: Route Path Map
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SEQUENCE = "Sequence"; // role: order
const LAT = "Latitude"; // role: y
const LON = "Longitude"; // role: x
const ELEVATION = "Elevation (m)"; // role: value
const TIME = "Timestamp"; // role: time

// Data: Sierra ridge hiking-trail GPS track, one record per waypoint
const data = [];
{
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const LAT0 = 37.85;
  const LON0 = -119.55;
  const KM_PER_DEG_LAT = 111.0;
  const KM_PER_DEG_LON = 111.0 * Math.cos((LAT0 * Math.PI) / 180);
  const N = 96; // waypoints, within the spec's 50-1000 range
  const raw = [];
  for (let i = 0; i < N; i++) {
    const s = i / (N - 1);
    const east = 6.5 * s + 1.1 * Math.sin(s * 9.5) * (1 - 0.4 * s);
    const north = 4.5 * s + 0.5 * Math.sin(s * 5.2 + 1);
    raw.push({ east: east + (rand() - 0.5) * 0.05, north: north + (rand() - 0.5) * 0.05 });
  }
  // 3-point moving average: raw consumer GPS tracks are noisy (spec: smooth noisy GPS data)
  const pts = raw.map((p, i) => {
    const prev = raw[Math.max(0, i - 1)];
    const next = raw[Math.min(N - 1, i + 1)];
    return { east: (prev.east + p.east + next.east) / 3, north: (prev.north + p.north + next.north) / 3 };
  });
  const elev = pts.map((p, i) => {
    const s = i / (N - 1);
    return 2180 + 1050 * s - 90 * Math.sin(s * 9.5) + 60 * Math.sin(s * 3.1);
  });
  // Naismith-like pace: climbing costs time, so the walker slows on steep switchbacks
  let clock = Date.parse("2026-06-14T07:30:00Z");
  pts.forEach((p, i) => {
    if (i > 0) {
      const distKm = Math.hypot(p.east - pts[i - 1].east, p.north - pts[i - 1].north);
      const climb = elev[i] - elev[i - 1];
      const kmh = Math.max(1.0, 4.2 - (climb > 0 ? climb * 0.09 : climb * 0.03));
      clock += (distKm / kmh) * 3600000;
    }
    data.push({
      [SEQUENCE]: i + 1,
      [LAT]: LAT0 + p.north / KM_PER_DEG_LAT,
      [LON]: LON0 + p.east / KM_PER_DEG_LON,
      [ELEVATION]: elev[i],
      [TIME]: new Date(clock).toISOString(),
    });
  });
}

// Plot: reads only data and the constants above
const route = data.filter((d) => Number.isFinite(d[LAT]) && Number.isFinite(d[LON])).sort((a, b) => a[SEQUENCE] - b[SEQUENCE]);
const n = route.length;
const lons = route.map((d) => d[LON]);
const lats = route.map((d) => d[LAT]);
const KM_PER_DEG = 111.0;
const kmPerLon = KM_PER_DEG * Math.cos((lats.reduce((a, b) => a + b, 0) / n) * (Math.PI / 180));

// Pace in km/h from the distance and the time between consecutive waypoints
const pace = route.map((d, i) => {
  if (i === 0) return NaN;
  const hours = (Date.parse(d[TIME]) - Date.parse(route[i - 1][TIME])) / 3600000;
  const km = Math.hypot((d[LON] - route[i - 1][LON]) * kmPerLon, (d[LAT] - route[i - 1][LAT]) * KM_PER_DEG);
  return hours > 0 ? km / hours : NaN;
});
pace[0] = pace[1];
const known = pace.filter(Number.isFinite);
const [minPace, maxPace] = [Math.min(...known), Math.max(...known)];

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const paceColor = (kmh) => rampAt(t.seqMarks, (kmh - minPace) / (maxPace - minPace || 1));

// Scale bounds: trail extent plus padding
const lonPad = (Math.max(...lons) - Math.min(...lons)) * 0.22;
const latPad = (Math.max(...lats) - Math.min(...lats)) * 0.22;
const bounds = {
  x: { min: Math.min(...lons) - lonPad, max: Math.max(...lons) + lonPad },
  y: { min: Math.min(...lats) - latPad, max: Math.max(...lats) + latPad },
};

// Terrain basemap: elevation interpolated from the trail's own waypoints with a Gaussian
// kernel, fading to the lowest level away from the trail, sampled on a grid over the view
const GRID = 56;
const withElev = route.filter((d) => Number.isFinite(d[ELEVATION]));
const elevLo = Math.min(...withElev.map((d) => d[ELEVATION]));
const elevHi = Math.max(...withElev.map((d) => d[ELEVATION]));
const baseElev = elevLo - 150;
const bandKm = 0.07 * Math.max((bounds.x.max - bounds.x.min) * kmPerLon, (bounds.y.max - bounds.y.min) * KM_PER_DEG);
const field = Array.from({ length: GRID + 1 }, (_, j) =>
  Array.from({ length: GRID + 1 }, (_, i) => {
    const lon = bounds.x.min + ((bounds.x.max - bounds.x.min) * i) / GRID;
    const lat = bounds.y.max - ((bounds.y.max - bounds.y.min) * j) / GRID;
    const d2 = withElev.map((d) => ((d[LON] - lon) * kmPerLon) ** 2 + ((d[LAT] - lat) * KM_PER_DEG) ** 2);
    const nearest = Math.min(...d2);
    let num = 0;
    let den = 0;
    withElev.forEach((d, k) => {
      const w = Math.exp(-(d2[k] - nearest) / (2 * bandKm ** 2));
      num += w * d[ELEVATION];
      den += w;
    });
    return baseElev + (num / den - baseElev) * Math.exp(-nearest / (2 * (3 * bandKm) ** 2));
  }),
);
// Marching squares: contour segments per level as [lon, lat, lon, lat]
const CONTOUR_STEP = 100; // meters between contour lines
const INDEX_EVERY = 5; // every fifth line is an index contour
const levels = [];
for (let L = Math.ceil(baseElev / CONTOUR_STEP) * CONTOUR_STEP; L < elevHi; L += CONTOUR_STEP) levels.push(L);
const gridLon = (i) => bounds.x.min + ((bounds.x.max - bounds.x.min) * i) / GRID;
const gridLat = (j) => bounds.y.max - ((bounds.y.max - bounds.y.min) * j) / GRID;
const contours = levels.map((L) => {
  const segs = [];
  for (let j = 0; j < GRID; j++) {
    for (let i = 0; i < GRID; i++) {
      const [a, b, c, d] = [field[j][i], field[j][i + 1], field[j + 1][i + 1], field[j + 1][i]];
      const at = (v0, v1, p0, p1) => p0 + ((p1 - p0) * (L - v0)) / (v1 - v0);
      const edge = {
        top: [at(a, b, gridLon(i), gridLon(i + 1)), gridLat(j)],
        right: [gridLon(i + 1), at(b, c, gridLat(j), gridLat(j + 1))],
        bottom: [at(d, c, gridLon(i), gridLon(i + 1)), gridLat(j + 1)],
        left: [gridLon(i), at(a, d, gridLat(j), gridLat(j + 1))],
      };
      const pairs = {
        1: [["left", "bottom"]], 2: [["bottom", "right"]], 3: [["left", "right"]], 4: [["top", "right"]],
        5: [["top", "left"], ["bottom", "right"]], 6: [["top", "bottom"]], 7: [["top", "left"]], 8: [["top", "left"]],
        9: [["top", "bottom"]], 10: [["top", "right"], ["left", "bottom"]], 11: [["top", "right"]],
        12: [["left", "right"]], 13: [["bottom", "right"]], 14: [["left", "bottom"]],
      }[(a >= L ? 8 : 0) + (b >= L ? 4 : 0) + (c >= L ? 2 : 0) + (d >= L ? 1 : 0)];
      (pairs || []).forEach(([p, q]) => segs.push([...edge[p], ...edge[q]]));
    }
  }
  return segs;
});

const terrainPlugin = {
  id: "terrainContours",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const px = (lon) => scales.x.getPixelForValue(lon);
    const py = (lat) => scales.y.getPixelForValue(lat);
    ctx.save();
    ctx.beginPath();
    ctx.rect(chartArea.left, chartArea.top, chartArea.right - chartArea.left, chartArea.bottom - chartArea.top);
    ctx.clip();
    // hypsometric tint: higher ground is slightly darker
    ctx.fillStyle = t.ink;
    for (let j = 0; j < GRID; j++) {
      for (let i = 0; i < GRID; i++) {
        const share = (field[j][i] - baseElev) / (elevHi - baseElev);
        ctx.globalAlpha = 0.01 + 0.09 * Math.min(1, Math.max(0, share));
        const [x0, x1] = [Math.round(px(gridLon(i))), Math.round(px(gridLon(i + 1)))];
        const [y0, y1] = [Math.round(py(gridLat(j))), Math.round(py(gridLat(j + 1)))];
        ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
      }
    }
    ctx.strokeStyle = t.inkSoft;
    contours.forEach((segs, k) => {
      const isIndex = (levels[k] / CONTOUR_STEP) % INDEX_EVERY === 0;
      ctx.globalAlpha = isIndex ? 0.5 : 0.22;
      ctx.lineWidth = isIndex ? 1.6 : 1;
      ctx.beginPath();
      segs.forEach(([x0, y0, x1, y1]) => {
        ctx.moveTo(px(x0), py(y0));
        ctx.lineTo(px(x1), py(y1));
      });
      ctx.stroke();
    });
    ctx.globalAlpha = 1;
    ctx.fillStyle = t.inkSoft;
    ctx.font = "italic 13px sans-serif";
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(`Terrain contours every ${CONTOUR_STEP} m (interpolated from the trail)`, chartArea.right - 14, chartArea.bottom - 12);
    ctx.restore();
  },
};

// Direction arrows: a few evenly spaced heading markers along the route
const ARROW_FRACTIONS = [0.18, 0.42, 0.66, 0.86];
const directionArrowsPlugin = {
  id: "directionArrows",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const project = (d) => [scales.x.getPixelForValue(d[LON]), scales.y.getPixelForValue(d[LAT])];
    ctx.save();
    ctx.fillStyle = t.inkSoft;
    ARROW_FRACTIONS.forEach((f) => {
      const i = Math.round(f * (n - 1));
      const [x0, y0] = project(route[Math.max(0, i - 2)]);
      const [x1, y1] = project(route[Math.min(n - 1, i + 2)]);
      const [mx, my] = project(route[i]);
      const size = 13;
      ctx.save();
      ctx.translate(mx, my);
      ctx.rotate(Math.atan2(y1 - y0, x1 - x0));
      ctx.beginPath();
      ctx.moveTo(size, 0);
      ctx.lineTo(-size * 0.6, size * 0.6);
      ctx.lineTo(-size * 0.6, -size * 0.6);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    });
    ctx.restore();
  },
};

// Pace key: translates the path color back into km/h, in the empty lower-left corner
const paceLegendPlugin = {
  id: "paceLegend",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.textBaseline = "middle";
    ctx.font = "13px sans-serif";
    const x0 = chartArea.left + 20;
    const barW = 130;
    const y = chartArea.bottom - 34;
    ctx.fillStyle = t.inkSoft;
    ctx.fillText("Pace (km/h)", x0, y - 20);
    const steps = 40;
    for (let i = 0; i < steps; i++) {
      ctx.fillStyle = rampAt(t.seqMarks, i / (steps - 1));
      ctx.fillRect(x0 + (barW * i) / steps, y, barW / steps + 1, 8);
    }
    ctx.fillStyle = t.inkSoft;
    ctx.fillText(minPace.toFixed(1), x0, y + 18);
    ctx.fillText(maxPace.toFixed(1), x0 + barW - 14, y + 18);
    ctx.restore();
  },
};

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Title (scale fontsize to the rendered length, see plot-generator.md)
const title = "Sierra Ridge Trail Pace · map-route-path · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "GPS Track",
        data: route.map((d) => ({ x: d[LON], y: d[LAT] })),
        showLine: true,
        fill: false,
        borderWidth: 4,
        pointRadius: 0,
        tension: 0.2,
        segment: { borderColor: (ctx) => paceColor((pace[ctx.p0DataIndex] + pace[ctx.p1DataIndex]) / 2) },
      },
      {
        label: "Start",
        data: [{ x: route[0][LON], y: route[0][LAT] }],
        showLine: false,
        pointStyle: "circle",
        pointRadius: 11,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
      },
      {
        label: "Finish",
        data: [{ x: route[n - 1][LON], y: route[n - 1][LAT] }],
        showLine: false,
        pointStyle: "rect",
        pointRadius: 10,
        pointBackgroundColor: t.palette[4],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
      },
    ],
  },
  plugins: [terrainPlugin, directionArrowsPlugin, paceLegendPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 16 },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize, weight: "500" } },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item) => item.text !== "GPS Track",
        },
      },
      tooltip: { callbacks: { label: (ctx) => `${ctx.dataset.label} (${pace[ctx.dataIndex]?.toFixed(1) ?? "-"} km/h)` } },
    },
    scales: {
      x: {
        type: "linear",
        ...bounds.x,
        title: { display: true, text: LON, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `${v.toFixed(2)}°` },
        grid: { color: t.grid },
      },
      y: {
        type: "linear",
        ...bounds.y,
        title: { display: true, text: LAT, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `${v.toFixed(3)}°` },
        grid: { color: t.grid },
      },
    },
  },
});

// Zoom (wheel, around the cursor) and pan (drag), never beyond the initial view
const setView = (axis, lo, hi) => {
  const full = bounds[axis];
  const span = Math.min(hi - lo, full.max - full.min);
  const min = Math.min(Math.max(lo, full.min), full.max - span);
  chart.options.scales[axis].min = min;
  chart.options.scales[axis].max = min + span;
};
canvas.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    const box = canvas.getBoundingClientRect();
    const k = e.deltaY < 0 ? 0.8 : 1.25;
    ["x", "y"].forEach((axis) => {
      const s = chart.scales[axis];
      const v = s.getValueForPixel(axis === "x" ? e.clientX - box.left : e.clientY - box.top);
      setView(axis, v - (v - s.min) * k, v + (s.max - v) * k);
    });
    chart.update("none");
  },
  { passive: false },
);
let drag = null;
canvas.addEventListener("mousedown", (e) => {
  drag = { x: e.clientX, y: e.clientY };
});
window.addEventListener("mouseup", () => {
  drag = null;
});
window.addEventListener("mousemove", (e) => {
  if (!drag) return;
  ["x", "y"].forEach((axis) => {
    const s = chart.scales[axis];
    const px = axis === "x" ? e.clientX - drag.x : e.clientY - drag.y;
    const shift = (px * (s.max - s.min)) / (axis === "x" ? s.width : -s.height);
    setView(axis, s.min - shift, s.max - shift);
  });
  drag = { x: e.clientX, y: e.clientY };
  chart.update("none");
});
