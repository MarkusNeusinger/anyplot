// anyplot.ai
// area-daylight-twilight: Daylight and Twilight Chart over the Year
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 138, right: 40, bottom: 74, left: 96 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants: the bands from the darkest to the lightest
const BANDS = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"];
const DAY_HOURS = 24;  // the clock axis always spans one whole day
const PLACE ="Oslo, Norway · Europe/Oslo (CET/CEST)";
const PURPOSE = "Hours of natural light for planning outdoor light exposure in seasonal affective disorder care";

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const ASTRO_DAWN = "Astronomical dawn";  // role: astronomical_dawn
const NAUTICAL_DAWN = "Nautical dawn";  // role: nautical_dawn
const CIVIL_DAWN = "Civil dawn";  // role: civil_dawn
const SUNRISE = "Sunrise";  // role: sunrise
const SUNSET = "Sunset";  // role: sunset
const CIVIL_DUSK = "Civil dusk";  // role: civil_dusk
const NAUTICAL_DUSK = "Nautical dusk";  // role: nautical_dusk
const ASTRO_DUSK = "Astronomical dusk";  // role: astronomical_dusk

// Data: replace this block with your own records, one object per row, times as local clock hours (5.5 or "05:30") and null when the event does not occur
const LAT = 59.91;
const LON = 10.75;
const YEAR = 2025;
const RAD = Math.PI / 180;
const sunAt = (jd) => {
  // NOAA solar position: declination (radians) and equation of time (minutes)
  const jc = (jd - 2451545) / 36525;
  const l0 = (280.46646 + jc * (36000.76983 + jc * 0.0003032)) % 360;
  const m = 357.52911 + jc * (35999.05029 - 0.0001537 * jc);
  const e = 0.016708634 - jc * (0.000042037 + 0.0000001267 * jc);
  const c = Math.sin(m * RAD) * (1.914602 - jc * (0.004817 + 0.000014 * jc))
    + Math.sin(2 * m * RAD) * (0.019993 - 0.000101 * jc) + Math.sin(3 * m * RAD) * 0.000289;
  const omega = 125.04 - 1934.136 * jc;
  const lambda = l0 + c - 0.00569 - 0.00478 * Math.sin(omega * RAD);
  const eps = 23 + (26 + (21.448 - jc * (46.815 + jc * (0.00059 - jc * 0.001813))) / 60) / 60
    + 0.00256 * Math.cos(omega * RAD);
  const y = Math.tan((eps * RAD) / 2) ** 2;
  const eot = (4 / RAD) * (y * Math.sin(2 * l0 * RAD) - 2 * e * Math.sin(m * RAD)
    + 4 * e * y * Math.sin(m * RAD) * Math.cos(2 * l0 * RAD) - 0.5 * y * y * Math.sin(4 * l0 * RAD)
    - 1.25 * e * e * Math.sin(2 * m * RAD));
  return { decl: Math.asin(Math.sin(eps * RAD) * Math.sin(lambda * RAD)), eot };
};
const eventUtcMinutes = (jd0, altitude, side) => {
  // side -1 for the morning event, +1 for the evening one; refined at the event's own time
  let minutes = 720 - 4 * LON;
  for (let i = 0; i < 3; i++) {
    const { decl, eot } = sunAt(jd0 + minutes / 1440);
    const cosH = (Math.sin(altitude * RAD) - Math.sin(LAT * RAD) * Math.sin(decl))
      / (Math.cos(LAT * RAD) * Math.cos(decl));
    if (Math.abs(cosH) > 1) return null;
    minutes = 720 - 4 * LON - eot + (side * 4 * Math.acos(cosH)) / RAD;
  }
  return minutes;
};
const lastSundayUtc = (month) => {
  const last = new Date(Date.UTC(YEAR, month + 1, 0));
  return Date.UTC(YEAR, month, last.getUTCDate() - last.getUTCDay(), 1);
};
const dstStart = lastSundayUtc(2);
const dstEnd = lastSundayUtc(9);
const EVENTS = [
  [ASTRO_DAWN, ASTRO_DUSK, -18],
  [NAUTICAL_DAWN, NAUTICAL_DUSK, -12],
  [CIVIL_DAWN, CIVIL_DUSK, -6],
  [SUNRISE, SUNSET, -0.833],
];
const data = d3.utcDays(new Date(Date.UTC(YEAR, 0, 1)), new Date(Date.UTC(YEAR + 1, 0, 1))).map((day) => {
  const jd0 = day.getTime() / 86400000 + 2440587.5;
  const row = { [DATE]: day.toISOString().slice(0, 10) };
  for (const [dawnColumn, duskColumn, altitude] of EVENTS) {
    for (const [column, side] of [[dawnColumn, -1], [duskColumn, 1]]) {
      const utc = eventUtcMinutes(jd0, altitude, side);
      if (utc == null) {
        row[column] = null;
        continue;
      }
      const instant = day.getTime() + utc * 60000;
      const offset = instant >= dstStart && instant < dstEnd ? 120 : 60;
      const local = (Math.round(utc + offset) % 1440 + 1440) % 1440;
      row[column] = Math.round((local / 60) * 1000) / 1000;
    }
  }
  return row;
});

// Plot: reads only data and the constants above
const toHours = (value) => {
  if (value == null) return null;
  const [h, m = 0] = String(value).split(":").map(Number);
  const hours = h + m / 60;
  return Number.isFinite(hours) ? ((hours % DAY_HOURS) + DAY_HOURS) % DAY_HOURS : null;
};
const BORDERS = [
  [ASTRO_DAWN, ASTRO_DUSK],
  [NAUTICAL_DAWN, NAUTICAL_DUSK],
  [CIVIL_DAWN, CIVIL_DUSK],
  [SUNRISE, SUNSET],
];
const days = data
  .filter((d) => d[DATE] != null)
  .map((d) => ({ ...d, day: new Date(d[DATE]) }))
  .sort((a, b) => a.day - b.day);

// One cell per day and band: night fills the whole day, each lighter band is painted over the darker one.
// The below-border stretch of a night runs from its dusk to the next morning's dawn, so the part after
// midnight lands on the next date; a night without both ends is not drawn, which closes the band cleanly.
const below = BORDERS.map(([dawnColumn, duskColumn]) => {
  const pieces = days.map(() => []);
  days.forEach((d, i) => {
    const dawn = toHours(d[dawnColumn]);
    const dusk = toHours(d[duskColumn]);
    if (i === 0 && dawn != null && dusk != null) pieces[0].push([0, dawn]);
    const nextDawn = toHours(days[Math.min(i + 1, days.length - 1)][dawnColumn]);
    if (dusk == null || nextDawn == null) return;
    const start = dusk < DAY_HOURS / 2 ? dusk + DAY_HOURS : dusk;
    if (start >= DAY_HOURS + nextDawn) return;
    if (start < DAY_HOURS) pieces[i].push([start, DAY_HOURS]);
    if (i + 1 < days.length) pieces[i + 1].push([Math.max(start, DAY_HOURS) - DAY_HOURS, nextDawn]);
  });
  return pieces;
});
const cells = [];
days.forEach((d, i) => {
  cells.push({ day: d.day, level: 0, lo: 0, hi: DAY_HOURS });
  const events = BORDERS.map(([dawn, dusk]) => [toHours(d[dawn]), toHours(d[dusk])]);
  events.forEach(([dawn, dusk], k) => {
    const level = k + 1;
    if (dawn == null && dusk == null && !events.slice(k + 1).some(([a, b]) => a != null || b != null)) return;
    let cursor = 0;
    for (const [lo, hi] of [...below[k][i]].sort((a, b) => a[0] - b[0])) {
      if (lo > cursor) cells.push({ day: d.day, level, lo: cursor, hi: lo });
      cursor = Math.max(cursor, hi);
    }
    if (cursor < DAY_HOURS) cells.push({ day: d.day, level, lo: cursor, hi: DAY_HOURS });
  });
});

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const first = days[0].day;
const last = d3.utcDay.offset(days[days.length - 1].day, 1);
const x = d3.scaleUtc().domain([first, last]).range([0, iw]);
const y = d3.scaleLinear().domain([0, DAY_HOURS]).range([ih, 0]);

// Imprint sequential fields ramp, stepped so that night sits at its dark end and daylight at its light end
const ramp = d3.scaleLinear().domain(t.seqFields.map(([p]) => p)).range(t.seqFields.map(([, c]) => c));
const nightAtHigh = d3.lab(ramp(1)).l < d3.lab(ramp(0)).l;
const steps = BANDS.length - 1;
const bandColor = (level) => ramp(nightAtHigh ? 1 - level / steps : level / steps);

// Bands
svg.append("clipPath").attr("id", "plot-area").append("rect").attr("width", iw).attr("height", ih);
g.append("g")
  .attr("clip-path", "url(#plot-area)")
  .attr("shape-rendering", "crispEdges")
  .selectAll("rect")
  .data(cells)
  .join("rect")
  .attr("x", (d) => x(d.day))
  .attr("width", (d) => x(d3.utcDay.offset(d.day, 1)) - x(d.day) + 0.6)
  .attr("y", (d) => y(d.hi))
  .attr("height", (d) => y(d.lo) - y(d.hi))
  .attr("fill", (d) => bandColor(d.level));

// Hour and month guides over the bands
const guides = g.append("g").attr("stroke", t.grid).attr("stroke-width", 1);
guides.selectAll("line.hour").data(d3.range(1, DAY_HOURS)).join("line")
  .attr("x1", 0).attr("x2", iw).attr("y1", (h) => y(h)).attr("y2", (h) => y(h));
guides.selectAll("line.month").data(x.ticks(d3.utcMonth.every(1)).slice(1)).join("line")
  .attr("x1", (m) => x(m)).attr("x2", (m) => x(m)).attr("y1", 0).attr("y2", ih);

// Axes
const monthMid = d3.utcMonths(first, last).map((m) => new Date((m.getTime() + d3.utcMonth.offset(m, 1).getTime()) / 2));
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(monthMid).tickFormat(d3.utcFormat("%b")).tickSize(0).tickPadding(12));
const yAxis = g.append("g")
  .call(d3.axisLeft(y).ticks(DAY_HOURS).tickFormat((h) => `${String(h).padStart(2, "0")}:00`).tickSize(6).tickPadding(8));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").remove();
}
g.append("text").attr("x", iw / 2).attr("y", ih + 58).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px").text(DATE);
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -72)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px").text("Local clock time (hh:mm)");

// Legend: the bands in their order from night to daylight
const legend = svg.append("g");
let offsetX = 0;
BANDS.forEach((band, level) => {
  const item = legend.append("g").attr("transform", `translate(${offsetX},0)`);
  item.append("rect").attr("width", 26).attr("height", 18).attr("rx", 3)
    .attr("fill", bandColor(level)).attr("stroke", t.inkSoft).attr("stroke-width", 0.8);
  const label = item.append("text").attr("x", 34).attr("y", 14).attr("fill", t.inkSoft)
    .style("font-size", "15px").text(band);
  offsetX += 34 + label.node().getComputedTextLength() + 34;
});
legend.attr("transform", `translate(${(width - (offsetX - 34)) / 2},${margin.top - 40})`);

// Title
const title = `Daylight in ${PLACE}, ${first.getUTCFullYear()} · area-daylight-twilight · javascript · d3 · anyplot.ai`;
svg.append("text").attr("x", width / 2).attr("y", 42).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.max(16, Math.round(22 * Math.min(1, 67 / title.length)))}px`)
  .style("font-weight", "600").text(title);
svg.append("text").attr("x", width / 2).attr("y", 70).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "15px").text(PURPOSE);
