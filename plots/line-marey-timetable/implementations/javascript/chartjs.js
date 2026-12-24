// anyplot.ai
// line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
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
// A park railway up the Wildwood Valley: stopping trains every 30 min, a trailhead express every hour.
// Each direction has its own track, so an express overtakes a stopping train only where it waits at a station.
const data = (() => {
  const stations = [
    ["Millbrook Junction", 0.0], ["Willow Ford", 4.2], ["Heron Marsh", 9.8], ["Otter Creek", 13.6],
    ["Beaver Lake", 21.3], ["Fernwood", 26.0], ["Elk Meadow", 33.7], ["Pine Hollow", 38.1],
    ["Falcon Ridge", 46.5], ["Lynx Pass", 51.2], ["Cedar Spring", 57.9], ["Glacier Gate", 64.0],
  ];
  const expressStops = new Set(["Millbrook Junction", "Beaver Lake", "Elk Meadow", "Falcon Ridge", "Glacier Gate"]);
  const HEADWAY = 2;  // minutes between two trains on the same track section
  let seed = 7;
  const lcg = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);
  const hhmm = (m) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
  const rows = [];
  for (const [direction, sign] of [["Northbound", 1], ["Southbound", -1]]) {
    const route = sign === 1 ? stations : [...stations].reverse();
    const trips = [];
    for (let h = 0; h < 5; h++) trips.push({ id: `X${2 * h + (sign === 1 ? 201 : 202)}`, express: true, start: 375 + 60 * h });
    for (let k = 0; k < 10; k++) trips.push({ id: `V${2 * k + (sign === 1 ? 101 : 102)}`, express: false, start: 360 + 30 * k });
    const scheduled = [];  // per trip: arrival and departure minute at each station of the route
    for (const trip of trips) {
      const kmh = trip.express ? 72 : 46;
      const arr = [trip.start];
      const dep = [];
      for (let i = 0; i < route.length - 1; i++) {
        const stops = i > 0 && (!trip.express || expressStops.has(route[i][0]));
        let leave = arr[i] + (stops ? 1 + Math.floor(lcg() * 2) : 0);
        const run = Math.round((Math.abs(route[i + 1][1] - route[i][1]) / kmh) * 60);
        let blocked = true;
        while (blocked) {
          blocked = false;
          for (const other of scheduled) {
            if (other.dep[i] > leave - HEADWAY && other.arr[i + 1] < leave + run + HEADWAY) {
              leave = other.dep[i] + HEADWAY;
              blocked = true;
            }
          }
        }
        dep.push(leave);
        arr.push(leave + run);
      }
      scheduled.push({ arr, dep });
      route.forEach(([name, km], i) => {
        const base = { [TRIP]: trip.id, [STATION]: name, [DISTANCE]: km, [DIRECTION]: direction };
        if (i === 0) rows.push({ ...base, [TIME]: hhmm(dep[0]) });
        else if (i === route.length - 1 || dep[i] === arr[i]) rows.push({ ...base, [TIME]: hhmm(arr[i]) });
        else rows.push({ ...base, [TIME]: hhmm(arr[i]) }, { ...base, [TIME]: hhmm(dep[i]) });
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const toMinutes = (s) => Number(s.slice(0, 2)) * 60 + Number(s.slice(3, 5));
const rows = data.filter((d) => d[TRIP] != null && d[DISTANCE] != null && d[TIME] != null && d[DIRECTION] != null);
const directions = [...new Set(rows.map((d) => d[DIRECTION]))];
const trips = [...new Set(rows.map((d) => d[TRIP]))];

const stationKm = new Map();
rows.filter((d) => d[STATION] != null).forEach((d) => stationKm.set(d[DISTANCE], d[STATION]));
const stationTicks = [...stationKm.keys()].sort((a, b) => a - b);

const minutes = rows.map((d) => toMinutes(d[TIME]));
const firstHour = Math.floor(Math.min(...minutes) / 60) * 60;
const lastQuarter = Math.ceil(Math.max(...minutes) / 15) * 15;

const seenDirection = new Set();
const datasets = trips.map((trip) => {
  const tripRows = rows.filter((d) => d[TRIP] === trip);
  const direction = tripRows[0][DIRECTION];
  const color = t.palette[directions.indexOf(direction)];
  const firstOfDirection = !seenDirection.has(direction);
  seenDirection.add(direction);
  return {
    label: direction,
    trip,
    firstOfDirection,
    data: tripRows
      .map((d) => ({ x: toMinutes(d[TIME]), y: d[DISTANCE], station: d[STATION], time: d[TIME] }))
      .sort((a, b) => a.x - b.x),
    borderColor: color,
    backgroundColor: color,
    borderWidth: 2.2,
    pointRadius: 0,
    pointHitRadius: 6,
    tension: 0,
  };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "Wildwood Valley Railway · line-marey-timetable · javascript · chartjs · anyplot.ai";
const clock = (m) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(Math.round(m % 60)).padStart(2, "0")}`;

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    layout: { padding: { left: 12, right: 28, top: 8, bottom: 8 } },
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: Math.round(22 * Math.min(1, 67 / title.length)), weight: "600" },
        padding: { top: 6, bottom: 10 },
      },
      legend: {
        position: "top",
        align: "end",
        onClick: (e, item, legend) => {
          const chart = legend.chart;
          const show = !chart.isDatasetVisible(item.datasetIndex);
          const clicked = chart.data.datasets[item.datasetIndex].label;
          chart.data.datasets.forEach((ds, i) => {
            if (ds.label === clicked) chart.setDatasetVisibility(i, show);
          });
          chart.update();
        },
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 36,
          boxHeight: 3,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].firstOfDirection,
        },
      },
      tooltip: {
        callbacks: {
          title: (items) => items[0].dataset.trip,
          label: (ctx) => `${ctx.raw.station ?? ""} ${ctx.raw.time} · ${ctx.dataset.label}`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: firstHour,
        max: lastQuarter,
        ticks: { stepSize: 60, color: t.inkSoft, font: { size: 14 }, callback: (v) => (v % 60 === 0 ? clock(v) : "") },
        grid: { color: t.grid, drawTicks: false },
        border: { display: false },
        title: { display: true, text: TIME, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: stationTicks[0],
        max: stationTicks[stationTicks.length - 1],
        afterBuildTicks: (axis) => {
          axis.ticks = stationTicks.map((km) => ({ value: km }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          autoSkip: false,
          callback: (v) => `${stationKm.get(v)}  ${v.toFixed(1)}`,
        },
        grid: { color: t.grid, drawTicks: false },
        border: { display: false },
        title: { display: true, text: DISTANCE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
