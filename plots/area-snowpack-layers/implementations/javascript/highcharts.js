// anyplot.ai
// area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const STATION = "Hornegg ice patch, 2,650 m";
// Grain types of the International Classification for Seasonal Snow on the Ground:
// code and Imprint color, as close to the convention's colors as the palette allows
const GRAIN_STYLE = {
  "New snow": ["PP", t.palette[0]],
  "Rounded grains": ["RG", t.palette[3]],
  "Faceted crystals": ["FC", t.palette[5]],
  "Depth hoar": ["DH", t.palette[2]],
  "Surface hoar": ["SH", t.palette[1]],
  "Melt forms": ["MF", t.palette[4]],
};
const SURFACE_HOAR = "Surface hoar";

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const LAYER = "Layer"; // role: layer
const LAYER_BOTTOM = "Layer bottom (cm)"; // role: layer_bottom_cm
const LAYER_TOP = "Layer top (cm)"; // role: layer_top_cm
const GRAIN = "Grain type"; // role: grain_type

// Data: replace this block with your own records, one object per row and date
const data = (() => {
  // A small snowpack model: each layer keeps its mass per area (kg/m², = mm water)
  // until it melts, its density rises as it settles, thickness = mass / density
  let seed = 11;
  const rand = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  const start = Date.UTC(2024, 10, 1);
  const dayMs = 86400000;
  // [day after 1 Nov, water equivalent (mm), grain type at formation]
  const snowfalls = [
    [17, 21, "New snow"], [25, 12, "New snow"], [35, 27, "New snow"], [44, 15, "New snow"],
    [56, 33, "New snow"], [63, 22, "New snow"], [69, 2.0, "Surface hoar"], [72, 40, "New snow"],
    [84, 26, "New snow"], [96, 44, "New snow"], [108, 20, "New snow"], [119, 37, "New snow"],
    [130, 29, "New snow"], [141, 24, "New snow"], [156, 17, "New snow"], [171, 10, "New snow"],
  ];
  const meltStart = 147;
  const maxDensity = { "New snow": 380, "Rounded grains": 380, "Faceted crystals": 300, "Depth hoar": 300, "Surface hoar": 150, "Melt forms": 520 };
  const layers = [];
  const rows = [];
  let formed = 0;
  for (let day = 0; day <= 211; day++) {
    for (const [d, swe, grain] of snowfalls.filter(([d]) => d === day)) {
      const density = grain === SURFACE_HOAR ? 105 : 70 + 40 * rand();
      layers.push({ id: ++formed, mass: swe, density, grain, born: day, facetedSince: null });
    }
    let height = layers.reduce((s, l) => s + (100 * l.mass) / l.density, 0);
    // settling under the load of the layers above, and metamorphism of the grains
    let load = 0;
    let top = height;
    for (let i = layers.length - 1; i >= 0; i--) {
      const l = layers[i];
      // the load on a layer is the mass of the snow above it, never of the snow below
      top -= (100 * l.mass) / l.density;
      const age = day - l.born;
      const rate = l.grain === "Melt forms" ? 0.05 : ["Faceted crystals", "Depth hoar", "Surface hoar"].includes(l.grain) ? 0.012 : 0.035;
      l.density += Math.max(0, rate * (maxDensity[l.grain] - l.density) * (1 + load / 60));
      const nearGround = top < 25 && height < 55;
      if ((l.grain === "New snow" || l.grain === "Rounded grains") && nearGround && age >= 4 && day < meltStart) {
        l.grain = "Faceted crystals";
        l.facetedSince = day;
      } else if (l.grain === "New snow" && age >= 6) {
        l.grain = "Rounded grains";
      } else if (l.grain === "Faceted crystals" && day - l.facetedSince >= 24 && height < 90) {
        l.grain = "Depth hoar";
      }
      const wetFront = 3.2 * (day - meltStart);
      if (day >= meltStart && top + (100 * l.mass) / l.density > height - wetFront && age >= 3) l.grain = "Melt forms";
      load += l.mass;
    }
    // spring melt removes mass from the top of the pack
    let melt = day >= meltStart ? (0.3 + 0.1 * rand()) * (day - meltStart) : 0;
    while (melt > 0 && layers.length) {
      const l = layers[layers.length - 1];
      const taken = Math.min(melt, l.mass);
      l.mass -= taken;
      melt -= taken;
      if ((100 * l.mass) / l.density < 0.3) layers.pop();
    }
    if (!layers.length) continue;
    let edge = 0;
    for (const l of layers) {
      // edges in whole hundredths of a centimeter, so a settling layer never reads thicker
      const thickness = Math.floor((10000 * l.mass) / l.density);
      rows.push({
        [DATE]: new Date(start + day * dayMs).toISOString().slice(0, 10),
        [LAYER]: l.id,
        [LAYER_BOTTOM]: edge / 100,
        [LAYER_TOP]: (edge + thickness) / 100,
        [GRAIN]: l.grain,
      });
      edge += thickness;
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null && d[LAYER] != null && Number.isFinite(d[LAYER_TOP]));
const ms = (d) => new Date(d[DATE]).getTime();
const dates = [...new Set(rows.map(ms))].sort((a, b) => a - b);
const step = Math.min(...dates.slice(1).map((x, i) => x - dates[i]), 86400000);
// a profile holds until the next profile date, or one step when the next date has no snow
const holdUntil = (x) => {
  const next = dates[dates.indexOf(x) + 1];
  return next !== undefined && next - x <= 2 * step ? next : x + step;
};
const stepPath = (points) =>
  points.flatMap((p, i) => {
    const end = holdUntil(p.x);
    const nextX = points[i + 1]?.x;
    return nextX === end ? [p] : [p, { ...p, x: end }, null];
  });

const grains = [...new Set(rows.map((d) => d[GRAIN]))];
const grainOrder = [...Object.keys(GRAIN_STYLE).filter((g) => grains.includes(g)), ...grains.filter((g) => !(g in GRAIN_STYLE))];
const spare = t.palette.filter((c) => !Object.values(GRAIN_STYLE).some(([, col]) => col === c));
const grainColor = (g) => GRAIN_STYLE[g]?.[1] ?? spare[grainOrder.filter((x) => !(x in GRAIN_STYLE)).indexOf(g)] ?? t.inkSoft;
const grainName = (g) => (g == null ? "Unknown" : GRAIN_STYLE[g] ? `${g} (${GRAIN_STYLE[g][0]})` : String(g));

// one area per layer, filled from its top edge down to the ground and painted from the
// highest layer down, so each layer shows between its bottom and top edge
const layerIds = [...new Set(rows.map((d) => d[LAYER]))].sort((a, b) => b - a);
const layerSeries = layerIds.map((id) => {
  const pts = rows
    .filter((d) => d[LAYER] === id)
    .sort((a, b) => ms(a) - ms(b))
    .map((d) => ({ x: ms(d), y: d[LAYER_TOP], bottom: d[LAYER_BOTTOM], grain: grainName(d[GRAIN]), g: d[GRAIN] }));
  const zones = pts
    .filter((p, i) => i > 0 && p.g !== pts[i - 1].g)
    .map((p) => ({ value: p.x, fillColor: grainColor(pts[pts.indexOf(p) - 1].g), color: t.grid }));
  zones.push({ fillColor: grainColor(pts[pts.length - 1].g), color: t.grid });
  return {
    type: "area",
    name: `${LAYER} ${id}`,
    data: stepPath(pts),
    zoneAxis: "x",
    zones,
    showInLegend: false,
  };
});

const heights = dates.map((x) => ({ x, y: Math.max(...rows.filter((d) => ms(d) === x).map((d) => d[LAYER_TOP])) }));
const maxHeight = Math.max(...heights.map((p) => p.y));

// surface hoar label: the first surface-hoar layer, followed from the date it was buried
const shRows = rows.filter((d) => d[GRAIN] === SURFACE_HOAR);
const shLayer = shRows.length ? Math.min(...shRows.map((d) => d[LAYER])) : null;
const shPts = rows.filter((d) => d[LAYER] === shLayer && d[GRAIN] === SURFACE_HOAR).sort((a, b) => ms(a) - ms(b));
const buried = shPts.find((p) => rows.some((d) => ms(d) === ms(p) && d[LAYER] > shLayer));
const labelSeries = [];
if (buried) {
  const later = shPts.filter((p) => ms(p) >= ms(buried));
  // the date farthest from any snowfall, so the leader line meets the outline mid-hold between two steps
  const jumps = heights.filter((p, i) => i > 0 && p.y - heights[i - 1].y > 2).map((p) => p.x);
  const gap = (p) => Math.min(...jumps.map((j) => Math.abs(ms(p) - j)));
  const target = later.slice(0, Math.ceil(later.length * 0.6)).reduce((best, p) => (gap(p) > gap(best) ? p : best));
  const x = ms(target);
  const window = (dates[dates.length - 1] - dates[0]) * 0.05;
  const localTop = Math.max(...heights.filter((p) => Math.abs(p.x - x) <= window).map((p) => p.y));
  labelSeries.push({
    type: "line",
    name: "Surface hoar label",
    data: [
      {
        x,
        y: localTop + maxHeight * 0.14,
        dataLabels: {
          enabled: true,
          format: `${SURFACE_HOAR}, buried ${Highcharts.dateFormat("%e %b", ms(buried)).trim()}`,
          y: -6,
          style: { color: t.ink, fontSize: "15px", fontWeight: "600", textOutline: "none" },
          backgroundColor: t.elevatedBg,
          borderColor: t.inkSoft,
          borderWidth: 1,
          borderRadius: 3,
          padding: 6,
        },
      },
      { x, y: (target[LAYER_BOTTOM] + target[LAYER_TOP]) / 2 },
    ],
    color: t.ink,
    lineWidth: 1.5,
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: false,
    zIndex: 10,
  });
}

const first = new Date(dates[0]);
const last = new Date(dates[dates.length - 1]);
const winter = first.getUTCFullYear() === last.getUTCFullYear() ? `${first.getUTCFullYear()}` : `${first.getUTCFullYear()}/${String(last.getUTCFullYear()).slice(2)}`;
const title = `${STATION} · Winter ${winter} · area-snowpack-layers · javascript · highcharts · anyplot.ai`;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" }, spacing: [20, 24, 20, 20] },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: title,
    style: { color: t.ink, fontSize: `${Math.max(15, Math.round((22 * 67) / Math.max(67, title.length)))}px`, fontWeight: "600" },
  },
  subtitle: {
    text: "Simulated daily snow profiles: each band is one snowfall, colored by its grain type",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "datetime",
    min: Date.UTC(first.getUTCFullYear(), first.getUTCMonth(), 1),
    max: Date.UTC(last.getUTCFullYear(), last.getUTCMonth() + 1, 1),
    units: [["month", [1]]],
    title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { format: "{value:%b %Y}", style: { color: t.inkSoft, fontSize: "14px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
  },
  yAxis: {
    min: 0,
    title: { text: "Height above ground (cm)", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    lineWidth: 1,
  },
  legend: {
    layout: "vertical",
    align: "right",
    verticalAlign: "middle",
    title: { text: GRAIN, style: { color: t.ink, fontSize: "16px", fontWeight: "600" } },
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
    itemMarginBottom: 6,
    symbolHeight: 14,
    symbolWidth: 22,
    symbolRadius: 2,
  },
  tooltip: {
    headerFormat: "<b>{point.key}</b><br>",
    pointFormat: "{series.name}: {point.grain}<br>{point.bottom} – {point.y} cm",
    xDateFormat: "%e %b %Y",
  },
  plotOptions: {
    series: { animation: false, step: "left", states: { inactive: { enabled: false } } },
    area: { threshold: 0, lineWidth: 0.6, fillOpacity: 1, marker: { enabled: false } },
  },
  series: [
    ...layerSeries,
    ...grainOrder.map((g) => ({
      type: "area",
      name: grainName(g),
      color: grainColor(g),
      data: [],
      legendSymbol: "rectangle",
    })),
    {
      type: "line",
      name: "Snow height",
      // starts at the ground, so the outline rises along the first snowfall's edge
      data: [{ x: heights[0].x, y: 0 }, ...stepPath(heights)],
      color: t.ink,
      lineWidth: 2.5,
      marker: { enabled: false },
      zIndex: 5,
      tooltip: { pointFormat: "Snow height: {point.y} cm" },
    },
    ...labelSeries,
  ],
});
