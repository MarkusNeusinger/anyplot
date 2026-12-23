// anyplot.ai
// line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 92, right: 140, bottom: 78, left: 190 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const TRIP = "Trip";  // role: trip_id
const STATION = "Station";  // role: station
const DISTANCE = "Distance from Old Town (km)";  // role: distance_km
const TIME = "Time of day";  // role: time
const DIRECTION = "Direction";  // role: direction

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Campus line from the Old Town terminus out to the research campus
  const stations = [
    ["Old Town", 0], ["Library Square", 2.4], ["Museum Gate", 4.1], ["Medical School", 7.8],
    ["Student Village", 10.2], ["Botanic Garden", 14.6], ["Science Park", 17.3],
    ["Engineering Quad", 20.9], ["Research Labs", 25.8], ["Observatory Hill", 28.6],
    ["Synchrotron", 33.9], ["Innovation Campus", 37.5],
  ];
  const expressStops = new Set(["Old Town", "Medical School", "Science Park", "Research Labs", "Innovation Campus"]);
  const speed = { local: 0.9, express: 1.35 };  // km per minute between stops
  const dwell = { local: 1, express: 2 };  // minutes at each stop
  const headway = 2;  // minutes a following train keeps behind on the same track
  const day = Date.UTC(2026, 2, 2);
  const iso = (minute) => new Date(day + Math.round(minute) * 60000).toISOString().replace(".000", "");
  const trains = [];
  for (const dir of ["outbound", "inbound"]) {
    const order = dir === "outbound" ? stations : [...stations].reverse();
    const shift = dir === "outbound" ? 0 : 7;
    for (let m = 360 + shift; m <= 570; m += 20) trains.push({ dir, kind: "local", start: m, order });
    for (let m = 372 + shift; m <= 560; m += 40) trains.push({ dir, kind: "express", start: m, order });
  }
  // [arrival, departure] of a scheduled train at any point of the line
  const timesAt = (sched, km) => {
    const stop = sched.find(([k]) => k === km);
    if (stop) return [stop[1], stop[2]];
    for (let i = 1; i < sched.length; i++) {
      const [k0, , d0] = sched[i - 1];
      const [k1, a1] = sched[i];
      if ((km - k0) * (km - k1) < 0) {
        const pass = d0 + ((a1 - d0) * (km - k0)) / (k1 - k0);
        return [pass, pass];
      }
    }
    return null;
  };
  // Express trains get their paths first; a local then waits at a station until any
  // same-direction train that would catch it on the next section has passed
  trains.sort((a, b) => a.start - b.start);
  const done = [];
  for (const kind of ["express", "local"]) {
    for (const tr of trains.filter((x) => x.kind === kind)) {
      const stops = tr.order.filter(([name]) => kind === "local" || expressStops.has(name));
      const ahead = done.filter((o) => o.dir === tr.dir);
      tr.sched = [];
      let clock = tr.start;
      stops.forEach(([name, km], i) => {
        const arrive = clock;
        let depart = i === 0 || i === stops.length - 1 ? arrive : arrive + dwell[kind];
        if (i < stops.length - 1) {
          const nextKm = stops[i + 1][1];
          const run = Math.abs(nextKm - km) / speed[kind];
          let held = true;
          while (held) {
            held = false;
            for (const other of ahead) {
              const [, leaves] = timesAt(other.sched, km);
              const [reaches] = timesAt(other.sched, nextKm);
              if (leaves > depart - headway && reaches < depart + run + headway) {
                depart = leaves + headway;
                held = true;
              }
            }
          }
          clock = depart + run;
        }
        tr.sched.push([km, arrive, depart, name]);
      });
      done.push(tr);
    }
  }
  const rows = [];
  const serial = { outbound: 101, inbound: 102 };
  for (const tr of trains) {
    const id = `${tr.kind === "express" ? "X" : "L"}${serial[tr.dir]}`;
    serial[tr.dir] += 2;
    for (const [km, arrive, depart, name] of tr.sched) {
      rows.push({ [TRIP]: id, [STATION]: name, [DISTANCE]: km, [TIME]: iso(arrive), [DIRECTION]: tr.dir });
      if (Math.round(depart) !== Math.round(arrive)) {
        rows.push({ [TRIP]: id, [STATION]: name, [DISTANCE]: km, [TIME]: iso(depart), [DIRECTION]: tr.dir });
      }
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[TRIP] != null && d[DISTANCE] != null && d[TIME] != null && d[DIRECTION] != null)
  .map((d) => ({ ...d, when: new Date(d[TIME]) }));
const trips = d3.groups(rows, (d) => d[TRIP]).map(([id, pts]) => ({
  id,
  direction: pts[0][DIRECTION],
  pts: pts.sort((a, b) => a.when - b.when || 0),
}));
const directions = [...new Set(rows.map((d) => d[DIRECTION]))];
const color = d3.scaleOrdinal().domain(directions).range(t.palette);
const stationTicks = d3
  .groups(rows.filter((d) => d[STATION] != null), (d) => d[DISTANCE])
  .map(([km, pts]) => ({ km, name: pts[0][STATION] }))
  .sort((a, b) => a.km - b.km);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "Inter, 'Helvetica Neue', Arial, sans-serif");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const [t0, t1] = d3.extent(rows, (d) => d.when);
const x = d3.scaleUtc()
  .domain([d3.utcMinute.every(30).floor(t0), d3.utcMinute.every(30).ceil(t1)])
  .range([0, iw]);
const y = d3.scaleLinear().domain(d3.extent(rows, (d) => d[DISTANCE])).range([ih, 0]);

// Grid: one line per station and per hour, behind the trips
g.append("g").selectAll("line").data(stationTicks).join("line")
  .attr("x1", 0).attr("x2", iw).attr("y1", (d) => y(d.km)).attr("y2", (d) => y(d.km))
  .attr("stroke", t.grid).attr("stroke-width", 1);
const hours = x.ticks(d3.utcHour.every(1));
g.append("g").selectAll("line").data(hours).join("line")
  .attr("x1", (d) => x(d)).attr("x2", (d) => x(d)).attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid).attr("stroke-width", 1);
const onHour = (d) => +d3.utcHour.floor(d) === +d;
const halfHours = x.ticks(d3.utcMinute.every(30)).filter((d) => !onHour(d));
g.append("g").selectAll("line").data(halfHours).join("line")
  .attr("x1", (d) => x(d)).attr("x2", (d) => x(d)).attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid).attr("stroke-width", 1).attr("stroke-dasharray", "2,5");

// Axes: station names at their real distance on the left, kilometres on the right
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcMinute.every(30)).tickFormat(d3.utcFormat("%H:%M")).tickSize(6).tickPadding(8));
const yAxis = g.append("g")
  .call(d3.axisLeft(y).tickValues(stationTicks.map((d) => d.km))
    .tickFormat((km) => stationTicks.find((s) => s.km === km).name).tickSize(0).tickPadding(12));
const kmAxis = g.append("g").attr("transform", `translate(${iw},0)`)
  .call(d3.axisRight(y).tickValues(stationTicks.map((d) => d.km)).tickFormat(d3.format(".1f")).tickSize(0).tickPadding(12));
for (const ax of [xAxis, yAxis, kmAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll(".tick line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
yAxis.select(".domain").remove();
kmAxis.select(".domain").remove();
xAxis.selectAll(".tick text").style("font-size", (d) => (onHour(d) ? "15px" : "13px"))
  .style("font-weight", (d) => (onHour(d) ? "600" : "400"));

g.append("text").attr("x", iw / 2).attr("y", ih + 62).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").text(TIME);
g.append("text").attr("transform", "rotate(90)").attr("x", ih / 2).attr("y", -iw - 78)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "17px").text(DISTANCE);

// Trips: one connected line per run, flat where it stands at a station
const line = d3.line().x((d) => x(d.when)).y((d) => y(d[DISTANCE]));
g.append("g").selectAll("path").data(trips).join("path")
  .attr("d", (d) => line(d.pts))
  .attr("fill", "none")
  .attr("stroke", (d) => color(d.direction))
  .attr("stroke-width", 2.2)
  .attr("stroke-linejoin", "round")
  .attr("stroke-linecap", "round")
  .attr("stroke-opacity", 0.92)
  .append("title").text((d) => `${d.id} · ${d.direction}`);

// Legend: one entry per direction, above the plot on the right
const legend = svg.append("g").attr("transform", `translate(${margin.left + iw},${margin.top - 26})`);
const entries = legend.selectAll("g").data([...directions].reverse()).join("g")
  .attr("transform", (d, i) => `translate(${-i * 170 - 120},0)`);
entries.append("line").attr("x1", 0).attr("x2", 34).attr("y1", 0).attr("y2", 0)
  .attr("stroke", (d) => color(d)).attr("stroke-width", 4).attr("stroke-linecap", "round");
entries.append("text").attr("x", 44).attr("y", 5).attr("fill", t.inkSoft).style("font-size", "15px").text((d) => d);
legend.append("text").attr("x", -directions.length * 170 + 30).attr("y", 5).attr("text-anchor", "end")
  .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600").text(DIRECTION);

// Title
const title = "Campus Line Morning Service · line-marey-timetable · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 44).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`)
  .style("font-weight", "600").text(title);
