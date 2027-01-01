// anyplot.ai
// flowmap-origin-destination: Origin-Destination Flow Map
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;

// Constants: Natural Earth 110m land (public domain), Douglas-Peucker simplified to about 1 degree,
// islands under 3 square degrees and Antarctica left out; [lon, lat] rings
const LAND = [
  [[107,77],[114.1,75.8],[109.4,74.2],[127,73.6],[131.3,70.8],[139.9,71.5],[139.1,72.4],[140.5,72.8],[159,70.9],[160.9,69.4],[178.6,69.4],[180,69],[180,65],[177.4,64.6],[179.5,62.6],[170.3,59.9],[163.5,59.9],[162,58.2],[163.2,57.6],[162.1,54.9],[156.8,51],[155.9,56.8],[164.5,62.6],[160.1,60.5],[156.7,61.4],[154.2,59.8],[155,59.1],[142.2,59],[135.1,54.7],[139.9,54.2],[141.4,52.2],[138.2,46.3],[127.5,39.8],[129.1,35.1],[126.5,34.4],[125.3,39.6],[121.1,38.9],[121.6,40.9],[118,39.2],[118.9,37.4],[122.4,37.5],[119.2,34.9],[121.9,31.7],[121.7,28.2],[115.9,22.8],[110.4,20.3],[108.5,21.7],[105.9,19.8],[109.3,13.4],[109.2,11.7],[105.2,8.6],[100.1,13.4],[99.2,9.2],[103,5.5],[104.2,1.3],[101.4,2.8],[98.3,7.8],[97.2,16.9],[94.2,16],[91.4,22.8],[87,21.5],[80.3,15.9],[79.9,10.4],[77.5,8],[72.6,21.4],[70.5,20.9],[66.4,25.4],[57.4,25.7],[56.5,27.1],[51.5,27.9],[50.1,30.1],[48,30],[51.8,24],[56.4,26.4],[56.8,24.2],[59.8,22.3],[55.3,17.2],[43.5,12.6],[42.6,16.8],[34.9,29.5],[33.9,27.6],[32.4,29.9],[37.5,18.6],[42.7,11.7],[44.6,10.4],[51.1,12],[51,10.6],[47.7,4.2],[39.2,-4.7],[40.8,-14.7],[34.8,-19.8],[35.6,-23.7],[32.6,-25.7],[32.2,-28.8],[25.8,-33.9],[18.4,-34.1],[11.8,-18.1],[13.7,-10.7],[8.8,-1.1],[9.4,3.7],[5.9,4.3],[4.3,6.3],[-9,4.8],[-16.6,12.2],[-17,21.9],[-5.9,35.8],[9.5,37.4],[11.1,36.9],[10.3,33.8],[19.1,30.3],[21.5,32.8],[33.8,31],[36.2,36.7],[27.6,36.7],[26.2,39.5],[33.5,42],[38.3,40.9],[41.7,42],[36.7,45.2],[39.1,47.3],[35,46.3],[36.3,45.1],[33.9,44.4],[32.5,45.3],[33.3,46.1],[30.7,46.6],[27.7,42.6],[28.8,41.1],[22.6,40.3],[24,37.7],[22.5,36.4],[19.5,41.7],[13.1,45.7],[12.6,44.1],[18.5,40.2],[16.9,40.4],[16.1,38],[15.4,40],[8.9,44.4],[3.1,43.1],[-2.1,36.7],[-8.9,36.9],[-9.4,43],[-1.4,44],[-1.2,46],[-4.6,48.7],[-1.6,48.6],[-1.9,49.8],[8.1,53.5],[8.5,57.1],[10.6,57.7],[9.7,55.5],[10.9,54],[19.7,54.4],[21.6,57.4],[24.1,57],[23.3,59.2],[29.1,60],[21.3,60.7],[21.5,63.2],[25.4,65.1],[22.2,65.7],[17.8,62.7],[17.1,61.3],[18.8,60.1],[15.9,56.1],[12.9,55.4],[10.4,59.5],[5.7,58.6],[5,62],[14.8,67.8],[24.5,71],[40.3,67.9],[41.1,66.8],[40,66.3],[33.2,66.6],[37,63.8],[37.2,65.1],[43.9,66.1],[43.5,68.6],[46.3,68.3],[46.3,66.7],[53.7,68.9],[59.9,68.3],[60.6,69.9],[68.5,68.1],[66.7,71],[69.2,72.8],[72.6,72.8],[71.8,71.4],[73.7,68.4],[71.3,66.3],[72.4,66.2],[75.1,67.8],[73.1,71.4],[74.7,72.8],[76.4,71.2],[81.5,71.8],[80.5,73.6],[86.8,73.9],[87.2,75.1],[107,77]],
  [[-90.5,69.5],[-87.4,67.2],[-85.5,69.9],[-82.6,69.7],[-81.3,67.6],[-93.2,62],[-94.7,58.9],[-92.3,57.1],[-82.3,55.1],[-79.9,51.2],[-78.6,52.6],[-79.8,54.7],[-76.5,56.5],[-78.5,58.8],[-77.3,59.9],[-78.1,62.3],[-73.8,62.4],[-69.6,61.1],[-67.6,58.2],[-64.6,60.3],[-61.8,56.3],[-57.3,54.6],[-55.7,52.1],[-60,50.2],[-66.4,50.2],[-71.1,46.8],[-65.1,49.2],[-64.5,46.2],[-60.5,47],[-59.8,45.9],[-65.4,43.5],[-66.2,44.5],[-64.4,45.3],[-67.1,45.1],[-70.7,43],[-70,41.6],[-75.5,39.5],[-75.9,37.2],[-76.3,39.2],[-75.7,35.6],[-81.3,31.4],[-80.4,25.2],[-84.1,30.1],[-93.8,29.7],[-96.6,28.3],[-97.9,22.4],[-96.3,19.3],[-92,18.7],[-90.3,21],[-87.1,21.5],[-88.9,15.9],[-83.4,15.3],[-83.8,11.1],[-81.4,8.8],[-76.8,8.6],[-71.8,12.4],[-71.7,9.1],[-69.9,12.2],[-68.2,10.6],[-61.9,10.7],[-57.1,6],[-51.3,4.2],[-50.4,-0.1],[-44.6,-2.7],[-40,-2.9],[-35.6,-5.1],[-34.7,-7.3],[-38.7,-13.1],[-40.9,-21.9],[-47.6,-24.9],[-48.9,-28.7],[-53.8,-34.4],[-58.4,-33.9],[-56.8,-36.9],[-62.3,-38.8],[-62.7,-41],[-65.1,-41.1],[-63.5,-42.6],[-67.3,-45.6],[-66,-48.1],[-69.1,-50.7],[-68.2,-52.3],[-71,-53.8],[-74.9,-52.3],[-75.6,-48.7],[-74.1,-46.9],[-75.6,-46.6],[-72.7,-42.4],[-74.3,-43.2],[-70.2,-19.8],[-76,-14.6],[-81.2,-6.1],[-79.8,-2.7],[-80.9,-1.1],[-77.1,3.8],[-78.2,8.3],[-79.6,8.9],[-80.9,7.2],[-85.7,9.9],[-87.5,13.3],[-103.5,18.3],[-113.9,31.6],[-114.7,30.2],[-109.4,23.4],[-112.2,24.7],[-117.3,33],[-120.6,34.6],[-124.4,40.3],[-124.7,48.2],[-122.6,47.1],[-122.8,49],[-127.4,50.8],[-134.1,58.1],[-147.1,60.9],[-151.7,59.2],[-150.6,61.3],[-158.4,56],[-164.8,54.4],[-157,58.9],[-162,58.7],[-166.1,61.5],[-160.8,64.8],[-168.1,65.7],[-161.7,66.1],[-166.8,68.4],[-156.6,71.4],[-136.5,68.9],[-128.1,70.5],[-108.9,67.4],[-106.2,68.8],[-101.5,67.6],[-97.7,68.6],[-96.1,67.3],[-94.2,69.1],[-96.5,70.1],[-95.2,71.9],[-90.5,69.5]],
  [[143.6,-13.8],[153.1,-26.1],[152.9,-31.6],[150,-37.4],[146.3,-39],[140.6,-38],[138.2,-34.4],[136.8,-35.3],[137.8,-32.9],[136,-34.9],[131.3,-31.5],[118,-35.1],[115,-34.2],[115.7,-31.6],[113.3,-26.1],[114.1,-21.8],[120.9,-19.7],[125.7,-14.2],[129.6,-15],[132.4,-11.1],[136.5,-11.9],[135.5,-15],[140.2,-17.7],[142.1,-11],[143.6,-13.8]],
  [[-27.1,83.5],[-20.8,82.7],[-31.4,82],[-12.2,81.3],[-20,80.2],[-17.7,80.1],[-19.7,78.8],[-18.5,77],[-21.7,76.6],[-19.4,74.3],[-24.8,72.3],[-21.8,70.7],[-25.5,71.4],[-26.4,70.2],[-22.3,70.1],[-39.8,65.5],[-43.4,60.1],[-48.3,60.9],[-51.6,63.6],[-54,67.2],[-50.9,69.9],[-54.7,69.6],[-54.4,70.8],[-51.4,70.6],[-55.8,71.7],[-54.7,72.6],[-58.6,75.5],[-68.5,76.1],[-71.4,77],[-66.8,77.4],[-73.3,78],[-65.7,79.4],[-68,80.1],[-62.7,81.8],[-44.5,81.7],[-46.8,82.6],[-43.4,83.2],[-27.1,83.5]],
  [[-86.6,73.2],[-82.3,73.8],[-80.7,72.1],[-72.2,71.6],[-67.9,70.1],[-67,69.2],[-68.8,68.7],[-61.9,66.9],[-63.9,65],[-68,66.3],[-64.7,63.4],[-68.8,63.7],[-66.2,61.9],[-74.8,64.7],[-77.7,64.2],[-77.9,65.3],[-74,65.5],[-72.9,67.7],[-79,70.2],[-88.7,70.4],[-90.2,72.2],[-86.6,73.2]],
  [[-68.5,83.1],[-61.9,82.4],[-76.9,79.3],[-75.4,78.5],[-80.6,76.2],[-89.5,76.5],[-88.3,77.9],[-85,77.5],[-88,78.4],[-85.1,79.3],[-86.9,80.3],[-81.8,80.5],[-91.6,81.9],[-68.5,83.1]],
  [[134.1,-1.2],[135.5,-3.4],[138.3,-1.7],[144.6,-3.9],[150.7,-10.6],[144.7,-7.6],[142.6,-9.3],[137.6,-8.4],[137.9,-5.4],[133,-4.1],[132,-2.8],[133.7,-2.2],[130.5,-0.9],[134.1,-1.2]],
  [[117.9,1.8],[119,0.9],[116.1,-4],[110.2,-2.9],[109.1,-0.5],[109.7,2],[113,3.1],[116.7,6.9],[119.2,5.4],[117.3,3.2],[117.9,1.8]],
  [[50.1,-13.6],[47.1,-24.9],[44,-25],[44.4,-16.2],[49.2,-12],[50.1,-13.6]],
  [[-114.2,73.1],[-108.2,71.7],[-108.4,73.1],[-106.5,73.1],[-101.1,69.6],[-116.1,69.2],[-117.3,70],[-112.4,70.4],[-119.4,71.6],[-114.2,73.1]],
  [[105.8,-5.9],[102.6,-4.2],[95.3,5.5],[103.8,0.1],[106.1,-3.1],[105.8,-5.9]],
  [[-3,58.6],[-4.1,57.6],[-2,57.7],[-3.1,56],[1.7,52.7],[1.4,51.3],[-5.2,50],[-3.4,51.4],[-5.3,52],[-4.6,53.5],[-2.9,54],[-6.1,56.8],[-5,58.6],[-3,58.6]],
  [[141,37.1],[140.3,35.1],[135.8,33.5],[135.1,34.6],[131,33.9],[132,33.1],[130.2,31.4],[129.4,33.3],[139.4,38.2],[140.3,41.2],[141.9,40],[141,37.1]],
  [[57.5,70.7],[51.6,71.5],[55.6,75.1],[68.9,76.5],[58.5,74.3],[55.4,72.4],[57.5,70.7]],
  [[-14.5,66.5],[-13.6,65.1],[-18.7,63.5],[-22.8,64],[-24,64.9],[-22.2,65.4],[-24.3,65.6],[-14.5,66.5]],
  [[-120.5,71.4],[-125.9,71.9],[-123.9,73.7],[-124.9,74.3],[-117.6,74.2],[-115.5,73.5],[-120.5,71.4]],
  [[-175,66.6],[-169.9,66],[-173,64.3],[-178.7,66.1],[-180,65],[-180,69],[-175,66.6]],
  [[-94.7,77.1],[-79.8,74.9],[-92.4,74.8],[-97.1,76.8],[-94.7,77.1]],
  [[18.3,79.7],[21.5,79],[15.9,76.8],[10.4,79.7],[18.3,79.7]],
  [[173,-40.9],[174.2,-41.3],[173.1,-43.9],[169.3,-46.6],[166.7,-46.2],[173,-40.9]],
  [[174.6,-36.2],[178.5,-37.7],[175.2,-41.7],[172.6,-34.5],[174.6,-36.2]],
  [[-87,79.7],[-90.8,78.2],[-96.7,80.2],[-92.4,81.3],[-87,79.7]],
  [[-108.2,76.2],[-105.9,76],[-106.3,75],[-117.7,75.2],[-115.4,76.5],[-108.2,76.2]],
  [[-56.1,50.7],[-56.8,49.8],[-53.5,49.2],[-53.1,46.7],[-59.3,47.6],[-56.1,50.7]],
  [[143.6,50.7],[144.7,49],[143.2,49.3],[143.5,46.1],[142.1,46],[141.7,53.3],[142.7,54.4],[143.6,50.7]],
  [[-6.8,52.3],[-10,51.8],[-9.7,53.9],[-6.7,55.2],[-5.7,54.6],[-6.8,52.3]],
  [[-67.8,-53.9],[-65,-54.7],[-69.2,-55.5],[-74.7,-52.8],[-71.1,-54.1],[-69.3,-52.5],[-67.8,-53.9]],
  [[143.9,44.2],[145.5,43.3],[140,41.6],[142,45.6],[143.9,44.2]],
  [[-79.7,22.8],[-74.2,20.3],[-77.8,19.9],[-81.8,22.6],[-85,21.9],[-79.7,22.8]],
  [[125.2,1.4],[120.2,0.2],[120.9,-1.4],[123.3,-0.6],[121.5,-1.9],[123.2,-5.3],[121,-2.6],[119.4,-5.4],[120,0.6],[125.2,1.4]],
  [[-100.4,73.8],[-97.4,73.8],[-96.7,71.7],[-102.5,72.5],[-100.4,73.8]],
  [[99.9,78.9],[91.2,80.3],[95.9,81.3],[99.9,78.9]],
  [[-85.2,65.7],[-80.1,63.7],[-87.2,63.5],[-85.2,65.7]],
  [[126.4,8.4],[125.4,5.6],[123.6,7.8],[121.9,7.2],[125.4,9.8],[126.4,8.4]],
  [[121.3,18.5],[122.5,17.1],[121.7,14.3],[124.1,12.5],[120.1,15],[121.3,18.5]],
  [[145.4,-40.8],[148.3,-40.9],[147.9,-43.2],[146,-43.5],[145.4,-40.8]],
  [[108.6,-6.8],[115.7,-8.4],[108.3,-7.8],[105.4,-6.9],[108.6,-6.8]],
  [[-72.6,19.9],[-68.3,18.6],[-73.9,18],[-72.6,19.9]],
  [[-93.2,72.8],[-95.4,72.1],[-96,73.4],[-90.5,73.9],[-93.2,72.8]],
  [[-98.5,76.7],[-98.2,75],[-102.5,75.6],[-98.5,76.7]],
  [[105.1,78.3],[99.4,77.9],[102.1,79.3],[105.1,78.3]],
  [[152,-5.5],[148.3,-5.7],[151.5,-4.2],[152,-5.5]],
  [[81.2,6.2],[79.9,6.8],[80.1,9.8],[81.2,6.2]],
  [[121.2,22.8],[120.1,23.6],[121.5,25.3],[121.2,22.8]],
];

// Columns: set these to your data's column names
const ORIGIN = "origin_name";  // role: label
const DEST = "dest_name";  // role: label
const ORIGIN_LAT = "origin_lat";  // role: y
const ORIGIN_LON = "origin_lon";  // role: x
const DEST_LAT = "dest_lat";  // role: y
const DEST_LON = "dest_lon";  // role: x
const FLOW = "flow_kteu";  // role: value

// Data: container-shipping corridors, annual volume in thousand TEU
const PORT_XY = {
  Shanghai: [121.47, 31.23],
  Singapore: [103.82, 1.35],
  Busan: [129.04, 35.1],
  "Jebel Ali": [55.02, 25.02],
  Mumbai: [72.93, 18.95],
  Colombo: [79.85, 6.93],
  Rotterdam: [4.48, 51.95],
  Hamburg: [9.97, 53.55],
  Piraeus: [23.63, 37.94],
  "Los Angeles": [-118.22, 33.75],
  "New York": [-74.03, 40.7],
  Santos: [-46.33, -23.96],
  Durban: [31.02, -29.87],
  Sydney: [151.2, -33.87],
};
const FLOWS = [
  ["Shanghai", "Los Angeles", 3800],
  ["Shanghai", "Rotterdam", 3200],
  ["Shanghai", "Singapore", 2600],
  ["Shanghai", "Busan", 1400],
  ["Shanghai", "Durban", 800],
  ["Singapore", "Rotterdam", 2400],
  ["Singapore", "Jebel Ali", 1800],
  ["Singapore", "Mumbai", 1500],
  ["Singapore", "Colombo", 900],
  ["Singapore", "Sydney", 1100],
  ["Busan", "Los Angeles", 2000],
  ["Busan", "Rotterdam", 1300],
  ["Jebel Ali", "Rotterdam", 1600],
  ["Jebel Ali", "Mumbai", 1200],
  ["Jebel Ali", "Durban", 700],
  ["Jebel Ali", "Sydney", 750],
  ["Mumbai", "Rotterdam", 1100],
  ["Mumbai", "Colombo", 600],
  ["Colombo", "Rotterdam", 800],
  ["Rotterdam", "New York", 2100],
  ["Hamburg", "New York", 1300],
  ["Piraeus", "Santos", 900],
  ["New York", "Santos", 1000],
  ["Los Angeles", "New York", 1500],
];
const data = FLOWS.map(([o, d, teu]) => ({
  [ORIGIN]: o,
  [DEST]: d,
  [ORIGIN_LON]: PORT_XY[o][0],
  [ORIGIN_LAT]: PORT_XY[o][1],
  [DEST_LON]: PORT_XY[d][0],
  [DEST_LAT]: PORT_XY[d][1],
  [FLOW]: teu,
}));

// Plot: reads only data and the constants above
const maxFlow = Math.max(...data.map((d) => d[FLOW]).filter((v) => v != null));

// Ports are the distinct endpoints of the flows; throughput = flow in + out
const ports = new Map();
for (const d of data) {
  for (const [name, lon, lat] of [
    [d[ORIGIN], d[ORIGIN_LON], d[ORIGIN_LAT]],
    [d[DEST], d[DEST_LON], d[DEST_LAT]],
  ]) {
    const p = ports.get(name) || { name, lon, lat, volume: 0 };
    p.volume += d[FLOW];
    ports.set(name, p);
  }
}
const maxThroughput = Math.max(...[...ports.values()].map((p) => p.volume));

// Label side per port keeps neighbours (Shanghai/Busan, Rotterdam/Hamburg) apart
const LABEL_SIDE = {
  Shanghai: "top",
  Busan: "right",
  Piraeus: "left",
  Colombo: "bottom",
  "Jebel Ali": "bottom",
  Mumbai: "top",
  Rotterdam: "left",
  Hamburg: "right",
  "New York": "top",
};

// Line width grows and opacity falls with flow share (thin arcs stay opaque); curveness alternates so
// converging routes into the same hub stay visually separable.
const curveOf = (i) => 0.15 + (i % 4) * 0.05;
const lineData = data.map((d, i) => {
  const share = d[FLOW] / maxFlow;
  return {
    name: `${d[ORIGIN]} → ${d[DEST]}`,
    coords: [
      [d[ORIGIN_LON], d[ORIGIN_LAT]],
      [d[DEST_LON], d[DEST_LAT]],
    ],
    value: d[FLOW],
    lineStyle: {
      width: 1.5 + share * 6,
      opacity: 1 - share * 0.4,
      curveness: curveOf(i),
    },
  };
});

// Port circles are 8 to 28 px across, area-proportional to throughput
const portSize = (volume) => 8 + Math.sqrt(volume / maxThroughput) * 20;
const nodeData = [...ports.values()].map((p) => ({
  name: p.name,
  value: [p.lon, p.lat, p.volume],
  label: { position: LABEL_SIDE[p.name] || "bottom" },
}));

// Point and direction on an arc at parameter s, for pixel ends a and b. The control point is the
// one the lines series uses for its curveness, so the arrowheads sit on the drawn arcs.
const arcAt = (a, b, curveness, s) => {
  const cx = (a[0] + b[0]) / 2 - (a[1] - b[1]) * curveness;
  const cy = (a[1] + b[1]) / 2 - (b[0] - a[0]) * curveness;
  const u = 1 - s;
  return {
    x: u * u * a[0] + 2 * u * s * cx + s * s * b[0],
    y: u * u * a[1] + 2 * u * s * cy + s * s * b[1],
    dx: 2 * u * (cx - a[0]) + 2 * s * (b[0] - cx),
    dy: 2 * u * (cy - a[1]) + 2 * s * (b[1] - cy),
  };
};
const arrowLen = (i) => 15 + (data[i][FLOW] / maxFlow) * 6;

// Places one arrowhead per arc on a stretch that is free of port circles, port names, other
// arrowheads and (as far as possible) other arcs; the biggest flows choose first.
const placeArrows = (px) => {
  const end = (i) => [px(data[i][ORIGIN_LON], data[i][ORIGIN_LAT]), px(data[i][DEST_LON], data[i][DEST_LAT])];
  const circles = [...ports.values()].map((p) => ({ xy: px(p.lon, p.lat), r: portSize(p.volume) / 2 }));
  const boxes = [...ports.values()].map((p) => {
    const [x, y] = px(p.lon, p.lat);
    const r = portSize(p.volume) / 2 + 5;
    const w = p.name.length * 7.4 + 8;
    const side = LABEL_SIDE[p.name] || "bottom";
    const x0 = side === "left" ? x - r - w : side === "right" ? x + r : x - w / 2;
    const y0 = side === "top" ? y - r - 18 : side === "bottom" ? y + r : y - 9;
    return [x0 - 4, y0 - 3, x0 + w + 4, y0 + 21];
  });
  const samples = data.map((_, i) => {
    const [a, b] = end(i);
    return Array.from({ length: 41 }, (_, k) => arcAt(a, b, curveOf(i), k / 40));
  });
  const placed = [];
  const order = data.map((_, i) => i).sort((p, q) => data[q][FLOW] - data[p][FLOW]);
  const result = [];
  for (const i of order) {
    const [a, b] = end(i);
    let best = null;
    for (let s = 0.25; s <= 0.93; s += 0.01) {
      const g = arcAt(a, b, curveOf(i), s);
      const n = Math.hypot(g.dx, g.dy);
      const half = arrowLen(i) / 2 + 3;
      const [ux, uy] = [g.dx / n, g.dy / n];
      const wing = arrowLen(i) * 0.42 + 3;
      const cs = [];
      for (const along of [-half, -half / 2, 0, half / 2, half]) {
        for (const side of [-wing, 0, wing]) cs.push([g.x + ux * along - uy * side, g.y + uy * along + ux * side]);
      }
      if (circles.some((c) => cs.some(([x, y]) => Math.hypot(x - c.xy[0], y - c.xy[1]) < c.r + 5))) continue;
      if (boxes.some((bx) => cs.some(([x, y]) => x > bx[0] - 8 && x < bx[2] + 8 && y > bx[1] - 8 && y < bx[3] + 8))) continue;
      if (placed.some((q) => Math.hypot(q.x - g.x, q.y - g.y) < 36)) continue;
      const crossings = samples.reduce(
        (sum, pts, j) => sum + (j === i ? 0 : pts.filter((q) => Math.hypot(q.x - g.x, q.y - g.y) < 15).length),
        0,
      );
      const cost = crossings * 6 + Math.abs(s - 0.72) * 10;
      if (!best || cost < best.cost) best = { cost, s, g };
    }
    if (best) placed.push(best.g);
    result[i] = best ? best.s : 0.72;
  }
  return result;
};

// Continuous Imprint ramp (marks stops), sampled at 256 even steps
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const flowRamp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// --- Init --------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------
const title = "Global Trade Flows · flowmap-origin-destination · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));
const routesSeriesIndex = 1;
const subtitle =
  "Illustrative volumes, not published statistics · arc width and color: thousand TEU per year · arrowheads: direction · marker size: port throughput";

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: [t.palette[0]],
  title: {
    text: title,
    subtext: subtitle,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      p.seriesType === "lines"
        ? `${p.data.name}: ${p.data.value.toLocaleString("en-US")}k TEU/yr`
        : `${p.name}: ${p.value[2].toLocaleString("en-US")}k TEU/yr throughput`,
  },
  visualMap: {
    type: "continuous",
    min: 0,
    max: maxFlow,
    seriesIndex: routesSeriesIndex,
    calculable: false,
    orient: "horizontal",
    left: "center",
    bottom: 20,
    itemWidth: 16,
    itemHeight: 140,
    text: [`${maxFlow.toLocaleString("en-US")}k TEU`, "0"],
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: flowRamp },
  },
  grid: { left: 110, right: 90, top: 120, bottom: 115, containLabel: true },
  xAxis: {
    type: "value",
    min: -180,
    max: 180,
    interval: 30,
    name: "Longitude",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 13,
      formatter: (v) => `${Math.abs(v)}°${v > 0 ? "E" : v < 0 ? "W" : ""}`,
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    min: -60,
    max: 80,
    interval: 30,
    name: "Latitude",
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 13,
      formatter: (v) => `${Math.abs(v)}°${v > 0 ? "N" : v < 0 ? "S" : ""}`,
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Land",
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem: (params, api) => ({
        type: "polygon",
        shape: { points: LAND[params.dataIndex].map((p) => api.coord(p)) },
        style: { fill: t.grid, stroke: t.inkSoft, lineWidth: 1, opacity: 0.55 },
        silent: true,
      }),
      data: LAND.map((_, i) => i),
      clip: true,
      silent: true,
      tooltip: { show: false },
      z: 1,
    },
    {
      name: "Trade routes",
      type: "lines",
      coordinateSystem: "cartesian2d",
      symbol: "none",
      data: lineData,
      z: 2,
    },
    {
      id: "arrows",
      name: "Direction",
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem: (params, api) => {
        const i = params.dataIndex;
        const [a, b] = [
          api.coord([data[i][ORIGIN_LON], data[i][ORIGIN_LAT]]),
          api.coord([data[i][DEST_LON], data[i][DEST_LAT]]),
        ];
        const g = arcAt(a, b, curveOf(i), api.value(0));
        const n = Math.hypot(g.dx, g.dy);
        const [ux, uy] = [g.dx / n, g.dy / n];
        const len = arrowLen(i);
        const [tx, ty] = [g.x + (ux * len) / 2, g.y + (uy * len) / 2];
        const [bx, by] = [g.x - (ux * len) / 2, g.y - (uy * len) / 2];
        const w = len * 0.42;
        return {
          type: "polygon",
          shape: { points: [[tx, ty], [bx - uy * w, by + ux * w], [bx + uy * w, by - ux * w]] },
          style: { fill: flowRamp[Math.round((data[i][FLOW] / maxFlow) * 255)], stroke: t.pageBg, lineWidth: 1.5, lineJoin: "round" },
          silent: true,
        };
      },
      data: data.map(() => [0.72]),
      clip: true,
      silent: true,
      tooltip: { show: false },
      z: 3,
    },
    {
      name: "Ports",
      type: "scatter",
      data: nodeData,
      symbolSize: (val) => portSize(val[2]),
      itemStyle: { color: t.palette[0], opacity: 0.9, borderColor: t.pageBg, borderWidth: 1.5 },
      label: { show: true, formatter: "{b}", color: t.ink, fontSize: 13, fontWeight: 500, textBorderColor: t.pageBg, textBorderWidth: 3 },
      z: 4,
    },
  ],
});

// Arrowheads need the pixel layout of the ports, so they are placed after the first render
const px = (lon, lat) => chart.convertToPixel({ xAxisIndex: 0, yAxisIndex: 0 }, [lon, lat]);
const arrowAt = placeArrows(px);
chart.setOption({ series: [{ id: "arrows", data: arrowAt.map((s) => [s]) }] });
