// anyplot.ai
// choropleth-basic: Choropleth Map with Regional Coloring
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
// ANYPLOT_TOKENS has no "muted" entry — derive it the same way the Python/R
// implementations do (default-style-guide.md "Theme-adaptive Chrome").
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F";

// --- Data: renewable electricity share (%) by U.S. state -------------------
// No real GeoJSON boundaries are available offline, so states are laid out as
// a tile-grid cartogram (a standard choropleth variant that keeps every state
// equally legible regardless of its real land area). A small fixed-seed LCG
// stands in for Math.random(), which is not reproducible in the browser.
let seed = 42;
function nextRandom() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

// [abbr, full name, grid row (0 = north), grid col (0 = west)]
const STATE_GRID = [
  ["AK", "Alaska", 0, 0], ["ME", "Maine", 0, 12],
  ["WA", "Washington", 1, 1], ["ID", "Idaho", 1, 2], ["MT", "Montana", 1, 3],
  ["ND", "North Dakota", 1, 4], ["MN", "Minnesota", 1, 5], ["WI", "Wisconsin", 1, 6],
  ["MI", "Michigan", 1, 7], ["NY", "New York", 1, 9], ["VT", "Vermont", 1, 10], ["NH", "New Hampshire", 1, 11],
  ["OR", "Oregon", 2, 1], ["NV", "Nevada", 2, 2], ["WY", "Wyoming", 2, 3],
  ["SD", "South Dakota", 2, 4], ["IA", "Iowa", 2, 5], ["IL", "Illinois", 2, 6],
  ["IN", "Indiana", 2, 7], ["OH", "Ohio", 2, 8], ["PA", "Pennsylvania", 2, 9],
  ["MA", "Massachusetts", 2, 10], ["RI", "Rhode Island", 2, 11],
  ["CA", "California", 3, 1], ["UT", "Utah", 3, 2], ["CO", "Colorado", 3, 3],
  ["NE", "Nebraska", 3, 4], ["MO", "Missouri", 3, 5], ["KY", "Kentucky", 3, 6],
  ["WV", "West Virginia", 3, 7], ["VA", "Virginia", 3, 8], ["MD", "Maryland", 3, 9],
  ["NJ", "New Jersey", 3, 10], ["CT", "Connecticut", 3, 11],
  ["AZ", "Arizona", 4, 2], ["NM", "New Mexico", 4, 3], ["KS", "Kansas", 4, 4],
  ["AR", "Arkansas", 4, 5], ["TN", "Tennessee", 4, 6], ["NC", "North Carolina", 4, 7],
  ["SC", "South Carolina", 4, 8], ["DE", "Delaware", 4, 9], ["DC", "District of Columbia", 4, 10],
  ["OK", "Oklahoma", 5, 4], ["MS", "Mississippi", 5, 5], ["AL", "Alabama", 5, 6], ["GA", "Georgia", 5, 7],
  ["TX", "Texas", 6, 3], ["LA", "Louisiana", 6, 5],
  ["FL", "Florida", 7, 7], ["HI", "Hawaii", 7, 0],
];

// A handful of states report no data this cycle -> rendered as muted gray.
const NO_DATA = new Set(["RI", "DE", "WV"]);

// The south/west "renewable potential" trend now dominates the per-state
// noise (boost spans ~0-46 vs. +/-9 of random jitter), so the tile colors
// visibly cluster warm-toward-blue in the south/west and cool-toward-green
// in the northeast rather than reading as random.
const stateValues = {};
STATE_GRID.forEach(([abbr, , row, col]) => {
  if (NO_DATA.has(abbr)) return;
  const southwestBoost = (12 - col) * 1.9 + row * 3.4; // more solar/wind potential toward the south/west
  const jitter = (nextRandom() - 0.5) * 18; // +/-9 points of per-state noise
  const value = 14 + southwestBoost + jitter;
  stateValues[abbr] = Math.round(Math.max(10, Math.min(value, 78)) * 10) / 10;
});

// --- Build a tile-grid GeoJSON: one padded square polygon per state --------
const PAD = 0.08;
const features = STATE_GRID.map(([abbr, , row, col]) => ({
  type: "Feature",
  properties: { name: abbr },
  geometry: {
    type: "Polygon",
    coordinates: [[
      [col + PAD, -row - 1 + PAD],
      [col + 1 - PAD, -row - 1 + PAD],
      [col + 1 - PAD, -row - PAD],
      [col + PAD, -row - PAD],
      [col + PAD, -row - 1 + PAD],
    ]],
  },
}));
echarts.registerMap("usStateTileGrid", { type: "FeatureCollection", features });

const values = Object.values(stateValues);
const minValue = Math.min(...values);
const maxValue = Math.max(...values);

// Imprint sequential ramp for colored fields (theme stops), sampled at 256 even
// steps because visualMap takes evenly spaced colors only.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const seqRamp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "choropleth-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => (NO_DATA.has(p.name) ? `${p.name}: no data` : `${p.name}: ${p.value}%`),
  },
  visualMap: {
    type: "continuous",
    min: minValue,
    max: maxValue,
    calculable: false,
    orient: "horizontal",
    left: "center",
    bottom: 24,
    itemWidth: 18,
    itemHeight: 260,
    inRange: { color: seqRamp },
    text: [`${maxValue}%`, `${minValue}%`],
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  series: [
    {
      type: "map",
      map: "usStateTileGrid",
      roam: false,
      layoutCenter: ["50%", "52%"],
      layoutSize: "92%",
      // NaN values fall outside visualMap's dimension and paint with this
      // fallback instead of the sequential ramp — the "gray" missing-data
      // treatment the spec calls for.
      itemStyle: {
        areaColor: MUTED,
        borderColor: t.pageBg,
        borderWidth: 3,
      },
      label: {
        show: true,
        color: "#FFFDF6",
        fontSize: 13,
        fontWeight: "bold",
      },
      data: STATE_GRID.map(([abbr]) => {
        if (NO_DATA.has(abbr)) return { name: abbr, value: NaN, label: { color: t.theme === "light" ? "#FFFDF6" : "#1A1A17" } };
        // Label ink follows the tile fill's luminance so it stays readable on pale and dark tiles.
        const fill = seqRamp[Math.round(((stateValues[abbr] - minValue) / (maxValue - minValue)) * 255)];
        const [r, g, b] = [1, 3, 5].map((k) => parseInt(fill.slice(k, k + 2), 16));
        const light = 0.299 * r + 0.587 * g + 0.114 * b > 150;
        return { name: abbr, value: stateValues[abbr], label: { color: light ? "#1A1A17" : "#FFFDF6" } };
      }),
    },
  ],
});
