// anyplot.ai
// line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TRIP = "Trip";  // role: trip_id
const STATION = "Station";  // role: station
const DISTANCE = "Distance along line (km)";  // role: distance_km
const TIME = "Time of day";  // role: time
const DIRECTION = "Direction";  // role: direction

// Data: replace this block with your own records, one object per row
// A commuter line from the city yards out through new housing estates to the quarry;
// stopping trains every 20 min, expresses every 40 min, a stopping train waits at a
// station whenever an express overtakes it
const stations = [
  ["Mortar Street", 0.0], ["Kiln Cross", 3.1], ["Timberline Estate", 5.4], ["Brickfield", 9.8],
  ["Scaffold Hill", 12.6], ["Mason Row", 17.9], ["New Hearth Village", 20.4], ["Rafter Park", 26.3],
  ["Cement Works", 29.0], ["Foundry Gate", 33.7], ["Gravel Pit", 37.2], ["Quarry Lane", 42.5],
];
const expressStops = new Set(["Mortar Street", "Brickfield", "Mason Row", "Cement Works", "Quarry Lane"]);
const hhmm = (m) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(Math.round(m % 60)).padStart(2, "0")}`;
const runs = [];
for (const dir of ["Southbound", "Northbound"]) {
  const line = dir === "Southbound" ? stations : [...stations].reverse();
  const run = (a, b, kmPerMin) => Math.max(2, Math.round(Math.abs(line[b][1] - line[a][1]) / kmPerMin + 0.6));
  // expresses first: fixed paths through every station (pass times interpolated)
  const fixed = [];
  for (let k = 0, dep = 6 * 60 + 5 + (dir === "Northbound" ? 15 : 0); k < 6; k++, dep += 40) {
    const arr = [dep], depT = [dep];
    let last = 0;
    for (let s = 1; s < line.length; s++) {
      if (!expressStops.has(line[s][0]) && s < line.length - 1) continue;
      const tArr = depT[last] + run(last, s, 1.5);
      for (let j = last + 1; j < s; j++) {
        const f = (line[j][1] - line[last][1]) / (line[s][1] - line[last][1]);
        arr[j] = depT[j] = depT[last] + f * (tArr - depT[last]);
      }
      arr[s] = tArr;
      depT[s] = s < line.length - 1 ? tArr + 1 : tArr;
      last = s;
    }
    fixed.push({ id: `${dir[0]}X${k + 1}`, arr, dep: depT, express: true });
  }
  // stopping trains wait at the station before any segment where an express would pass them
  for (let k = 0, dep0 = 5 * 60 + 40 + (dir === "Northbound" ? 10 : 0); k < 13; k++, dep0 += 20) {
    const arr = [dep0], depT = [dep0];
    for (let s = 0; s < line.length - 1; s++) {
      let d = depT[s];
      for (let changed = true; changed; ) {
        changed = false;
        for (const f of fixed) {
          const a = d + run(s, s + 1, 1.0);
          if (f.dep[s] >= d - 1 && f.arr[s + 1] <= a + 1) { d = Math.ceil(f.dep[s]) + 2; changed = true; }
          else if (f.dep[s] < d && f.arr[s + 1] > a - 2) { d = Math.ceil(f.arr[s + 1]) + 2 - run(s, s + 1, 1.0); changed = true; }
        }
      }
      depT[s] = d;
      arr[s + 1] = d + run(s, s + 1, 1.0);
      depT[s + 1] = s + 1 < line.length - 1 ? arr[s + 1] + 1 : arr[s + 1];
    }
    fixed.push({ id: `${dir[0]}S${k + 1}`, arr, dep: depT, express: false });
  }
  fixed.forEach((trip) => runs.push({ ...trip, dir, line }));
}
// an arrival and a departure row per stop, one row at each terminal, none where an express passes
const data = runs.flatMap((trip) => trip.line.flatMap(([name, km], s) => {
  if (trip.express && !expressStops.has(name)) return [];
  const num = (trip.dir === "Southbound" ? 100 : 200) + Number(trip.id.slice(2)) * 2 + (trip.express ? 50 : 0);
  const times = s === 0 || s === trip.line.length - 1 ? [trip.dep[s]] : [trip.arr[s], trip.dep[s]];
  return times.map((m) => ({ [TRIP]: `T${num}`, [STATION]: name, [DISTANCE]: km, [TIME]: hhmm(m), [DIRECTION]: trip.dir }));
}));

// Plot: reads only data and the constants above
// "HH:MM" (or an ISO timestamp) as milliseconds after midnight, read on the UTC axis
const toMs = (v) => {
  if (String(v).includes("T")) {
    const d = new Date(v);
    return Date.UTC(1970, 0, 1, d.getUTCHours(), d.getUTCMinutes(), d.getUTCSeconds());
  }
  const [h, m, s = 0] = String(v).split(":").map(Number);
  return ((h * 60 + m) * 60 + s) * 1000;
};
const rows = data.filter((d) => d[TIME] != null && d[DISTANCE] != null && d[TRIP] != null);
const stationKm = new Map();
rows.forEach((d) => { if (!stationKm.has(d[STATION])) stationKm.set(d[STATION], d[DISTANCE]); });
const stationTicks = [...new Set([...stationKm.values()])].sort((a, b) => a - b);
const nameAt = new Map([...stationKm].map(([name, km]) => [km, name]));
const directions = [...new Set(rows.map((d) => d[DIRECTION]))];
const trips = [...new Set(rows.map((d) => d[TRIP]))];

const series = trips.map((trip) => {
  const tripRows = rows.filter((d) => d[TRIP] === trip).map((d) => ({ x: toMs(d[TIME]), y: d[DISTANCE], name: d[STATION] }));
  tripRows.sort((a, b) => a.x - b.x);
  const dir = rows.find((d) => d[TRIP] === trip)[DIRECTION];
  const i = directions.indexOf(dir);
  const first = trips.find((tr) => rows.find((d) => d[TRIP] === tr)[DIRECTION] === dir) === trip;
  return {
    name: String(dir),
    custom: { trip },
    color: t.palette[i],
    ...(first ? { id: `dir-${i}` } : { linkedTo: `dir-${i}` }),
    data: tripRows,
  };
});

const axisLabel = { color: t.inkSoft, fontSize: "14px" };
const axisTitle = { color: t.inkSoft, fontSize: "16px" };
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" }, marginRight: 110, spacingTop: 18 },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "line-marey-timetable · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: `${trips.length} trips, morning service · steeper line = faster train, flat step = station stop`,
              style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: {
    type: "datetime",
    tickInterval: 3600 * 1000,
    gridLineWidth: 1, gridLineColor: t.grid,
    lineColor: t.inkSoft, tickColor: t.inkSoft,
    labels: { format: "{value:%H:%M}", style: axisLabel },
    title: { text: TIME, style: axisTitle },
  },
  yAxis: [
    {
      reversed: true,
      tickPositions: stationTicks,
      startOnTick: false, endOnTick: false,
      gridLineColor: t.grid, gridLineWidth: 1,
      lineWidth: 1, lineColor: t.inkSoft,
      labels: { formatter() { return nameAt.get(this.value); }, style: axisLabel },
      title: { text: STATION, style: axisTitle },
    },
    {
      linkedTo: 0, opposite: true, reversed: true,
      tickPositions: stationTicks,
      startOnTick: false, endOnTick: false,
      gridLineWidth: 0,
      labels: { format: "{value:.1f} km", style: axisLabel },
      title: { text: DISTANCE, style: axisTitle },
    },
  ],
  legend: { align: "right", verticalAlign: "top", layout: "horizontal", floating: false,
            itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "500" },
            itemHoverStyle: { color: t.ink }, symbolWidth: 28 },
  tooltip: {
    headerFormat: "",
    pointFormat: "<b>{series.options.custom.trip}</b> · {series.name}<br>{point.name}: {point.x:%H:%M}",
  },
  plotOptions: {
    series: { animation: false, lineWidth: 1.7, marker: { enabled: false },
              states: { hover: { lineWidthPlus: 1.5 }, inactive: { opacity: 0.35 } },
              cropThreshold: Infinity },
  },
  series,
});
