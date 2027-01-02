// anyplot.ai
// line-training-load-pmc: Training Load Performance Management Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 125, right: 90, bottom: 70, left: 85 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const stripH = 170; // own strip for the daily TSS bars, below the lines
const stripGap = 40;
const mainH = ih - stripH - stripGap; // height of the CTL / ATL / TSB panel

// Columns: set these to your data's column names
const DATE = "date";  // role: date
const TSS = "tss";  // role: tss
const CTL = "ctl";  // role: ctl
const ATL = "atl";  // role: atl
const TSB = "tsb";  // role: tsb

// Data: 180-day cycling season (Oct 2025 – Mar 2026), one row per day
let _seed = 42; // seeded LCG, the browser has no seeded Math.random
const rng = () => { _seed = (1664525 * _seed + 1013904223) >>> 0; return _seed / 4294967296; };
const N = 180;
const DAY_MS = 86400000;
const startMs = Date.UTC(2025, 9, 1);

// Periodized TSS: 6-wk build → 8-wk peak → 6-wk race prep → 6-wk taper
const tssRaw = Array.from({ length: N }, (_, i) => {
  const week = Math.floor(i / 7);
  const dow = i % 7; // 0=Mon … 6=Sun
  if (dow === 6) return 0; // Sunday always rest
  if (dow === 2 && rng() < 0.45) return 0; // occasional Wednesday rest

  let base;
  if (week < 6)       base = 55 + week * 6;         // build:   55 → 85
  else if (week < 14) base = 88 + (week - 6) * 4;   // peak:    88 → 116
  else if (week < 20) base = 112 + (week - 14) * 3; // race:   112 → 127
  else                base = 130 - (week - 20) * 17; // taper:  130 → 45

  const dayMult = [0.85, 1.25, 0.7, 1.1, 0.75, 1.35, 0][dow];
  const jitter = (rng() - 0.5) * 20;
  return Math.max(0, Math.round(base * dayMult + jitter));
});

// EWMA: CTL (42-day fitness) and ATL (7-day fatigue) take in the same day's TSS;
// TSB = yesterday's CTL − yesterday's ATL
const ctlSeries = [];
const atlSeries = [];
for (let i = 0; i < N; i++) {
  const ctlPrev = i === 0 ? 0 : ctlSeries[i - 1];
  const atlPrev = i === 0 ? 0 : atlSeries[i - 1];
  ctlSeries.push(ctlPrev + (tssRaw[i] - ctlPrev) / 42);
  atlSeries.push(atlPrev + (tssRaw[i] - atlPrev) / 7);
}

const data = tssRaw.map((tssValue, i) => ({
  [DATE]: new Date(startMs + i * DAY_MS).toISOString().slice(0, 10),
  [TSS]: tssValue,
  [CTL]: ctlSeries[i],
  [ATL]: atlSeries[i],
  [TSB]: i === 0 ? 0 : ctlSeries[i - 1] - atlSeries[i - 1],
}));

// Plot: reads only data and the constants above
const days = data.filter((d) => d[DATE] != null).map((d) => ({ ...d, day: new Date(d[DATE]) }));

// --- SVG mount -------------------------------------------------------------
const svg = d3.select("#container")
  .append("svg").attr("width", width).attr("height", height)
  .style("font-family", "system-ui, -apple-system, sans-serif");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Clip path for data layers
svg.append("defs").append("clipPath").attr("id", "clip")
  .append("rect").attr("width", iw).attr("height", mainH);
svg.select("defs").append("clipPath").attr("id", "clip-strip")
  .append("rect").attr("width", iw).attr("height", stripH);

// --- Scales ----------------------------------------------------------------
const x = d3.scaleUtc().domain(d3.extent(days, (d) => d.day)).range([0, iw]);

const ctlAtlMax = d3.max(days, (d) => Math.max(d[CTL], d[ATL])) * 1.12;
const yLeft = d3.scaleLinear().domain([0, ctlAtlMax]).nice().range([mainH, 0]);

const tsbExtent = Math.max(
  Math.abs(d3.min(days, (d) => d[TSB])),
  d3.max(days, (d) => d[TSB])
) * 1.25;
const yRight = d3.scaleLinear().domain([-tsbExtent, tsbExtent]).nice().range([mainH, 0]);

const tssMax = d3.max(days, (d) => d[TSS]) || 1;
const tssStep = tssMax > 400 ? 100 : 50;
const tssTop = Math.ceil(tssMax / tssStep) * tssStep;
const yTSS = d3.scaleLinear().domain([0, tssTop]).range([stripH, 0]);
const tssTicks = d3.range(0, tssTop + 1, tssStep);
const stripY = mainH + stripGap;

// --- Gridlines (y-left ticks, horizontal) ---------------------------------
const yTicks = yLeft.ticks(6);
g.append("g").selectAll("line.grid").data(yTicks).join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => yLeft(d)).attr("y2", (d) => yLeft(d))
  .attr("stroke", t.grid).attr("stroke-width", 1);

// --- TSB zero reference line ----------------------------------------------
g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", yRight(0)).attr("y2", yRight(0))
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "5,5").attr("opacity", 0.55);

// --- TSS bars (raw daily load, behind all other elements) -----------------
const barW = Math.max(1.5, (iw / days.length) * 0.85);
const strip = g.append("g").attr("transform", `translate(0,${stripY})`);
strip.append("g").selectAll("line.grid").data(tssTicks).join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => yTSS(d)).attr("y2", (d) => yTSS(d))
  .attr("stroke", t.grid).attr("stroke-width", 1);
const tssLayer = strip.append("g").attr("clip-path", "url(#clip-strip)");
tssLayer.selectAll("rect").data(days.filter((d) => d[TSS] != null)).join("rect")
  .attr("x", (d) => x(d.day) - barW / 2)
  .attr("y", (d) => yTSS(d[TSS]))
  .attr("width", barW)
  .attr("height", (d) => stripH - yTSS(d[TSS]))
  .attr("fill", t.inkSoft)
  .attr("opacity", 0.5);

// --- TSB filled area (two-toned: blue = fresh/positive, red = fatigued/negative)
const curve = d3.curveMonotoneX;
const areaPos = d3.area().curve(curve).defined((d) => d[TSB] != null)
  .x((d) => x(d.day)).y0(yRight(0)).y1((d) => yRight(Math.max(0, d[TSB])));
const areaNeg = d3.area().curve(curve).defined((d) => d[TSB] != null)
  .x((d) => x(d.day)).y0(yRight(0)).y1((d) => yRight(Math.min(0, d[TSB])));
const lineTSB = d3.line().curve(curve).defined((d) => d[TSB] != null)
  .x((d) => x(d.day)).y((d) => yRight(d[TSB]));

const tsbLayer = g.append("g").attr("clip-path", "url(#clip)");
tsbLayer.append("path").datum(days)
  .attr("d", areaPos)
  .attr("fill", t.palette[2])   // #4467A3 blue = fresh
  .attr("opacity", 0.32);
tsbLayer.append("path").datum(days)
  .attr("d", areaNeg)
  .attr("fill", t.palette[4])   // #AE3030 red = fatigued
  .attr("opacity", 0.3);
tsbLayer.append("path").datum(days)
  .attr("d", lineTSB)
  .attr("fill", "none")
  .attr("stroke", t.palette[2])
  .attr("stroke-width", 1.5)
  .attr("opacity", 0.65);

// --- CTL line (fitness, Imprint pos 0 = brand green #009E73) -------------
const lineCTL = d3.line().curve(curve).defined((d) => d[CTL] != null)
  .x((d) => x(d.day)).y((d) => yLeft(d[CTL]));
const lineATL = d3.line().curve(curve).defined((d) => d[ATL] != null)
  .x((d) => x(d.day)).y((d) => yLeft(d[ATL]));

const lineLayer = g.append("g").attr("clip-path", "url(#clip)");
lineLayer.append("path").datum(days)
  .attr("d", lineCTL)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])   // #009E73 brand green = Fitness (CTL)
  .attr("stroke-width", 3);
lineLayer.append("path").datum(days)
  .attr("d", lineATL)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])   // #C475FD lavender = Fatigue (ATL)
  .attr("stroke-width", 2.5);

// --- Axes ------------------------------------------------------------------
const dateFmt = d3.utcFormat("%b '%y");

const xAx = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcMonth.every(1)).tickFormat(dateFmt));
xAx.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAx.selectAll("line").attr("stroke", t.grid);
xAx.select(".domain").attr("stroke", t.inkSoft);

const yAxL = g.append("g").call(d3.axisLeft(yLeft).ticks(6));
yAxL.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxL.selectAll("line").attr("stroke", t.grid);
yAxL.select(".domain").attr("stroke", t.inkSoft);

const yAxR = g.append("g").attr("transform", `translate(${iw},0)`)
  .call(d3.axisRight(yRight).ticks(6));
yAxR.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxR.selectAll("line").attr("stroke", t.grid);
yAxR.select(".domain").attr("stroke", t.inkSoft);

const yAxS = strip.append("g").call(d3.axisLeft(yTSS).tickValues(tssTicks));
yAxS.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxS.selectAll("line").attr("stroke", t.grid);
yAxS.select(".domain").attr("stroke", t.inkSoft);

// --- Axis labels -----------------------------------------------------------
svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + mainH / 2))
  .attr("y", 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px")
  .text("Fitness / Fatigue (CTL, ATL)");

svg.append("text")
  .attr("transform", "rotate(90)")
  .attr("x", margin.top + mainH / 2)
  .attr("y", -(width - 24))
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px")
  .text("Form / TSB");

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + stripY + stripH / 2))
  .attr("y", 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px")
  .text("Daily TSS");

// --- Legend ---------------------------------------------------------------
const lItems = [
  { label: "Fitness (CTL)", type: "line", stroke: t.palette[0], sw: 3 },
  { label: "Fatigue (ATL)", type: "line", stroke: t.palette[1], sw: 2.5 },
  { label: "Form+ / Fresh",  type: "rect", fill: t.palette[2], opacity: 0.5 },
  { label: "Form− / Fatigued", type: "rect", fill: t.palette[4], opacity: 0.6 },
  { label: "Daily TSS",     type: "rect", fill: t.inkSoft,    opacity: 0.4 },
];
// One row between title and plot: measure each text, then centre the row.
const lH = 36;
const legendY = 72;
const leg = svg.append("g");
const legFrame = leg.append("rect")
  .attr("height", lH).attr("y", 0)
  .attr("fill", t.elevatedBg).attr("rx", 5)
  .attr("stroke", t.grid).attr("stroke-width", 1);

let cursor = 16;
lItems.forEach((item) => {
  const cy = lH / 2;
  if (item.type === "line") {
    leg.append("line")
      .attr("x1", cursor).attr("x2", cursor + 30).attr("y1", cy).attr("y2", cy)
      .attr("stroke", item.stroke).attr("stroke-width", item.sw);
  } else {
    leg.append("rect")
      .attr("x", cursor).attr("y", cy - 7).attr("width", 30).attr("height", 14)
      .attr("fill", item.fill).attr("opacity", item.opacity);
  }
  const label = leg.append("text")
    .attr("x", cursor + 38).attr("y", cy + 5)
    .attr("fill", t.inkSoft).style("font-size", "14px")
    .text(item.label);
  cursor += 38 + label.node().getBBox().width + 32;
});
const lW = cursor - 32 + 16;
legFrame.attr("width", lW);
leg.attr("transform", `translate(${(width - lW) / 2},${legendY})`);

// --- Hover: one invisible column per day over the lines and one over each bar
const fmtDay = d3.utcFormat("%d %b %Y");
const fmt1 = d3.format(".1f");
const colW = iw / days.length;
const dayText = (d) =>
  `${fmtDay(d.day)}\nDaily TSS: ${d[TSS]}\nFitness (CTL): ${fmt1(d[CTL])}\nFatigue (ATL): ${fmt1(d[ATL])}\nForm (TSB): ${fmt1(d[TSB])}`;
g.append("g").selectAll("rect.hover-main").data(days).join("rect")
  .attr("x", (d) => x(d.day) - colW / 2).attr("y", 0)
  .attr("width", colW).attr("height", mainH)
  .attr("fill", "transparent")
  .append("title").text(dayText);
strip.append("g").selectAll("rect.hover-strip").data(days).join("rect")
  .attr("x", (d) => x(d.day) - colW / 2).attr("y", 0)
  .attr("width", colW).attr("height", stripH)
  .attr("fill", "transparent")
  .append("title").text(dayText);

// --- Title ----------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("line-training-load-pmc · javascript · d3 · anyplot.ai");
