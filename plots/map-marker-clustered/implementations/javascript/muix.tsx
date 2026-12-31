// anyplot.ai
// map-marker-clustered: Clustered Marker Map
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-23
//# anyplot-orientation: square

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const MERGE_DISTANCE_PX = 56; // centers closer than one large-marker diameter merge
const EXTENT_PAD_DEG = 0.25; // degrees added around the data extent

// Columns: set these to your data's column names
const LAT = "Latitude (°)"; // role: lat
const LON = "Longitude (°)"; // role: lon
const CATEGORY = "Store format"; // role: category

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 42;
  const rng = () => {
    seed = (1664525 * seed + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const randomNormal = (mean: number, stdDev: number) => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    return mean + z * stdDev;
  };

  const sampleCategories = ["Flagship", "Standard", "Kiosk"];
  const hubs = [
    { lat: 47.6062, lon: -122.3321, count: 55, spread: 0.22, categoryBias: 0 }, // Seattle
    { lat: 45.5152, lon: -122.6784, count: 42, spread: 0.2, categoryBias: 1 }, // Portland
    { lat: 47.2529, lon: -122.4443, count: 26, spread: 0.16, categoryBias: 2 }, // Tacoma
    { lat: 48.7519, lon: -122.4787, count: 18, spread: 0.14, categoryBias: 0 }, // Bellingham
    { lat: 44.0582, lon: -123.0868, count: 16, spread: 0.14, categoryBias: 1 }, // Eugene
  ];
  const ruralStoreCount = 22;
  const ruralLatRange = [43.7, 49.2];
  const ruralLonRange = [-124.6, -119.8];

  const rows: { [LAT]: number; [LON]: number; [CATEGORY]: string }[] = [];
  hubs.forEach((hub) => {
    for (let i = 0; i < hub.count; i++) {
      const categoryIndex =
        rng() < 0.65 ? hub.categoryBias : Math.floor(rng() * sampleCategories.length);
      rows.push({
        [LAT]: hub.lat + randomNormal(0, hub.spread),
        [LON]: hub.lon + randomNormal(0, hub.spread * 1.3),
        [CATEGORY]: sampleCategories[categoryIndex],
      });
    }
  });
  for (let i = 0; i < ruralStoreCount; i++) {
    rows.push({
      [LAT]: ruralLatRange[0] + rng() * (ruralLatRange[1] - ruralLatRange[0]),
      [LON]: ruralLonRange[0] + rng() * (ruralLonRange[1] - ruralLonRange[0]),
      [CATEGORY]: sampleCategories[Math.floor(rng() * sampleCategories.length)],
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const { width, height } = window.ANYPLOT_SIZE;
const MARGIN = { top: 24, right: 40, bottom: 20, left: 20 };
const X_AXIS_HEIGHT = 64;
const Y_AXIS_WIDTH = 76;
const TITLE_HEIGHT = 56;
const LEGEND_HEIGHT = 76;

// Equal-distance framing: one degree of longitude is cos(latitude) of a degree of
// latitude, so the data extent is fitted into the plot box at that ratio and the
// looser dimension is widened around the data center to fill the box.
const allLats = data.map((d) => d[LAT]);
const allLons = data.map((d) => d[LON]);
const latMin = Math.min(...allLats) - EXTENT_PAD_DEG;
const latMax = Math.max(...allLats) + EXTENT_PAD_DEG;
const lonMin = Math.min(...allLons) - EXTENT_PAD_DEG;
const lonMax = Math.max(...allLons) + EXTENT_PAD_DEG;
const lonShrink = Math.cos((((latMin + latMax) / 2) * Math.PI) / 180);
const plotWidthPx = width - MARGIN.left - MARGIN.right - Y_AXIS_WIDTH;
const plotHeightPx =
  height - TITLE_HEIGHT - LEGEND_HEIGHT - MARGIN.top - MARGIN.bottom - X_AXIS_HEIGHT;
const pxPerLat = Math.min(
  plotHeightPx / (latMax - latMin),
  plotWidthPx / ((lonMax - lonMin) * lonShrink),
);
const latHalfSpan = plotHeightPx / pxPerLat / 2;
const lonHalfSpan = plotWidthPx / (pxPerLat * lonShrink) / 2;
const LAT_RANGE = [(latMin + latMax) / 2 - latHalfSpan, (latMin + latMax) / 2 + latHalfSpan];
const LON_RANGE = [(lonMin + lonMax) / 2 - lonHalfSpan, (lonMin + lonMax) / 2 + lonHalfSpan];

const categories = Array.from(new Set(data.map((d) => d[CATEGORY])));
const categoryColors = categories.map((_, i) => t.palette[i]);
// Count text: dark or light ink, whichever contrasts more with the marker fill
const countInk = Object.fromEntries(
  categories.map((cat, i) => {
    const [r, g, b] = [1, 3, 5].map((k) => {
      const c = parseInt(categoryColors[i].slice(k, k + 2), 16) / 255;
      return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    const luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b;
    return [cat, luminance > 0.18 ? "#1A1A17" : "#FAF8F1"];
  }),
);

// Distance clustering: repeatedly merge the two closest groups (measured in screen
// pixels on the equal-distance map) until every pair is at least MERGE_DISTANCE_PX apart.
const groups = data.map((d) => ({
  x: d[LON],
  y: d[LAT],
  count: 1,
  counts: { [d[CATEGORY]]: 1 } as Record<string, number>,
}));
for (;;) {
  let bestI = -1;
  let bestJ = -1;
  let bestDistance = MERGE_DISTANCE_PX;
  for (let i = 0; i < groups.length; i++) {
    for (let j = i + 1; j < groups.length; j++) {
      const distance = Math.hypot(
        (groups[i].x - groups[j].x) * pxPerLat * lonShrink,
        (groups[i].y - groups[j].y) * pxPerLat,
      );
      if (distance < bestDistance) {
        bestDistance = distance;
        bestI = i;
        bestJ = j;
      }
    }
  }
  if (bestI < 0) break;
  const a = groups[bestI];
  const b = groups.splice(bestJ, 1)[0];
  const total = a.count + b.count;
  a.x = (a.x * a.count + b.x * b.count) / total;
  a.y = (a.y * a.count + b.y * b.count) / total;
  a.count = total;
  Object.entries(b.counts).forEach(([cat, n]) => {
    a.counts[cat] = (a.counts[cat] || 0) + n;
  });
}

const clusters = groups.map((g, i) => ({
  id: `cluster-${i}`,
  x: g.x,
  y: g.y,
  z: categories.reduce((best, cat) => ((g.counts[cat] || 0) > (g.counts[best] || 0) ? cat : best)),
  count: g.count,
}));

const individualStores = clusters.filter((c) => c.count === 1);
const smallClusters = clusters.filter((c) => c.count >= 2 && c.count <= 6);
const largeClusters = clusters.filter((c) => c.count > 6);

const TITLE = "TrailBrew Coffee Co. · map-marker-clustered · javascript · muix · anyplot.ai";
const TITLE_FONT_DEFAULT = 22;
const titleFontSize =
  TITLE.length > 67 ? Math.round(TITLE_FONT_DEFAULT * (67 / TITLE.length)) : TITLE_FONT_DEFAULT;

const MARKER_SIZE = { single: 6, small: 17, large: 27 };
const SIZE_LEGEND = [
  { label: "1 store", diameter: 2 * MARKER_SIZE.single },
  { label: "2–6 stores", diameter: 2 * MARKER_SIZE.small },
  { label: "7+ stores", diameter: 2 * MARKER_SIZE.large },
];

// Outlines [lon, lat]: Natural Earth 1:10m (public domain), clipped to the Pacific
// Northwest and simplified. LAND = land polygons, COUNTRY_BORDER = US-Canada border,
// STATE_BORDERS = Washington/Oregon/California/Nevada lines.
const LAND = [[[-125.88,49.15],[-125.92,49.21],[-125.8,49.23],[-125.8,49.14],[-125.88,49.15]],[[-126.05,49.27],[-126.2,49.27],[-126.2,49.38],[-126.13,49.4],[-126.09,49.36],[-126.05,49.27]],[[-123.36,48.4],[-123.44,48.45],[-123.55,48.31],[-123.65,48.31],[-124.44,48.53],[-124.4,48.56],[-124.49,48.54],[-124.67,48.57],[-125.09,48.73],[-125.19,48.8],[-125.01,48.89],[-124.98,48.96],[-124.85,49.02],[-124.78,49.15],[-124.81,49.25],[-124.83,49.12],[-124.89,49.01],[-124.97,48.99],[-125.15,49.0],[-125.22,48.95],[-125.31,48.97],[-125.34,48.97],[-125.26,49.03],[-125.34,49.04],[-125.37,48.99],[-125.49,48.92],[-125.74,49.05],[-125.86,49.08],[-125.86,49.11],[-125.69,49.13],[-125.61,49.23],[-125.75,49.15],[-125.74,49.27],[-125.8,49.25],[-125.78,49.37],[-125.84,49.27],[-125.99,49.24],[-126.03,49.27],[-125.95,49.32],[-125.91,49.44],[-126.01,49.32],[-126.08,49.38],[-126.06,49.45],[-126.2,49.41],[-126.2,49.65],[-126.09,49.66],[-126.2,49.68],[-126.2,50.4],[-125.97,50.4],[-125.74,50.36],[-125.59,50.37],[-125.45,50.33],[-125.35,50.14],[-125.37,50.14],[-125.26,50.06],[-125.18,49.92],[-124.88,49.73],[-124.88,49.68],[-124.98,49.67],[-124.8,49.47],[-124.55,49.38],[-124.16,49.31],[-124.11,49.28],[-124.18,49.26],[-123.98,49.24],[-123.93,49.14],[-123.81,49.12],[-123.75,49.03],[-123.77,48.99],[-123.83,49.0],[-123.58,48.82],[-123.6,48.8],[-123.57,48.79],[-123.57,48.75],[-123.65,48.75],[-123.53,48.68],[-123.53,48.54],[-123.47,48.58],[-123.48,48.64],[-123.44,48.65],[-123.47,48.69],[-123.4,48.68],[-123.35,48.52],[-123.28,48.45],[-123.36,48.4]],[[-124.83,49.54],[-124.83,49.6],[-124.69,49.48],[-124.75,49.49],[-124.83,49.54]],[[-125.01,50.23],[-124.93,50.17],[-124.89,50.07],[-124.99,50.01],[-125.06,50.12],[-124.99,50.18],[-125.01,50.23]],[[-125.21,50.08],[-125.33,50.16],[-125.34,50.27],[-125.26,50.29],[-125.17,50.21],[-125.19,50.14],[-125.23,50.12],[-125.18,50.08],[-125.16,49.99],[-125.21,50.08]],[[-124.97,50.25],[-124.92,50.3],[-124.82,50.27],[-124.82,50.21],[-124.75,50.17],[-124.84,50.12],[-124.87,50.17],[-124.84,50.2],[-124.93,50.2],[-124.97,50.25]],[[-124.75,50.3],[-124.69,50.29],[-124.65,50.22],[-124.72,50.16],[-124.74,50.2],[-124.71,50.29],[-124.76,50.22],[-124.81,50.24],[-124.75,50.3]],[[-125.39,50.35],[-125.31,50.35],[-125.31,50.4],[-125.17,50.39],[-125.05,50.21],[-125.08,50.21],[-125.14,50.13],[-125.14,50.23],[-125.21,50.32],[-125.36,50.3],[-125.4,50.31],[-125.39,50.35]],[[-124.81,50.32],[-124.95,50.33],[-124.96,50.4],[-124.7,50.4],[-124.81,50.32]],[[-125.09,50.36],[-125.06,50.4],[-125.0,50.4],[-125.0,50.36],[-125.06,50.33],[-125.09,50.36]],[[-123.43,48.73],[-123.5,48.72],[-123.54,48.75],[-123.53,48.8],[-123.57,48.85],[-123.55,48.86],[-123.6,48.95],[-123.43,48.84],[-123.5,48.85],[-123.37,48.77],[-123.46,48.77],[-123.43,48.73]],[[-123.57,48.99],[-123.33,48.9],[-123.32,48.87],[-123.37,48.86],[-123.53,48.94],[-123.65,49.03],[-123.7,49.11],[-123.57,48.99]],[[-123.43,49.34],[-123.39,49.4],[-123.31,49.41],[-123.36,49.34],[-123.43,49.34]],[[-124.17,49.46],[-124.35,49.48],[-124.38,49.51],[-124.25,49.5],[-124.17,49.46]],[[-123.45,49.51],[-123.36,49.54],[-123.32,49.46],[-123.45,49.45],[-123.45,49.51]],[[-124.66,49.79],[-124.35,49.7],[-124.12,49.5],[-124.44,49.61],[-124.47,49.67],[-124.66,49.75],[-124.66,49.79]],[[-124.2,49.7],[-124.02,49.78],[-124.11,49.68],[-124.16,49.66],[-124.2,49.7]],[[-124.22,42.01],[-124.36,42.11],[-124.43,42.33],[-124.4,42.62],[-124.57,42.83],[-124.44,43.03],[-124.39,43.26],[-124.4,43.31],[-124.34,43.35],[-124.32,43.3],[-124.31,43.35],[-124.23,43.42],[-124.21,43.38],[-124.14,43.38],[-124.19,43.39],[-124.21,43.45],[-124.33,43.37],[-124.21,43.66],[-124.17,43.67],[-124.14,43.73],[-124.07,43.71],[-124.15,43.75],[-124.2,43.68],[-124.12,44.01],[-124.11,44.31],[-124.08,44.41],[-124.05,44.43],[-124.02,44.41],[-124.05,44.45],[-124.08,44.43],[-124.08,44.5],[-124.06,44.61],[-124.0,44.62],[-124.07,44.62],[-124.08,44.67],[-124.01,45.06],[-123.97,45.15],[-123.96,45.3],[-124.0,45.34],[-123.96,45.41],[-123.96,45.38],[-123.92,45.42],[-123.97,45.45],[-123.95,45.56],[-123.94,45.5],[-123.89,45.48],[-123.9,45.56],[-123.96,45.58],[-123.92,45.69],[-123.87,45.7],[-123.92,45.7],[-123.94,45.66],[-123.94,45.73],[-123.98,45.76],[-123.96,45.87],[-123.99,45.94],[-123.92,46.01],[-124.02,46.23],[-123.83,46.16],[-123.8,46.1],[-123.8,46.14],[-123.78,46.14],[-123.86,46.19],[-123.77,46.2],[-123.71,46.17],[-123.52,46.23],[-123.39,46.15],[-123.26,46.13],[-123.18,46.18],[-123.3,46.15],[-123.46,46.27],[-123.6,46.26],[-123.69,46.3],[-123.87,46.24],[-124.01,46.31],[-124.08,46.27],[-124.06,46.66],[-124.02,46.57],[-124.01,46.38],[-123.96,46.38],[-123.93,46.44],[-123.84,46.42],[-123.94,46.47],[-123.9,46.54],[-123.96,46.62],[-123.89,46.6],[-123.92,46.66],[-123.88,46.69],[-123.83,46.69],[-123.81,46.66],[-123.76,46.68],[-123.9,46.75],[-123.98,46.74],[-123.97,46.7],[-124.09,46.74],[-124.13,46.9],[-124.09,46.9],[-124.07,46.84],[-124.02,46.83],[-124.03,46.87],[-124.06,46.86],[-124.05,46.89],[-123.81,46.96],[-124.01,46.98],[-124.03,47.03],[-124.12,47.04],[-124.15,47.02],[-124.11,46.93],[-124.18,46.93],[-124.2,47.19],[-124.3,47.35],[-124.27,47.34],[-124.32,47.36],[-124.42,47.74],[-124.48,47.81],[-124.61,47.88],[-124.67,47.99],[-124.69,48.1],[-124.73,48.17],[-124.69,48.21],[-124.71,48.25],[-124.66,48.32],[-124.73,48.39],[-124.58,48.37],[-123.97,48.17],[-123.25,48.12],[-123.11,48.18],[-123.16,48.15],[-123.06,48.12],[-123.01,48.04],[-123.0,48.09],[-122.93,48.09],[-122.86,48.03],[-122.87,47.99],[-122.83,48.03],[-122.88,48.11],[-122.77,48.14],[-122.75,48.12],[-122.79,48.08],[-122.62,47.88],[-122.68,47.86],[-122.8,47.68],[-122.83,47.69],[-122.81,47.84],[-122.84,47.78],[-122.86,47.83],[-122.84,47.75],[-123.12,47.45],[-123.16,47.36],[-123.07,47.34],[-122.84,47.43],[-123.05,47.37],[-123.11,47.39],[-122.95,47.6],[-122.76,47.67],[-122.73,47.74],[-122.62,47.85],[-122.57,47.82],[-122.61,47.95],[-122.53,47.91],[-122.5,47.79],[-122.47,47.76],[-122.56,47.74],[-122.6,47.69],[-122.66,47.73],[-122.59,47.58],[-122.62,47.57],[-122.68,47.65],[-122.7,47.62],[-122.64,47.58],[-122.68,47.53],[-122.55,47.58],[-122.51,47.52],[-122.56,47.39],[-122.54,47.37],[-122.59,47.34],[-122.57,47.26],[-122.69,47.3],[-122.63,47.41],[-122.73,47.34],[-122.75,47.28],[-122.72,47.23],[-122.77,47.17],[-122.81,47.25],[-122.78,47.31],[-122.81,47.4],[-122.85,47.32],[-122.92,47.28],[-122.97,47.18],[-123.08,47.13],[-123.02,47.13],[-123.08,47.1],[-122.93,47.17],[-123.01,47.08],[-122.94,47.13],[-122.91,47.05],[-122.9,47.13],[-122.85,47.16],[-122.86,47.13],[-122.82,47.17],[-122.72,47.09],[-122.57,47.21],[-122.54,47.32],[-122.43,47.27],[-122.4,47.28],[-122.42,47.32],[-122.33,47.36],[-122.41,47.58],[-122.38,47.6],[-122.35,47.56],[-122.34,47.6],[-122.43,47.66],[-122.38,47.72],[-122.4,47.8],[-122.32,47.94],[-122.21,47.99],[-122.19,48.03],[-122.34,48.09],[-122.38,48.21],[-122.44,48.23],[-122.47,48.18],[-122.35,48.05],[-122.51,48.15],[-122.53,48.25],[-122.45,48.26],[-122.4,48.23],[-122.39,48.3],[-122.53,48.38],[-122.56,48.43],[-122.65,48.4],[-122.68,48.43],[-122.66,48.45],[-122.7,48.5],[-122.63,48.52],[-122.58,48.46],[-122.57,48.49],[-122.48,48.46],[-122.5,48.54],[-122.57,48.59],[-122.47,48.55],[-122.44,48.58],[-122.53,48.69],[-122.51,48.76],[-122.58,48.78],[-122.66,48.72],[-122.66,48.78],[-122.7,48.79],[-122.7,48.83],[-122.77,48.87],[-122.75,48.92],[-122.81,48.94],[-122.8,48.96],[-122.73,48.96],[-122.74,48.98],[-122.78,49.02],[-122.85,49.02],[-122.87,49.08],[-123.03,49.05],[-123.03,48.99],[-123.09,48.97],[-123.14,49.06],[-123.04,49.15],[-123.12,49.12],[-123.21,49.13],[-123.2,49.21],[-123.14,49.2],[-123.25,49.27],[-123.14,49.28],[-123.16,49.3],[-123.14,49.31],[-122.96,49.28],[-122.89,49.33],[-122.86,49.45],[-122.94,49.33],[-123.02,49.31],[-123.27,49.34],[-123.29,49.37],[-123.25,49.41],[-123.25,49.52],[-123.21,49.65],[-123.15,49.69],[-123.17,49.7],[-123.25,49.66],[-123.26,49.59],[-123.5,49.51],[-123.47,49.44],[-123.52,49.39],[-123.89,49.48],[-124.06,49.63],[-124.06,49.68],[-124.02,49.73],[-123.94,49.74],[-123.83,49.63],[-123.78,49.51],[-123.76,49.61],[-123.59,49.65],[-123.53,49.7],[-123.8,49.64],[-123.93,49.76],[-123.88,49.9],[-123.94,49.95],[-123.95,49.99],[-123.81,50.04],[-123.76,50.1],[-123.99,50.22],[-123.81,50.1],[-123.99,50.01],[-123.99,49.93],[-123.91,49.87],[-123.94,49.83],[-124.0,49.81],[-124.04,49.92],[-124.08,49.87],[-124.05,49.84],[-124.1,49.8],[-124.27,49.77],[-124.28,49.75],[-124.43,49.77],[-124.51,49.8],[-124.53,49.84],[-124.73,49.95],[-124.82,50.04],[-124.82,50.07],[-124.69,49.99],[-124.7,50.04],[-124.67,50.08],[-124.7,50.1],[-124.63,50.17],[-124.6,50.24],[-124.71,50.33],[-124.64,50.4],[-117.6,50.4],[-117.6,41.8],[-124.24,41.8],[-124.2,41.96],[-124.22,42.01]],[[-122.86,47.18],[-122.92,47.24],[-122.91,47.28],[-122.85,47.3],[-122.86,47.18]],[[-122.47,47.34],[-122.45,47.4],[-122.5,47.33],[-122.53,47.36],[-122.51,47.46],[-122.46,47.5],[-122.42,47.41],[-122.37,47.38],[-122.47,47.34]],[[-122.48,47.59],[-122.58,47.6],[-122.55,47.72],[-122.51,47.7],[-122.48,47.59]],[[-122.38,47.91],[-122.44,47.91],[-122.48,47.99],[-122.52,47.97],[-122.56,47.99],[-122.61,48.08],[-122.61,48.15],[-122.67,48.15],[-122.74,48.21],[-122.75,48.25],[-122.66,48.38],[-122.6,48.4],[-122.52,48.29],[-122.59,48.31],[-122.65,48.25],[-122.72,48.23],[-122.58,48.19],[-122.54,48.01],[-122.51,48.09],[-122.38,48.02],[-122.35,47.95],[-122.38,47.91]],[[-122.81,48.43],[-122.89,48.42],[-122.94,48.46],[-122.89,48.56],[-122.81,48.43]],[[-122.97,48.45],[-123.14,48.5],[-123.18,48.6],[-123.13,48.62],[-122.98,48.53],[-123.02,48.5],[-122.97,48.45]],[[-122.82,48.61],[-122.9,48.7],[-122.91,48.66],[-122.87,48.59],[-122.93,48.59],[-122.98,48.64],[-123.0,48.6],[-123.03,48.64],[-122.93,48.71],[-122.86,48.71],[-122.75,48.66],[-122.82,48.61]],[[-123.16,48.76],[-123.22,48.83],[-123.04,48.78],[-123.16,48.76]]];
const COUNTRY_BORDER = [[[-124.76,48.49],[-124.0,48.28],[-123.58,48.21],[-123.27,48.27],[-123.12,48.41],[-123.18,48.47],[-123.26,48.68],[-123.0,48.76],[-123.0,48.78],[-123.0,48.81],[-123.31,48.99]],[[-123.03,48.99],[-122.75,48.99]],[[-123.31,48.99],[-123.09,48.99]],[[-122.75,48.99],[-117.6,48.99]],[[-123.09,48.99],[-123.03,48.99]]];
const STATE_BORDERS = [[[-122.59,45.61],[-122.74,45.66],[-122.8,45.96],[-122.89,46.09],[-123.11,46.19]],[[-117.6,46.0],[-119.0,46.0],[-119.09,45.95],[-119.48,45.93]],[[-119.55,45.93],[-119.66,45.87],[-119.93,45.84],[-120.25,45.74]],[[-120.47,45.71],[-120.62,45.73]],[[-120.62,45.73],[-120.9,45.64]],[[-121.16,45.62],[-121.22,45.7],[-121.57,45.73]],[[-121.57,45.73],[-121.72,45.71]],[[-121.79,45.72],[-122.26,45.57]],[[-122.26,45.57],[-122.56,45.62]],[[-120.0,42.0],[-124.22,42.0]],[[-117.6,42.0],[-120.0,42.0]],[[-123.18,46.18],[-123.37,46.15],[-123.47,46.27],[-123.74,46.27],[-123.87,46.23],[-124.03,46.3],[-124.03,46.26],[-124.09,46.26]]];

function GeographicBackdrop() {
  const xScale = useXScale();
  const yScale = useYScale();
  if (!xScale || !yScale) return null;

  const project = ([lon, lat]: number[]) => `${xScale(lon)},${yScale(lat)}`;
  const left = xScale(LON_RANGE[0]);
  const right = xScale(LON_RANGE[1]);
  const top = yScale(LAT_RANGE[1]);
  const bottom = yScale(LAT_RANGE[0]);
  const line = { fill: "none", stroke: t.inkSoft, strokeDasharray: "6 4", opacity: 0.5 };

  return (
    <g pointerEvents="none">
      <clipPath id="map-plot-area">
        <rect x={left} y={top} width={right - left} height={bottom - top} />
      </clipPath>
      <g clipPath="url(#map-plot-area)">
        <rect x={left} y={top} width={right - left} height={bottom - top} fill={t.inkSoft} opacity={0.1} />
        {LAND.map((ring, i) => (
          <polygon
            key={`land-${i}`}
            points={ring.map(project).join(" ")}
            fill={t.pageBg}
            stroke={t.inkSoft}
            strokeWidth={1}
            strokeOpacity={0.45}
          />
        ))}
        {STATE_BORDERS.map((path, i) => (
          <polyline key={`state-${i}`} points={path.map(project).join(" ")} strokeWidth={1.25} {...line} />
        ))}
        {COUNTRY_BORDER.map((path, i) => (
          <polyline key={`country-${i}`} points={path.map(project).join(" ")} strokeWidth={1.75} {...line} />
        ))}
      </g>
    </g>
  );
}

function ClusterCountLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  if (!xScale || !yScale) return null;

  return (
    <g pointerEvents="none">
      {[...smallClusters, ...largeClusters].map((c) => (
        <text
          key={c.id}
          x={xScale(c.x)}
          y={yScale(c.y)}
          fontSize={c.count > 6 ? 16 : 13}
          fontWeight={700}
          fill={countInk[c.z]}
          textAnchor="middle"
          dominantBaseline="central"
        >
          {c.count}
        </text>
      ))}
    </g>
  );
}

// Tooltip text: store count, place with one decimal, dominant format
const formatCluster = (point: any) =>
  `${point.count} ${point.count === 1 ? "store" : "stores"} · ${point.y.toFixed(1)}°N, ${Math.abs(point.x).toFixed(1)}°W · mostly ${point.z}`;

export default function Chart() {
  return (
    <div style={{ width, height, backgroundColor: t.pageBg }}>
      <div
        style={{
          height: TITLE_HEIGHT,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: titleFontSize,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsContainer
        width={width}
        height={height - TITLE_HEIGHT - LEGEND_HEIGHT}
        margin={MARGIN}
        series={[
          {
            type: "scatter",
            id: "individual",
            data: individualStores,
            label: "Single location",
            markerSize: MARKER_SIZE.single,
            zAxisId: "category",
            valueFormatter: formatCluster,
          },
          {
            type: "scatter",
            id: "small-cluster",
            data: smallClusters,
            label: "Small cluster (2–6 stores)",
            markerSize: MARKER_SIZE.small,
            zAxisId: "category",
            valueFormatter: formatCluster,
          },
          {
            type: "scatter",
            id: "large-cluster",
            data: largeClusters,
            label: "Large cluster (7+ stores)",
            markerSize: MARKER_SIZE.large,
            zAxisId: "category",
            valueFormatter: formatCluster,
          },
        ]}
        zAxis={[
          {
            id: "category",
            colorMap: { type: "ordinal", values: categories, colors: categoryColors },
          },
        ]}
        xAxis={[
          {
            scaleType: "linear",
            min: LON_RANGE[0],
            max: LON_RANGE[1],
            tickMinStep: 1,
            height: X_AXIS_HEIGHT,
            label: LON,
            valueFormatter: (v: number) => `${Math.abs(v).toFixed(0)}°${v < 0 ? "W" : "E"}`,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            scaleType: "linear",
            min: LAT_RANGE[0],
            max: LAT_RANGE[1],
            tickMinStep: 1,
            width: Y_AXIS_WIDTH,
            label: LAT,
            valueFormatter: (v: number) => `${Math.abs(v).toFixed(0)}°${v < 0 ? "S" : "N"}`,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
        }}
      >
        <GeographicBackdrop />
        <ChartsGrid horizontal vertical />
        <ScatterPlot skipAnimation />
        <ClusterCountLabels />
        <ChartsXAxis />
        <ChartsYAxis />
        <ChartsTooltip trigger="item" />
      </ChartsContainer>
      <div
        style={{
          height: LEGEND_HEIGHT,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 36,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <span style={{ fontSize: 14, color: t.inkSoft }}>{CATEGORY}:</span>
          {categories.map((cat, i) => (
            <div key={cat} style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <span
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: "50%",
                  backgroundColor: categoryColors[i],
                  flexShrink: 0,
                }}
              />
              <span style={{ fontSize: 14, color: t.ink }}>{cat}</span>
            </div>
          ))}
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <span style={{ fontSize: 14, color: t.inkSoft }}>Cluster size:</span>
          {SIZE_LEGEND.map((entry) => (
            <div key={entry.label} style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <span
                style={{
                  width: entry.diameter,
                  height: entry.diameter,
                  borderRadius: "50%",
                  backgroundColor: t.inkSoft,
                  opacity: 0.55,
                  flexShrink: 0,
                }}
              />
              <span style={{ fontSize: 14, color: t.ink }}>{entry.label}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
