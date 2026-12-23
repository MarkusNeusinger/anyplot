// anyplot.ai
// line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const MINUTES_PER_HOUR = 60;
const toMinutes = (v) => {
  // "HH:MM" time of day, or an ISO timestamp read in UTC
  const m = /^(\d{1,2}):(\d{2})/.exec(String(v));
  if (m) return Number(m[1]) * 60 + Number(m[2]);
  const d = new Date(v);
  return d.getUTCHours() * 60 + d.getUTCMinutes() + d.getUTCSeconds() / 60;
};
const clock = (min) => {
  const h = Math.floor(min / 60);
  const mm = Math.round(min - h * 60);
  return `${String(h).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
};

const timeAtKm = (pts, x, leaving) => {
  // time a train passes km x between its timetable points [km, arrival, departure];
  // leaving = true gives the departure time at a station where the train stops
  if (leaving) {
    const stop = pts.find((q) => q[0] === x);
    if (stop) return stop[2];
  }
  for (let j = 1; j < pts.length; j++) {
    const [a, , da] = pts[j - 1];
    const [b, ab] = pts[j];
    if ((x - a) * (x - b) <= 0 && a !== b) return da + ((x - a) / (b - a)) * (ab - da);
  }
  return null;
};

// Columns: set these to your data's column names
const TRIP = "Trip";  // role: trip_id
const STATION = "Station";  // role: station
const DISTANCE = "Distance from Lakeport Central (km)";  // role: distance_km
const TIME = "Time of day";  // role: time
const DIRECTION = "Direction";  // role: direction

// Data: replace this block with your own records, one object per row
const data = (() => {
  // A mountain railway from a lakeside town up to a ski summit, two tracks, morning service
  const stations = [
    ["Lakeport Central", 0.0], ["Marina", 2.8], ["Old Mill", 6.5], ["Riverside Park", 11.0],
    ["Arena", 14.2], ["Fernbrook", 19.5], ["Pine Hollow", 25.0], ["Glen Falls", 29.0],
    ["Larch Meadow", 34.5], ["Ski Village", 39.0], ["Upper Basin", 43.5], ["Summit Station", 47.0],
  ];
  const UP = "Uphill to Summit Station";
  const DOWN = "Downhill to Lakeport Central";
  const HEADWAY = 2;  // minutes between two trains on one track section
  // pace in minutes per km: [stopping, express]; uphill is slower
  const pace = { [UP]: [1.45, 0.95], [DOWN]: [1.25, 0.82] };
  const expressStops = new Set(["Lakeport Central", "Arena", "Ski Village", "Summit Station"]);
  const longDwell = new Set(["Arena", "Ski Village"]);
  const plan = [];
  for (let k = 0; k < 6; k++) plan.push({ id: `X${201 + 2 * k}`, dir: UP, express: true, start: 430 + 40 * k });
  for (let k = 0; k < 5; k++) plan.push({ id: `X${202 + 2 * k}`, dir: DOWN, express: true, start: 455 + 50 * k });
  for (let k = 0; k < 11; k++) plan.push({ id: `S${101 + 2 * k}`, dir: UP, express: false, start: 360 + 30 * k });
  for (let k = 0; k < 11; k++) plan.push({ id: `S${102 + 2 * k}`, dir: DOWN, express: false, start: 375 + 30 * k });
  const scheduled = [];
  const rows = [];
  for (const trip of plan) {
    const order = trip.dir === UP ? stations : [...stations].reverse();
    const stops = trip.express ? order.filter(([name]) => expressStops.has(name)) : order;
    const p = pace[trip.dir][trip.express ? 1 : 0];
    // timetable points: [km, arrival, departure], held at a station until the section ahead is clear
    const pts = [[stops[0][1], trip.start, trip.start]];
    for (let i = 1; i < stops.length; i++) {
      const [, km] = stops[i];
      const [km0, , dep0] = pts[i - 1];
      const run = Math.round(Math.abs(km - km0) * p);
      let dep = dep0;
      for (let pass = 0; pass < 20; pass++) {
        let moved = false;
        for (const other of scheduled.filter((o) => o.dir === trip.dir)) {
          // the other train's times at the two ends of this section, along its straight running lines
          const enterO = timeAtKm(other.pts, km0, true);
          const exitO = timeAtKm(other.pts, km);
          if (enterO == null || exitO == null) continue;
          const behind = dep >= enterO + HEADWAY && dep + run >= exitO + HEADWAY;
          const ahead = dep + HEADWAY <= enterO && dep + run + HEADWAY <= exitO;
          if (!behind && !ahead) {
            dep = Math.ceil(Math.max(enterO + HEADWAY, exitO + HEADWAY - run));
            moved = true;
          }
        }
        if (!moved) break;
      }
      pts[i - 1][2] = dep;
      const arr = dep + run;
      const last = i === stops.length - 1;
      const dwell = last ? 0 : trip.express ? 2 : longDwell.has(stops[i][0]) ? 2 : 1;
      pts.push([km, arr, arr + dwell]);
    }
    scheduled.push({ dir: trip.dir, pts });
    pts.forEach(([km, arr, dep], i) => {
      const name = stops[i][0];
      const base = { [TRIP]: trip.id, [STATION]: name, [DISTANCE]: km, [DIRECTION]: trip.dir };
      rows.push({ ...base, [TIME]: clock(arr) });
      if (dep > arr) rows.push({ ...base, [TIME]: clock(dep) });
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => [TRIP, STATION, DISTANCE, TIME, DIRECTION].every((c) => d[c] != null));
const directions = [...new Set(rows.map((d) => d[DIRECTION]))];
const trips = [...new Set(rows.map((d) => d[TRIP]))];
const stationKm = new Map();
rows.forEach((d) => stationKm.set(d[STATION], d[DISTANCE]));
const stationList = [...stationKm.entries()].sort((a, b) => a[1] - b[1]);
const kmToName = new Map(stationList.map(([name, km]) => [km, name]));
const kms = stationList.map(([, km]) => km);
const times = rows.map((d) => toMinutes(d[TIME]));
const tMin = Math.floor(Math.min(...times) / MINUTES_PER_HOUR) * MINUTES_PER_HOUR;
const tMax = Math.ceil(Math.max(...times) / MINUTES_PER_HOUR) * MINUTES_PER_HOUR;
const kmLo = Math.min(...kms);
const kmHi = Math.max(...kms);
const kmPad = (kmHi - kmLo) * 0.02;

const series = trips.map((id) => {
  const pts = rows
    .filter((d) => d[TRIP] === id)
    .map((d) => [toMinutes(d[TIME]), d[DISTANCE]])
    .sort((a, b) => a[0] - b[0]);
  const dir = rows.find((d) => d[TRIP] === id)[DIRECTION];
  return {
    type: "line",
    name: dir,
    tripId: id,
    data: pts,
    showSymbol: true,
    symbol: "circle",
    symbolSize: 9,
    itemStyle: { opacity: 0 },
    color: t.palette[directions.indexOf(dir)],
    lineStyle: { width: 1.8, opacity: 0.9 },
    emphasis: { focus: "series", lineStyle: { width: 3.5 } },
    z: 3,
  };
});

const title = "Lakeport–Summit Railway · line-marey-timetable · javascript · echarts · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / title.length));

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: title,
    subtext: "Morning service on a two-track line · steeper line = faster train · flat segment = stop",
    left: "center",
    top: 14,
    textStyle: { color: t.ink, fontSize: titleSize, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  legend: {
    data: directions,
    top: 72,
    left: "center",
    itemWidth: 34,
    itemHeight: 4,
    icon: "rect",
    itemStyle: { opacity: 1 },
    textStyle: { color: t.ink, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (p) => `${p.seriesName}<br/>${series[p.seriesIndex].tripId} · ${kmToName.get(p.value[1]) ?? ""} · ${clock(p.value[0])}`,
  },
  grid: { left: 150, right: 90, top: 115, bottom: 72 },
  xAxis: {
    type: "value",
    name: TIME,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: tMin,
    max: tMax,
    interval: MINUTES_PER_HOUR,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => clock(v) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: true, lineStyle: { color: t.grid, width: 1 } },
  },
  yAxis: [
    {
      type: "value",
      name: STATION,
      nameLocation: "end",
      nameGap: 14,
      nameTextStyle: { color: t.ink, fontSize: 16, align: "right" },
      min: kmLo - kmPad,
      max: kmHi + kmPad,
      axisLabel: {
        color: t.ink,
        fontSize: 14,
        customValues: kms,
        formatter: (v) => kmToName.get(v) ?? "",
      },
      axisTick: { show: true, customValues: kms, lineStyle: { color: t.inkSoft } },
      axisLine: { show: true, lineStyle: { color: t.inkSoft } },
      splitLine: { show: true, lineStyle: { color: t.grid, width: 1 } },
    },
    {
      type: "value",
      name: "km",
      nameLocation: "end",
      nameGap: 14,
      nameTextStyle: { color: t.inkSoft, fontSize: 14, align: "left" },
      position: "right",
      min: kmLo - kmPad,
      max: kmHi + kmPad,
      axisLabel: {
        color: t.inkSoft,
        fontSize: 13,
        customValues: kms,
        formatter: (v) => (kmToName.has(v) ? v.toFixed(1) : ""),
      },
      axisTick: { show: true, customValues: kms, lineStyle: { color: t.inkSoft } },
      axisLine: { show: true, lineStyle: { color: t.inkSoft } },
      splitLine: { show: false },
    },
  ],
  series,
});
