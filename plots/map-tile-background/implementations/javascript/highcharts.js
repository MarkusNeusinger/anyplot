// anyplot.ai
// map-tile-background: Map with Tile Background
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const DARK = t.theme === "dark";

// Street style: a light, pale-land look on the light page, a dark-land look on the dark page
const TILE = DARK
  ? { land: "#20201D", water: "#1E2B38", park: "#25301F", casing: "#2E2E2A", street: "#3B3B36" }
  : { land: "#EEEBE2", water: "#B7D0DD", park: "#D3E3C3", casing: "#D6D1C4", street: "#FFFFFF" };

// Web Mercator: lon/lat → world pixels at zoom 0 (256 px tiles, y grows southward)
const mercX = (lon) => ((lon + 180) / 360) * 256;
const mercY = (lat) => {
  const phi = (lat * Math.PI) / 180;
  return ((1 - Math.log(Math.tan(phi) + 1 / Math.cos(phi)) / Math.PI) / 2) * 256;
};
const toPath = (lines) => lines.flatMap((line) => [...line.map(([lat, lon]) => [mercX(lon), mercY(lat)]), null]);

// Constants: the street layer of central Paris, drawn in code with no map provider ([lat, lon] vertices)
const SEINE = [
  [[48.8170, 2.4050], [48.8245, 2.3930], [48.8325, 2.3830], [48.8380, 2.3770], [48.8445, 2.3655],
   [48.8510, 2.3605], [48.8525, 2.3570], [48.8546, 2.3550], [48.8558, 2.3490], [48.8571, 2.3414],
   [48.8583, 2.3375], [48.8603, 2.3291], [48.8632, 2.3194], [48.8637, 2.3136], [48.8636, 2.3016],
   [48.8600, 2.2930], [48.8556, 2.2876], [48.8505, 2.2806], [48.8466, 2.2759], [48.8395, 2.2700],
   [48.8320, 2.2620], [48.8270, 2.2520], [48.8300, 2.2380]],
  [[48.8510, 2.3605], [48.8505, 2.3550], [48.8515, 2.3520], [48.8524, 2.3486], [48.8535, 2.3440],
   [48.8560, 2.3400], [48.8571, 2.3414]],
];
const CANAL = [[[48.8530, 2.3690], [48.8640, 2.3660], [48.8720, 2.3640], [48.8800, 2.3700], [48.8880, 2.3760]]];
const PARKS = [
  [[48.8556, 2.2986], [48.8527, 2.3030]],
  [[48.8636, 2.3250], [48.8606, 2.3330]],
  [[48.8478, 2.3340], [48.8448, 2.3385]],
  [[48.8448, 2.3575], [48.8425, 2.3625]],
  [[48.8805, 2.3080], [48.8790, 2.3100]],
  [[48.8815, 2.3800], [48.8790, 2.3850]],
  [[48.8700, 2.2510], [48.8480, 2.2560]],
  [[48.8236, 2.3360], [48.8205, 2.3395]],
  [[48.8625, 2.3905], [48.8595, 2.3975]],
  [[48.8395, 2.3245], [48.8375, 2.3290]],
  [[48.8880, 2.3290], [48.8865, 2.3330]],
  [[48.8670, 2.3110], [48.8660, 2.3190]],
  [[48.8610, 2.3135], [48.8575, 2.3135]],
  [[48.8405, 2.2780], [48.8385, 2.2830]],
];
const STREETS = [
  [[48.8656, 2.3212], [48.8690, 2.3105], [48.8738, 2.2950], [48.8780, 2.2830], [48.8830, 2.2700]],
  [[48.8738, 2.2950], [48.8630, 2.2875], [48.8580, 2.2780], [48.8520, 2.2680]],
  [[48.8532, 2.3690], [48.8550, 2.3620], [48.8570, 2.3520], [48.8615, 2.3380], [48.8656, 2.3212]],
  [[48.8700, 2.3245], [48.8710, 2.3320], [48.8718, 2.3430], [48.8695, 2.3530], [48.8675, 2.3635], [48.8600, 2.3670], [48.8532, 2.3690]],
  [[48.8505, 2.3595], [48.8500, 2.3480], [48.8530, 2.3390], [48.8540, 2.3335], [48.8560, 2.3255], [48.8610, 2.3185]],
  [[48.8580, 2.3475], [48.8650, 2.3510], [48.8700, 2.3530], [48.8765, 2.3585], [48.8840, 2.3600]],
  [[48.8535, 2.3440], [48.8470, 2.3410], [48.8400, 2.3370], [48.8310, 2.3330], [48.8210, 2.3290]],
  [[48.8540, 2.3335], [48.8480, 2.3280], [48.8435, 2.3225], [48.8350, 2.3270], [48.8260, 2.3240]],
  [[48.8738, 2.2950], [48.8745, 2.3060], [48.8735, 2.3200], [48.8730, 2.3320], [48.8720, 2.3420]],
  [[48.8630, 2.3355], [48.8710, 2.3320], [48.8770, 2.3290], [48.8838, 2.3270]],
  [[48.8838, 2.3100], [48.8838, 2.3270], [48.8840, 2.3400], [48.8830, 2.3500], [48.8830, 2.3700], [48.8790, 2.3850]],
  [[48.8675, 2.3635], [48.8600, 2.3780], [48.8530, 2.3880], [48.8483, 2.3958]],
  [[48.8532, 2.3690], [48.8510, 2.3800], [48.8483, 2.3958], [48.8460, 2.4100]],
  [[48.8420, 2.3650], [48.8370, 2.3610], [48.8310, 2.3555], [48.8290, 2.3420], [48.8340, 2.3320], [48.8395, 2.3240]],
  [[48.8470, 2.3165], [48.8435, 2.3225], [48.8420, 2.3290], [48.8395, 2.3370], [48.8390, 2.3500], [48.8420, 2.3650]],
  [[48.8570, 2.2930], [48.8510, 2.3010], [48.8470, 2.3065], [48.8435, 2.3225]],
  [[48.8610, 2.3185], [48.8556, 2.3125], [48.8510, 2.3100], [48.8470, 2.3165]],
  [[48.8675, 2.3635], [48.8750, 2.3560], [48.8840, 2.3495]],
  [[48.8700, 2.3245], [48.8760, 2.3240], [48.8838, 2.3270]],
  [[48.8656, 2.3212], [48.8580, 2.3160], [48.8556, 2.3125]],
  [[48.8738, 2.3110], [48.8735, 2.3260], [48.8720, 2.3380], [48.8715, 2.3440]],
  [[48.8738, 2.2950], [48.8715, 2.2800], [48.8700, 2.2740]],
  [[48.8738, 2.2950], [48.8650, 2.2900], [48.8630, 2.2875]],
  [[48.8738, 2.2950], [48.8640, 2.2940], [48.8615, 2.2930]],
  [[48.8738, 2.2950], [48.8800, 2.3000], [48.8840, 2.3020]],
  [[48.8700, 2.3245], [48.8790, 2.3110], [48.8850, 2.3010]],
  [[48.8760, 2.3240], [48.8840, 2.3170]],
  [[48.8730, 2.3330], [48.8770, 2.3480], [48.8820, 2.3620], [48.8860, 2.3700]],
  [[48.8840, 2.3495], [48.8910, 2.3490]],
  [[48.8610, 2.3460], [48.8640, 2.3330], [48.8690, 2.3220], [48.8720, 2.3110]],
  [[48.8690, 2.3105], [48.8660, 2.3050]],
  [[48.8480, 2.3330], [48.8430, 2.3180], [48.8370, 2.3020], [48.8320, 2.2880]],
  [[48.8500, 2.3270], [48.8400, 2.3310], [48.8340, 2.3320]],
  [[48.8510, 2.3270], [48.8470, 2.3165]],
  [[48.8556, 2.2876], [48.8500, 2.2950], [48.8470, 2.3065]],
  [[48.8490, 2.2810], [48.8420, 2.2940], [48.8370, 2.3020], [48.8330, 2.3150]],
  [[48.8310, 2.3555], [48.8220, 2.3580]],
  [[48.8270, 2.3420], [48.8280, 2.3600], [48.8310, 2.3750]],
  [[48.8460, 2.3720], [48.8410, 2.3850], [48.8370, 2.3990]],
  [[48.8530, 2.3730], [48.8560, 2.3850], [48.8580, 2.3940]],
  [[48.8640, 2.3660], [48.8665, 2.3780], [48.8690, 2.3870]],
  [[48.8720, 2.3770], [48.8740, 2.3900]],
  [[48.8720, 2.3770], [48.8640, 2.3830], [48.8600, 2.3880]],
  [[48.8500, 2.3480], [48.8440, 2.3520], [48.8390, 2.3500]],
];

// Minor streets: two families of long, continuous streets at right angles with irregular block spacing and
// the odd gap; they end at the Seine, the parks and the Bois de Boulogne, where a street map has no streets
const seeded = (s) => () => ((s = (s * 16807) % 2147483647) / 2147483647);
const rand = seeded(42);
const GRID_CENTER = [48.86, 2.34];
const GRID_ANGLE = 0.45;
const GRID_REACH = 0.125;
const LON_SCALE = Math.cos((48.86 * Math.PI) / 180);
const segDist = ([la, lo], [la1, lo1], [la2, lo2]) => {
  const [px, py, ax, ay, bx, by] = [lo * LON_SCALE, la, lo1 * LON_SCALE, la1, lo2 * LON_SCALE, la2];
  const len2 = (bx - ax) ** 2 + (by - ay) ** 2;
  const u = len2 ? Math.min(Math.max(((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / len2, 0), 1) : 0;
  return Math.hypot(px - ax - u * (bx - ax), py - ay - u * (by - ay));
};
const nearLines = (pt, lines, reach) =>
  lines.some((line) => line.slice(1).some((v, i) => segDist(pt, line[i], v) < reach));
const noStreet = (pt) =>
  nearLines(pt, SEINE, 0.0017) || nearLines(pt, CANAL, 0.0008) || nearLines(pt, PARKS.slice(0, 6).concat(PARKS.slice(7)), 0.0017) ||
  nearLines(pt, [PARKS[6]], 0.0075);
const MINOR = [];
for (const angle of [GRID_ANGLE, GRID_ANGLE + Math.PI / 2]) {
  const [ca, sa] = [Math.cos(angle), Math.sin(angle)];
  for (let off = -GRID_REACH; off <= GRID_REACH; off += 0.0032 + rand() * 0.0042) {
    let run = [];
    for (let along = -GRID_REACH; along <= GRID_REACH; along += 0.0015) {
      const pt = [
        GRID_CENTER[0] + off * ca + along * sa,
        GRID_CENTER[1] + (-off * sa + along * ca) / LON_SCALE,
      ];
      if (noStreet(pt) || rand() < 0.012) {
        if (run.length > 1) MINOR.push(run);
        run = [];
      } else {
        run.push(pt);
      }
    }
    if (run.length > 1) MINOR.push(run);
  }
}
const ATTRIBUTION = "Basemap: schematic streets drawn in code, no map provider";

// Columns: set these to your data's column names
const LAT = "Latitude";  // role: y
const LON = "Longitude";  // role: x
const VISITORS = "Annual visitors (millions)";  // role: value
const LANDMARK = "Landmark";  // role: label

// Data: replace this block with your own records, one object per row (approximate annual visitor counts)
const data = [
  { [LANDMARK]: "Notre-Dame", [LAT]: 48.8530, [LON]: 2.3499, [VISITORS]: 12.0 },
  { [LANDMARK]: "Sacré-Cœur", [LAT]: 48.8867, [LON]: 2.3431, [VISITORS]: 11.0 },
  { [LANDMARK]: "Louvre", [LAT]: 48.8606, [LON]: 2.3376, [VISITORS]: 8.9 },
  { [LANDMARK]: "Eiffel Tower", [LAT]: 48.8584, [LON]: 2.2945, [VISITORS]: 6.3 },
  { [LANDMARK]: "Musée d'Orsay", [LAT]: 48.8600, [LON]: 2.3266, [VISITORS]: 3.9 },
  { [LANDMARK]: "Centre Pompidou", [LAT]: 48.8606, [LON]: 2.3522, [VISITORS]: 3.3 },
  { [LANDMARK]: "Arc de Triomphe", [LAT]: 48.8738, [LON]: 2.2950, [VISITORS]: 1.7 },
  { [LANDMARK]: "Grand Palais", [LAT]: 48.8661, [LON]: 2.3125, [VISITORS]: 1.5 },
  { [LANDMARK]: "Sainte-Chapelle", [LAT]: 48.8554, [LON]: 2.3450, [VISITORS]: 1.3 },
  { [LANDMARK]: "Les Invalides", [LAT]: 48.8556, [LON]: 2.3125, [VISITORS]: 1.2 },
  { [LANDMARK]: "Orangerie", [LAT]: 48.8638, [LON]: 2.3227, [VISITORS]: 1.0 },
  { [LANDMARK]: "Panthéon", [LAT]: 48.8462, [LON]: 2.3464, [VISITORS]: 0.9 },
  { [LANDMARK]: "Palais Garnier", [LAT]: 48.8720, [LON]: 2.3316, [VISITORS]: 0.9 },
  { [LANDMARK]: "Natural History Museum", [LAT]: 48.8422, [LON]: 2.3561, [VISITORS]: 0.9 },
  { [LANDMARK]: "Musée Rodin", [LAT]: 48.8553, [LON]: 2.3159, [VISITORS]: 0.7 },
  { [LANDMARK]: "Tour Montparnasse", [LAT]: 48.8421, [LON]: 2.3219, [VISITORS]: 0.6 },
  { [LANDMARK]: "Catacombs", [LAT]: 48.8338, [LON]: 2.3324, [VISITORS]: 0.55 },
  { [LANDMARK]: "Musée Picasso", [LAT]: 48.8598, [LON]: 2.3625, [VISITORS]: 0.5 },
];

// Plot: reads only data and the constants above
const points = data.filter((d) => d[LAT] != null && d[LON] != null);
const xs = points.map((d) => mercX(d[LON]));
const ys = points.map((d) => mercY(d[LAT]));

// Fit the view to the data bounds with equal scale on both axes, as a slippy map does
const MARGIN = { top: 74, right: 170, bottom: 64, left: 28 };
const plotW = window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right;
const plotH = window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom;
const spanX = Math.max(Math.max(...xs) - Math.min(...xs), 1e-6);
const spanY = Math.max(Math.max(...ys) - Math.min(...ys), 1e-6);
const pxPerUnit = Math.min(plotW / (spanX * 1.18), plotH / (spanY * 1.22));
const centerX = (Math.max(...xs) + Math.min(...xs)) / 2;
const centerY = (Math.max(...ys) + Math.min(...ys)) / 2;
const halfW = plotW / pxPerUnit / 2;
const halfH = plotH / pxPerUnit / 2;

// Marker colour from the value, low → high on the Imprint marks ramp; colorAxis lives in a module the core
// bundle lacks, so the ramp is tweened between the theme's stops with Highcharts' own Color class
const values = points.map((d) => d[VISITORS]).filter((v) => v != null);
const vMin = Math.min(...values);
const vMax = Math.max(...values);
const colorOf = (v) => {
  if (v == null) return t.inkSoft;
  const p = vMax > vMin ? (v - vMin) / (vMax - vMin) : 0.5;
  const i = Math.min(Math.max(t.seqMarks.findIndex(([pos]) => pos >= p), 1), t.seqMarks.length - 1);
  const [[p0, c0], [p1, c1]] = [t.seqMarks[i - 1], t.seqMarks[i]];
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), p1 > p0 ? (p - p0) / (p1 - p0) : 0);
};

// Label placement: try right, left, above, below; keep clear of every marker and every label already placed
const LABEL_SPOTS = [
  { box: (x, y, w) => [x + 12, y - 16, x + 12 + w, y + 2], opts: { align: "left", x: 10, y: 4 } },
  { box: (x, y, w) => [x - 12 - w, y - 16, x - 12, y + 2], opts: { align: "right", x: -10, y: 4 } },
  { box: (x, y, w) => [x - w / 2, y - 36, x + w / 2, y - 16], opts: { align: "center", x: 0, y: -10 } },
  { box: (x, y, w) => [x - w / 2, y + 14, x + w / 2, y + 34], opts: { align: "center", verticalAlign: "top", x: 0, y: 10 } },
];
const screen = points.map((d, i) => [(xs[i] - centerX + halfW) * pxPerUnit, (ys[i] - centerY + halfH) * pxPerUnit]);
const taken = screen.map(([x, y]) => [x - 12, y - 12, x + 12, y + 12]);
const hits = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
const labelOpts = new Array(points.length);
[...points.keys()]
  .sort((a, b) => (points[b][VISITORS] ?? 0) - (points[a][VISITORS] ?? 0))
  .forEach((i) => {
    const [x, y] = screen[i];
    const w = String(points[i][LANDMARK] ?? "").length * 7.6 + 6;
    const spot = LABEL_SPOTS.find((s) => !taken.some((b, j) => j !== i && hits(s.box(x, y, w), b))) ?? LABEL_SPOTS[0];
    taken.push(spot.box(x, y, w));
    labelOpts[i] = spot.opts;
  });

const tileLayer = (name, lines, color, width) => ({
  type: "line",
  name,
  data: toPath(lines),
  color,
  lineWidth: width,
  linecap: "round",
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  cropThreshold: Infinity,
  turboThreshold: 0,
  states: { inactive: { opacity: 1 } },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    plotBackgroundColor: TILE.land,
    plotBorderColor: t.grid,
    plotBorderWidth: 1,
    animation: false,
    margin: [MARGIN.top, MARGIN.right, MARGIN.bottom, MARGIN.left],
    zooming: { type: "xy" },
    panning: { enabled: true, type: "xy" },
    panKey: "shift",
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "map-tile-background · javascript · highcharts · anyplot.ai",
    align: "left",
    x: 20,
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Paris landmarks by annual visitors · schematic street map`,
    align: "left",
    x: 20,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  caption: {
    text: ATTRIBUTION,
    align: "right",
    x: -MARGIN.right + 10,
    style: { color: t.inkSoft, fontSize: "12px" },
  },
  xAxis: {
    min: centerX - halfW,
    max: centerX + halfW,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    visible: false,
  },
  yAxis: {
    min: centerY - halfH,
    max: centerY + halfH,
    reversed: true,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    visible: false,
  },
  legend: {
    layout: "vertical",
    align: "right",
    verticalAlign: "middle",
    x: -6,
    itemMarginBottom: 10,
    symbolHeight: 18,
    title: { text: VISITORS.replace(" (", "<br/>("), style: { color: t.ink, fontSize: "14px", fontWeight: "600" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: `<b>{point.name}</b><br/>${VISITORS}: {point.value}`,
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [
    tileLayer("Minor streets", MINOR, TILE.street, 2),
    tileLayer("Parks", PARKS, TILE.park, 26),
    tileLayer("Water", SEINE, TILE.water, 18),
    tileLayer("Canal", CANAL, TILE.water, 5),
    tileLayer("Street casing", STREETS, TILE.casing, 7),
    tileLayer("Streets", STREETS, TILE.street, 4.5),
    {
      type: "scatter",
      name: "Landmarks",
      showInLegend: false,
      data: points.map((d, i) => ({
        x: xs[i],
        y: ys[i],
        value: d[VISITORS],
        name: d[LANDMARK],
        color: colorOf(d[VISITORS]),
        dataLabels: labelOpts[i],
      })),
      marker: { symbol: "circle", radius: 11, lineWidth: 2, lineColor: DARK ? t.ink : "#FFFFFF" },
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        format: "{point.name}",
        style: {
          color: t.ink,
          fontSize: "13px",
          fontWeight: "600",
          textOutline: `3px ${TILE.land}`,
        },
      },
      zIndex: 5,
    },
    // Legend keys: four values spread over the data range in their ramp colours (no colorAxis legend in core)
    ...[0, 1, 2, 3].map((k) => vMin + ((vMax - vMin) * k) / 3).map((v) => ({
      type: "scatter",
      name: v.toFixed(1),
      data: [],
      color: colorOf(v),
      marker: { symbol: "circle", radius: 9, lineWidth: 2, lineColor: DARK ? t.ink : "#FFFFFF" },
    })),
  ],
});
