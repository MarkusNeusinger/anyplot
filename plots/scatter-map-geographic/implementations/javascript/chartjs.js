// anyplot.ai
// scatter-map-geographic: Scatter Map with Geographic Points
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-25
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
// Simplified Pacific coastline of Tohoku/Kanto, [lat, lon] north -> south, as
// map context (not navigational).
const COASTLINE = [
  [40.55, 141.95],
  [39.95, 141.95],
  [39.35, 141.85],
  [38.65, 141.55],
  [37.95, 141.05],
  [37.3, 141.02],
  [36.55, 140.75],
  [35.85, 140.75],
  [35.15, 140.85],
  [34.65, 139.85],
  [34.15, 138.9],
  [33.55, 136.05],
];
// Sea of Japan side of Honshu, [lat, lon] south -> north, so the land has both shores.
const WEST_COAST = [
  [34.4, 131.0],
  [35.5, 133.0],
  [35.65, 135.2],
  [36.3, 136.0],
  [37.4, 137.3],
  [37.95, 139.05],
  [39.0, 139.85],
  [40.6, 140.0],
  [41.4, 140.3],
  [41.4, 141.4],
];
// Mercator at the map's central latitude: one degree of latitude is 1/cos(lat) times one of longitude
const MERCATOR_STRETCH = 1 / Math.cos((37 * Math.PI) / 180);
const TRENCH_OFFSET_DEG = 1.8; // the Japan Trench lies ~150-200 km off the coast
const SIZE_LEGEND_STEP = 1.5; // spacing of the reference circles in the size legend

// Columns: set these to your data's column names
const LATITUDE = "Latitude (°N)"; // role: latitude
const LONGITUDE = "Longitude (°E)"; // role: longitude
const DEPTH = "Depth (km)"; // role: value
const MAGNITUDE = "Magnitude (M)"; // role: size

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Fixed-seed LCG + Box-Muller keeps the example reproducible in the browser
  let state = 42;
  const rand = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const gaussian = (mean, std) => {
    const z = Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
    return mean + z * std;
  };
  // Rejection sampling redraws out-of-range tails instead of clamping them,
  // so the boundary doesn't accumulate an artificial pile-up of points.
  const gaussianInRange = (mean, std, lo, hi) => {
    for (let tries = 0; tries < 50; tries++) {
      const v = gaussian(mean, std);
      if (v >= lo && v <= hi) return v;
    }
    return Math.min(hi, Math.max(lo, mean));
  };
  const coastLonAtLat = (lat) => {
    for (let i = 0; i < COASTLINE.length - 1; i++) {
      const [latA, lonA] = COASTLINE[i];
      const [latB, lonB] = COASTLINE[i + 1];
      if (lat <= latA && lat >= latB) return lonA + (lonB - lonA) * ((latA - lat) / (latA - latB));
    }
    return COASTLINE[COASTLINE.length - 1][1];
  };

  // Shallow thrust events near the trench, deeper Wadati-Benioff events further
  // inland as the Pacific plate subducts westward.
  const rows = [];
  for (let i = 0; i < 160; i++) {
    const lat = gaussianInRange(37, 2.1, 33.2, 40.8);
    const trenchLon = coastLonAtLat(lat) + TRENCH_OFFSET_DEG;
    const inland = gaussianInRange(0.55, 1.05, -1.2, 3.6); // + = inland/deeper, - = outer rise
    const depth = gaussianInRange(15 + Math.max(0, inland) * 145, 10, 8, 600);
    const significant = rand() < 0.16;
    const magnitude = gaussianInRange(significant ? 6.5 : 4.9, significant ? 0.55 : 0.5, 3.8, 7.9);
    rows.push({
      [LATITUDE]: lat,
      [LONGITUDE]: Math.max(134, trenchLon - inland),
      [DEPTH]: depth,
      [MAGNITUDE]: magnitude,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const TRENCH = COASTLINE.map(([lat, lon]) => [lat, lon + TRENCH_OFFSET_DEG]);
const known = (key) => data.map((d) => d[key]).filter(Number.isFinite);
const span = (key) => [Math.min(...known(key)), Math.max(...known(key))];
const [depthLo, depthHi] = span(DEPTH);
const [magLo, magHi] = span(MAGNITUDE);

// Map extent: every epicenter plus the basemap lines, padded and rounded outward
const [dataLatLo, dataLatHi] = span(LATITUDE);
const [dataLonLo, dataLonHi] = span(LONGITUDE);
const latMin = Math.floor(Math.min(dataLatLo, COASTLINE[COASTLINE.length - 1][0]) - 0.3);
const latMax = Math.ceil(Math.max(dataLatHi, COASTLINE[0][0]) + 0.3);
// Longitude span chosen so a degree of latitude draws MERCATOR_STRETCH times as long as a degree of
// longitude, given the plot area's width/height ratio on the square canvas, centered on the data
const PLOT_AREA_ASPECT = 0.96;
const lonSpan = Math.round((latMax - latMin) * MERCATOR_STRETCH * PLOT_AREA_ASPECT);
const lonMin = Math.floor((dataLonLo + dataLonHi) / 2 - lonSpan / 2);
const lonMax = lonMin + lonSpan;

// the color at v (0..1) along the Imprint [position, hex] marks stops, blended linearly in sRGB
const rampAt = (stops, v, alpha) => {
  if (!Number.isFinite(v)) return "transparent"; // a missing value draws nothing
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  const rgb = [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
  return `rgba(${rgb.join(", ")}, ${alpha})`;
};
const depthShare = (v) => (Number.isFinite(v) ? (v - depthLo) / (depthHi - depthLo || 1) : NaN);
const magToRadius = (mag) => 3 + ((mag - magLo) / (magHi - magLo || 1)) * 17;

const points = data.filter((d) => Number.isFinite(d[LATITUDE]) && Number.isFinite(d[LONGITUDE]));
const pointColors = points.map((d) => rampAt(t.seqMarks, depthShare(d[DEPTH]), 0.72));
const pointRadii = points.map((d) => (Number.isFinite(d[MAGNITUDE]) ? magToRadius(d[MAGNITUDE]) : 3));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Depth colorbar, drawn in the reserved right-side layout.padding band (outside
// chartArea), so it can never overlap a data marker.
const depthColorbarPlugin = {
  id: "depthColorbar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barW = 24;
    const barH = 190;
    const x = chartArea.right + 22;
    const y = chartArea.top + 24;

    ctx.save();
    const gradient = ctx.createLinearGradient(0, y, 0, y + barH);
    for (const [p, hex] of t.seqMarks) gradient.addColorStop(1 - p, hex);
    ctx.fillStyle = gradient;
    ctx.fillRect(x, y, barW, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(x, y, barW, barH);

    ctx.fillStyle = t.ink;
    ctx.font = "15px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(`${Math.round(depthHi)} km`, x + barW + 8, y);
    ctx.fillText(`${Math.round(depthLo)} km`, x + barW + 8, y + barH);

    ctx.translate(x - 10, y + barH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillText(DEPTH.replace(/ \(km\)$/, ""), 0, 0);
    ctx.restore();
  },
};

// Magnitude size legend: reference circles at the same radius scale as the data
const magnitudeLegendPlugin = {
  id: "magnitudeLegend",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const first = Math.ceil(magLo * 2) / 2;
    const refs = [0, 1, 2].map((k) => first + k * SIZE_LEGEND_STEP).filter((m) => m <= magHi);
    const x = chartArea.right - 60;
    let y = chartArea.bottom - 20;

    ctx.save();
    ctx.fillStyle = t.inkSoft;
    ctx.font = "15px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.25;
    const top = refs.reduce((acc, m) => acc + 2 * magToRadius(m) + 6, 0);
    ctx.fillText(MAGNITUDE.replace(/ \(M\)$/, ""), x - 34, y - top - 14);
    for (const m of refs) {
      const r = magToRadius(m);
      const cy = y - r;
      ctx.beginPath();
      ctx.arc(x, cy, r, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillText(`M${m.toFixed(1)}`, x + r + 10, cy);
      y = cy - r - 6;
    }
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Coastline",
        type: "line",
        data: [...COASTLINE, ...WEST_COAST].map(([lat, lon]) => ({ x: lon, y: lat })),
        showLine: true,
        borderColor: t.inkSoft,
        borderWidth: 2.5,
        pointRadius: 0,
        tension: 0,
        order: 1,
      },
      {
        label: "Japan Trench (approx.)",
        type: "line",
        data: TRENCH.map(([lat, lon]) => ({ x: lon, y: lat })),
        showLine: true,
        borderColor: t.inkSoft,
        borderDash: [6, 6],
        borderWidth: 1.5,
        pointRadius: 0,
        tension: 0.25,
        order: 1,
      },
      {
        label: "Epicenters",
        data: points.map((d) => ({ x: d[LONGITUDE], y: d[LATITUDE], depth: d[DEPTH], magnitude: d[MAGNITUDE] })),
        pointBackgroundColor: pointColors,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1,
        pointRadius: pointRadii,
        pointHoverRadius: pointRadii.map((r) => r + 3),
        order: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    // right padding reserves space for the depth colorbar: margin + bar + label text
    layout: { padding: { top: 8, right: 130, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "Tohoku-Oki Earthquakes · scatter-map-geographic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        // 83-char title vs. the 67-char baseline: 22 × 67/83 ≈ 18px (see plot-generator.md "Title fontsize")
        font: { size: 18 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          generateLabels: (chart) => {
            const [coastline, trench] = chart.data.datasets;
            return [
              {
                text: coastline.label,
                fontColor: t.ink,
                strokeStyle: coastline.borderColor,
                lineWidth: coastline.borderWidth,
                fillStyle: "transparent",
                pointStyle: "line",
                datasetIndex: 0,
              },
              {
                text: trench.label,
                fontColor: t.ink,
                strokeStyle: trench.borderColor,
                lineDash: trench.borderDash,
                lineWidth: trench.borderWidth,
                fillStyle: "transparent",
                pointStyle: "line",
                datasetIndex: 1,
              },
            ];
          },
        },
      },
      tooltip: {
        callbacks: {
          title: () => "Epicenter",
          label: (ctx) => {
            const d = ctx.raw;
            if (d.magnitude === undefined) {
              return `${d.y.toFixed(2)}°N, ${d.x.toFixed(2)}°E`;
            }
            return [
              `Magnitude: M${d.magnitude.toFixed(1)}`,
              `Depth: ${Math.round(d.depth)} km`,
              `Location: ${d.y.toFixed(2)}°N, ${d.x.toFixed(2)}°E`,
            ];
          },
        },
      },
    },
    scales: {
      x: {
        min: lonMin,
        max: lonMax,
        title: { display: true, text: LONGITUDE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1 },
        grid: { color: t.grid },
      },
      y: {
        min: latMin,
        max: latMax,
        title: { display: true, text: LATITUDE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
  plugins: [depthColorbarPlugin, magnitudeLegendPlugin],
});
