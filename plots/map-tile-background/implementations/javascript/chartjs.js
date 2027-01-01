// anyplot.ai
// map-tile-background: Map with Tile Background
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;
const isLight = window.ANYPLOT_THEME === "light";

// Constants: outlines from Natural Earth 1:50m (public domain, naturalearthdata.com), lon/lat:
// land (mainland Australia, Tasmania and the larger islands), lakes (ne_50m_lakes) and the state
// borders (ne_50m_admin_1_states_provinces_lines), simplified to about 650 points in total.
// Context for the markers, not a data series.
const LAND = [
  [[143.18,-11.95],[143.11,-12.3],[143.4,-12.64],[143.59,-13.44],[143.55,-13.74],[143.76,-14.35],[143.96,-14.46],[144.47,-14.23],[144.65,-14.49],[145.29,-14.94],[145.27,-15.48],[145.46,-16.06],[145.43,-16.41],[145.75,-16.88],[145.91,-16.91],[146.13,-17.64],[146.03,-18.27],[146.33,-18.55],[146.3,-18.84],[146.38,-18.98],[147.14,-19.39],[147.42,-19.38],[147.74,-19.77],[148.76,-20.29],[148.88,-20.48],[148.73,-20.47],[148.68,-20.58],[149.2,-21.13],[149.45,-21.58],[149.7,-22.44],[149.82,-22.39],[149.97,-22.55],[149.94,-22.31],[150.02,-22.17],[150.54,-22.56],[150.62,-22.37],[150.76,-22.58],[150.84,-23.46],[151.15,-23.78],[151.83,-24.12],[152.13,-24.6],[152.46,-24.8],[152.65,-25.2],[152.91,-25.43],[152.92,-25.69],[153.16,-25.96],[153.08,-26.3],[153.12,-27.19],[153.58,-28.24],[153.62,-28.67],[153.6,-28.85],[153.35,-29.29],[153.27,-29.89],[153.03,-30.56],[152.94,-31.43],[152.56,-32.05],[152.47,-32.44],[152.14,-32.68],[152.16,-32.76],[151.81,-32.9],[151.43,-33.52],[151.29,-33.58],[151.28,-33.93],[151.12,-34.01],[151.23,-34.03],[150.87,-34.5],[150.8,-35.01],[150.57,-35.21],[150.2,-35.83],[149.96,-36.85],[149.93,-37.53],[149.48,-37.77],[148.26,-37.83],[147.88,-37.93],[146.86,-38.66],[146.22,-38.73],[146.34,-38.89],[146.47,-38.84],[146.48,-39.07],[146.4,-39.15],[146.16,-38.87],[145.94,-38.9],[145.79,-38.67],[145.4,-38.54],[145.54,-38.39],[145.48,-38.24],[145.29,-38.24],[144.96,-38.5],[144.72,-38.34],[144.91,-38.34],[145.12,-38.09],[144.89,-37.9],[144.4,-38.14],[144.67,-38.21],[143.54,-38.82],[142.46,-38.39],[141.73,-38.27],[141.59,-38.39],[141.42,-38.36],[141.01,-38.08],[140.63,-38.03],[140.39,-37.9],[139.78,-37.25],[139.74,-37.06],[139.86,-36.66],[139.73,-36.37],[139.47,-36.01],[138.97,-35.58],[139.18,-35.52],[139.29,-35.61],[139.28,-35.38],[138.52,-35.64],[138.18,-35.61],[138.51,-35.02],[138.49,-34.76],[138.09,-34.17],[137.69,-35.14],[136.88,-35.24],[137.01,-34.92],[137.39,-34.91],[137.49,-34.16],[137.93,-33.58],[137.85,-33.2],[137.99,-33.09],[137.78,-32.58],[137.79,-32.82],[137.44,-33.19],[137.24,-33.63],[136.43,-34.03],[135.89,-34.66],[135.97,-34.98],[135.79,-34.86],[135.65,-34.94],[135.32,-34.64],[135.12,-34.59],[135.22,-34.49],[135.45,-34.58],[135.22,-33.96],[134.89,-33.63],[134.72,-33.26],[134.3,-33.17],[134.1,-32.75],[134.23,-32.73],[134.23,-32.55],[133.67,-32.21],[133.21,-32.18],[132.76,-31.96],[132.21,-32.01],[131.72,-31.7],[131.14,-31.5],[130.78,-31.6],[128.95,-31.7],[127.32,-32.26],[125.92,-32.3],[124.76,-32.88],[124.24,-33.02],[123.65,-33.84],[123.21,-33.99],[122.96,-33.88],[122.15,-33.99],[122.06,-33.87],[121.41,-33.83],[119.85,-33.97],[119.64,-34.1],[119.45,-34.37],[118.9,-34.48],[118.14,-34.99],[117.58,-35.1],[116.52,-34.99],[115.99,-34.8],[115.57,-34.43],[115.01,-34.26],[114.99,-33.52],[115.18,-33.64],[115.36,-33.64],[115.52,-33.53],[115.68,-33.19],[115.62,-32.67],[115.73,-32.4],[115.7,-31.69],[115.08,-30.56],[114.86,-29.14],[114.17,-28.08],[114.03,-27.35],[113.33,-26.42],[113.18,-26.18],[113.3,-26.24],[113.36,-26.08],[113.58,-26.56],[113.73,-26.6],[113.84,-26.5],[113.85,-26.33],[113.59,-26.1],[113.4,-25.71],[113.45,-25.6],[113.71,-25.83],[113.72,-26.13],[113.85,-26.01],[113.99,-26.32],[114.09,-26.39],[114.22,-26.29],[114.21,-25.85],[113.42,-24.44],[113.49,-23.87],[113.76,-23.42],[113.8,-22.91],[113.68,-22.64],[113.96,-21.94],[114.12,-21.83],[114.14,-22.48],[114.38,-22.34],[114.71,-21.82],[115.46,-21.49],[116.01,-21.03],[116.71,-20.65],[117.41,-20.72],[118.2,-20.38],[118.75,-20.26],[119.1,-20],[119.59,-20.04],[120.43,-19.84],[121,-19.6],[121.34,-19.32],[121.83,-18.48],[122.35,-18.11],[122.15,-17.55],[122.26,-17.14],[122.72,-16.79],[122.97,-16.44],[123.56,-17.52],[123.59,-17.03],[123.83,-17.12],[123.87,-16.92],[123.49,-16.49],[123.63,-16.42],[123.61,-16.22],[123.73,-16.19],[123.86,-16.38],[124.04,-16.26],[124.3,-16.39],[124.77,-16.4],[124.4,-16.3],[124.42,-16.13],[124.58,-16.11],[124.65,-15.87],[124.61,-15.82],[124.5,-15.97],[124.38,-15.76],[124.44,-15.49],[124.56,-15.5],[124.69,-15.27],[125.06,-15.44],[125.07,-15.31],[124.91,-15.31],[124.84,-15.16],[125.04,-15],[125.36,-15.12],[125.38,-15.02],[125.24,-14.94],[125.18,-14.71],[125.28,-14.58],[125.58,-14.48],[125.63,-14.26],[125.7,-14.29],[125.66,-14.53],[125.82,-14.47],[125.89,-14.62],[126.02,-14.49],[126.11,-14.11],[126.05,-13.98],[126.18,-14],[126.26,-14.16],[126.4,-14.02],[126.57,-14.16],[126.78,-13.96],[126.78,-13.79],[126.9,-13.74],[127.46,-14.03],[128.2,-14.75],[128.07,-15.33],[128.16,-15.23],[128.25,-15.3],[128.18,-15.04],[128.58,-14.77],[129.06,-14.88],[129.22,-15.16],[129.27,-14.87],[129.46,-14.93],[129.63,-15.14],[129.64,-14.85],[129.85,-14.83],[129.6,-14.65],[129.7,-14.56],[129.38,-14.39],[129.71,-13.98],[129.84,-13.57],[130.26,-13.3],[130.13,-13.15],[130.17,-12.96],[130.32,-12.88],[130.4,-12.69],[130.62,-12.65],[130.62,-12.43],[130.87,-12.56],[130.87,-12.37],[131.02,-12.34],[131.02,-12.21],[131.22,-12.18],[131.29,-12.07],[131.44,-12.28],[132.06,-12.28],[132.25,-12.19],[132.41,-12.3],[132.51,-12.13],[132.71,-12.12],[132.63,-12.04],[132.67,-11.65],[132.48,-11.49],[132.07,-11.47],[131.82,-11.3],[131.96,-11.18],[132.16,-11.31],[132.33,-11.22],[132.68,-11.51],[132.96,-11.41],[133.19,-11.71],[133.9,-11.83],[134.42,-12.05],[134.73,-11.98],[135.03,-12.19],[135.22,-12.22],[135.92,-11.83],[135.7,-12.21],[136.01,-12.19],[136.08,-12.42],[136.26,-12.43],[136.33,-12.31],[136.27,-12.13],[136.54,-11.96],[136.61,-12.13],[136.9,-12.24],[136.95,-12.35],[136.54,-12.78],[136.59,-13],[136.46,-13.23],[136.29,-13.14],[135.93,-13.3],[135.95,-13.93],[135.88,-14.15],[135.41,-14.76],[135.45,-14.92],[136.21,-15.4],[136.29,-15.57],[136.7,-15.69],[136.78,-15.89],[137,-15.88],[137.7,-16.23],[138.25,-16.72],[139.01,-16.9],[139.25,-17.33],[140.04,-17.7],[140.21,-17.7],[140.83,-17.41],[141.41,-16.07],[141.63,-15.06],[141.52,-14.47],[141.59,-14.15],[141.47,-13.8],[141.65,-13.26],[141.61,-12.94],[141.78,-12.78],[141.92,-12.8],[141.85,-12.58],[141.68,-12.49],[141.69,-12.35],[141.87,-11.98],[141.96,-12.05],[142.17,-10.95],[142.46,-10.71],[142.61,-10.75],[142.55,-10.87],[142.72,-11.01],[142.84,-11.31],[142.87,-11.82]],
  [[145.04,-40.79],[145.28,-40.77],[146.32,-41.16],[146.72,-41.08],[146.85,-41.17],[146.86,-41.06],[146.99,-40.99],[147.45,-41],[147.62,-40.84],[147.87,-40.87],[147.97,-40.78],[148.22,-40.85],[148.29,-40.95],[148.34,-42.22],[148.29,-42.25],[148.18,-42.06],[148.24,-42.02],[148.17,-42.01],[147.92,-42.57],[147.98,-43.16],[147.79,-43.22],[147.7,-43.12],[147.65,-43.02],[147.8,-42.93],[147.57,-42.85],[147.45,-43.03],[147.3,-42.79],[147.35,-42.93],[147.25,-43.22],[147,-43.16],[147.08,-43.28],[146.87,-43.61],[146.55,-43.51],[146.04,-43.55],[145.99,-43.38],[146.21,-43.32],[145.87,-43.29],[145.49,-42.93],[145.2,-42.23],[145.47,-42.49],[145.52,-42.35],[145.33,-42.15],[145.23,-42.2],[145.24,-42.02],[144.77,-41.39],[144.65,-40.98],[144.72,-40.67]],
  [[136.71,-13.8],[136.89,-13.79],[136.75,-14.07],[136.93,-14.25],[136.34,-14.21],[136.43,-14.13],[136.42,-13.86],[136.66,-13.68]],
  [[137.6,-35.74],[138.05,-35.76],[138.12,-35.85],[138.07,-35.9],[137.67,-35.9],[137.45,-36.07],[137.21,-35.98],[137.15,-36.04],[136.76,-36.03],[136.54,-35.89],[136.64,-35.75],[137.33,-35.59],[137.58,-35.62]],
  [[153.08,-25.75],[152.98,-25.55],[153.04,-25.19],[153.23,-25.01],[153.19,-24.83],[153.28,-24.74],[153.35,-25.06]],
];
const LAKES = [
  [[129.03,-16.14],[128.89,-16.42],[128.8,-16.45],[128.76,-16.78],[128.59,-16.6],[128.53,-16.51],[128.68,-16.22],[128.66,-16.14],[128.8,-16.08],[128.79,-16.17],[128.95,-16.12]],
  [[122.82,-23.68],[122.61,-23.47],[122.7,-23.27],[122.88,-23.25],[122.93,-23.28],[122.93,-23.59]],
  [[128.6,-22.65],[128.38,-22.6],[128.32,-22.49],[128.34,-22.4],[128.79,-22.22],[129,-22.01],[129.14,-22],[129.22,-22.04],[129.2,-22.08],[129.07,-22.17],[129.06,-22.27],[129.22,-22.37],[129.22,-22.42],[128.9,-22.65]],
  [[135.9,-32.33],[135.92,-32.15],[136.05,-31.9],[135.85,-31.74],[135.79,-31.62],[135.64,-31.59],[135.64,-31.4],[135.44,-31.23],[135.43,-31.06],[135.49,-31.08],[135.61,-31.19],[136.08,-31.25],[136.2,-31.58],[136.31,-31.93],[136.26,-32.21],[136.18,-32.25],[135.97,-32.23]],
  [[137.83,-31.72],[137.75,-31.9],[137.6,-31.78],[137.7,-31.66],[137.73,-31.33],[137.53,-31.11],[137.66,-31.03],[137.63,-30.67],[137.6,-30.63],[137.43,-30.63],[137.39,-30.57],[137.33,-30.37],[137.21,-30.22],[137.23,-30.18],[137.32,-30.22],[137.48,-30.38],[137.75,-30.49],[138,-30.87],[138.03,-31.06],[138.13,-31.26],[138.11,-31.39]],
  [[119.8,-29.51],[119.79,-29.58],[119.64,-29.55],[119.69,-29.45],[119.64,-29.34],[119.67,-29.21],[119.58,-29.19],[119.52,-29.51],[119.38,-29.54],[119.44,-29.24],[119.33,-29.24],[119.2,-29.35],[119.14,-29.28],[119.13,-29.11],[119.4,-28.99],[119.55,-29.06],[119.65,-29.03],[119.76,-28.89],[119.94,-28.88],[120.01,-28.93],[119.99,-28.98],[119.88,-28.94],[119.68,-29.12],[119.82,-29.41]],
  [[139.94,-30.96],[139.88,-31.08],[139.8,-31.12],[139.52,-30.93],[139.49,-30.88],[139.55,-30.77],[139.95,-30.32],[140.01,-30.34],[140.04,-30.42]],
  [[137.66,-29.35],[137.37,-29.45],[137.19,-29.47],[137.11,-29.45],[137.12,-29.35],[137.2,-29.25],[137.7,-29.13],[137.72,-29.2]],
  [[137.91,-29.1],[137.78,-29.04],[137.34,-29.03],[137.24,-28.89],[137.15,-28.89],[137.07,-29.01],[136.95,-28.95],[136.89,-28.83],[136.92,-28.69],[136.88,-28.45],[136.97,-28.39],[136.99,-28.31],[136.91,-28.1],[136.83,-28.04],[136.78,-28.02],[136.8,-27.97],[137.03,-27.86],[137.33,-27.97],[137.45,-28.09],[137.7,-28.14],[137.77,-28.35],[137.68,-28.65],[137.91,-28.99],[138.01,-29.05],[138.01,-29.09]],
];
const BORDERS = [
  [[138,-16.56],[138,-26]],
  [[129,-26],[129,-14.87]],
  [[138,-26],[129,-26]],
  [[141,-29],[141,-26],[138,-26]],
  [[129,-31.69],[129,-26]],
  [[141,-34.02],[140.97,-38.07]],
  [[141,-29],[148.97,-29],[149.51,-28.58],[150.15,-28.56],[150.98,-28.71],[151.39,-29.14],[151.55,-28.96],[151.73,-28.89],[151.82,-28.97],[152.02,-28.87],[152.07,-28.7],[151.97,-28.53],[152.49,-28.26],[153.12,-28.35],[153.52,-28.14]],
  [[141,-29],[141.03,-34.04]],
  [[149.94,-37.5],[148.13,-36.78],[148.2,-36.63],[147.93,-36.02],[147.46,-35.95],[147.32,-36.07],[147.05,-36.11],[146.47,-35.99],[146.22,-36.06],[145.43,-35.83],[145.01,-35.88],[144.92,-36.11],[144.67,-36.09],[144.16,-35.63],[143.4,-35.17],[143.33,-34.79],[142.77,-34.59],[142.57,-34.78],[142.37,-34.33],[142.16,-34.17],[141.76,-34.11],[141.47,-34.18],[141,-34.02]],
  [[150.71,-35.12],[150.61,-35.19]],
];

// Columns: set these to your data's column names
const SITE = "Wind farm"; // role: label
const LAT = "Latitude"; // role: lat
const LON = "Longitude"; // role: lon
const CAPACITY = "Capacity (MW)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [SITE]: "Collgar", [LAT]: -31.54, [LON]: 118.45, [CAPACITY]: 206 },
  { [SITE]: "Yandin", [LAT]: -30.77, [LON]: 115.64, [CAPACITY]: 214 },
  { [SITE]: "Hornsdale", [LAT]: -33.1, [LON]: 138.5, [CAPACITY]: 315 },
  { [SITE]: "Macarthur", [LAT]: -38.05, [LON]: 142.1, [CAPACITY]: 420 },
  { [SITE]: "Murra Warra", [LAT]: -36.43, [LON]: 142.32, [CAPACITY]: 429 },
  { [SITE]: "Boco Rock", [LAT]: -36.58, [LON]: 149.08, [CAPACITY]: 113 },
  { [SITE]: "Sapphire", [LAT]: -29.7, [LON]: 151.41, [CAPACITY]: 270 },
  { [SITE]: "Coopers Gap", [LAT]: -26.8, [LON]: 151.3, [CAPACITY]: 453 },
  { [SITE]: "Mt Emerald", [LAT]: -17.1, [LON]: 145.3, [CAPACITY]: 180 },
  { [SITE]: "Musselroe", [LAT]: -40.78, [LON]: 148.03, [CAPACITY]: 168 },
];

// Plot: reads only data and the constants above
const values = data.map((d) => d[CAPACITY]);
const minValue = Math.min(...values);
const maxValue = Math.max(...values);
const radiusFor = (v) => 10 + (maxValue > minValue ? ((v - minValue) / (maxValue - minValue)) * 22 : 0.5 * 22);

// View fitted to the data bounds (snapped to whole degrees so the end ticks are true), with room on the right for the labels
const lons = data.map((d) => d[LON]);
const lats = data.map((d) => d[LAT]);
const lonSpan = Math.max(...lons) - Math.min(...lons);
const latSpan = Math.max(...lats) - Math.min(...lats);
const viewBounds = {
  xMin: Math.floor(Math.min(...lons) - 0.12 * lonSpan),
  xMax: Math.ceil(Math.max(...lons) + 0.3 * lonSpan),
  yMin: Math.floor(Math.min(...lats) - 0.1 * latSpan),
  yMax: Math.ceil(Math.max(...lats) + 0.1 * latSpan),
};

// Chart.js has no map layer, so this plugin draws the Natural Earth outlines through the
// chart's own scales: water fills the map area, land and lakes sit on it, with the coastline
// and the state borders as thin lines.
const outlinesPlugin = {
  id: "outlines",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const waterFill = isLight ? "rgba(68, 103, 163, 0.18)" : "rgba(68, 103, 163, 0.24)";
    const landTint = isLight ? "rgba(107, 106, 99, 0.10)" : "rgba(168, 167, 159, 0.10)";
    const coastStroke = isLight ? "rgba(26, 26, 23, 0.40)" : "rgba(250, 248, 241, 0.40)";
    const borderStroke = isLight ? "rgba(26, 26, 23, 0.28)" : "rgba(250, 248, 241, 0.28)";
    const trace = (points, close) => {
      points.forEach(([lon, lat], idx) => {
        const px = scales.x.getPixelForValue(lon);
        const py = scales.y.getPixelForValue(lat);
        if (idx === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      if (close) ctx.closePath();
    };

    ctx.save();
    ctx.beginPath();
    ctx.rect(chartArea.left, chartArea.top, chartArea.width, chartArea.height);
    ctx.clip();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(chartArea.left, chartArea.top, chartArea.width, chartArea.height);
    ctx.fillStyle = waterFill;
    ctx.fillRect(chartArea.left, chartArea.top, chartArea.width, chartArea.height);

    // Land: page color plus a quiet grey tint, so it reads against the water in both themes
    LAND.forEach((ring) => {
      ctx.beginPath();
      trace(ring, true);
      ctx.fillStyle = t.pageBg;
      ctx.fill();
      ctx.fillStyle = landTint;
      ctx.fill();
    });
    // Lakes: the water tone again, on top of the land
    LAKES.forEach((ring) => {
      ctx.beginPath();
      trace(ring, true);
      ctx.fillStyle = t.pageBg;
      ctx.fill();
      ctx.fillStyle = waterFill;
      ctx.fill();
    });

    ctx.lineJoin = "round";
    ctx.strokeStyle = borderStroke;
    ctx.lineWidth = 1;
    ctx.setLineDash([6, 4]);
    BORDERS.forEach((line) => {
      ctx.beginPath();
      trace(line, false);
      ctx.stroke();
    });
    ctx.setLineDash([]);
    ctx.strokeStyle = coastStroke;
    ctx.lineWidth = 1.5;
    [...LAND, ...LAKES].forEach((ring) => {
      ctx.beginPath();
      trace(ring, true);
      ctx.stroke();
    });
    ctx.restore();
  },
};

// Attribution in the bottom-left corner, as a tile provider's terms would ask
const attributionPlugin = {
  id: "attribution",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText("Outlines: Natural Earth", chartArea.left + 8, chartArea.bottom - 8);
    ctx.restore();
  },
};

// Bubble-size key: three reference capacities taken from the data
const sizeKeyPlugin = {
  id: "sizeKey",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    const refs = [minValue, (minValue + maxValue) / 2, maxValue].map((v) => Math.round(v / 10) * 10);
    const gap = 18;
    const widths = refs.map((v) => 2 * radiusFor(v));
    const boxW = widths.reduce((a, b) => a + b, 0) + gap * (refs.length + 1) + 56;
    const boxH = 2 * radiusFor(maxValue) + 64;
    const left = chartArea.left + 12;
    const top = chartArea.top + 12;
    ctx.save();
    ctx.fillStyle = t.elevatedBg;
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.fillRect(left, top, boxW, boxH);
    ctx.strokeRect(left, top, boxW, boxH);
    ctx.fillStyle = t.ink;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText(CAPACITY, left + 14, top + 10);
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    let cx = left + gap + 14;
    const baseY = top + boxH - 12;
    refs.forEach((v, i) => {
      const r = radiusFor(v);
      const x = cx + r;
      ctx.beginPath();
      ctx.arc(x, baseY - 22 - r, r, 0, 2 * Math.PI);
      ctx.fillStyle = t.palette[0];
      ctx.fill();
      ctx.strokeStyle = t.pageBg;
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.fillStyle = t.inkSoft;
      ctx.font = "14px sans-serif";
      ctx.fillText(String(v), x, baseY);
      cx += widths[i] + gap;
    });
    ctx.restore();
  },
};

const labelPlugin = {
  id: "siteLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "13px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    data.forEach((d) => {
      const x = scales.x.getPixelForValue(d[LON]);
      const y = scales.y.getPixelForValue(d[LAT]);
      ctx.fillText(d[SITE], x + radiusFor(d[CAPACITY]) + 6, y);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "Australian Wind Farms · map-tile-background · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

const chart = new Chart(canvas, {
  type: "bubble",
  data: {
    datasets: [
      {
        label: CAPACITY,
        data: data.map((d) => ({ x: d[LON], y: d[LAT], r: radiusFor(d[CAPACITY]) })),
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 1.5,
      },
    ],
  },
  plugins: [outlinesPlugin,attributionPlugin, sizeKeyPlugin, labelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 16, right: 24, bottom: 16, left: 16 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize, weight: "500" } },
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (ctx) => `${data[ctx.dataIndex][SITE]}: ${data[ctx.dataIndex][CAPACITY]} MW`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: viewBounds.xMin,
        max: viewBounds.xMax,
        title: { display: true, text: "Longitude (°E)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10, callback: (v) => `${Math.round(v)}°` },
        grid: { display: false },
      },
      y: {
        type: "linear",
        min: viewBounds.yMin,
        max: viewBounds.yMax,
        title: { display: true, text: "Latitude (°N)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10, callback: (v) => `${Math.round(v)}°` },
        grid: { display: false },
      },
    },
  },
});

// Zoom & pan: native wheel/drag handlers on the linear scales (chartjs-plugin-zoom is not installed)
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
["mouseup", "mouseleave"].forEach((evtName) =>
  canvas.addEventListener(evtName, () => {
    isPanning = false;
    canvas.style.cursor = "grab";
  }),
);
canvas.addEventListener(
  "wheel",
  (evt) => {
    evt.preventDefault();
    const { x: xScale, y: yScale } = chart.scales;
    const zoomFactor = evt.deltaY < 0 ? 0.9 : 1.1;
    const cursorLon = xScale.getValueForPixel(evt.offsetX);
    const cursorLat = yScale.getValueForPixel(evt.offsetY);
    xScale.options.min = cursorLon + (xScale.min - cursorLon) * zoomFactor;
    xScale.options.max = cursorLon + (xScale.max - cursorLon) * zoomFactor;
    yScale.options.min = cursorLat + (yScale.min - cursorLat) * zoomFactor;
    yScale.options.max = cursorLat + (yScale.max - cursorLat) * zoomFactor;
    chart.update("none");
  },
  { passive: false },
);
