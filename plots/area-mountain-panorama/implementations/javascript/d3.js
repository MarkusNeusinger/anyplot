// anyplot.ai
// area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
// Library: d3 7.9.0 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-30

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 65, bottom: 70, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const theme = window.ANYPLOT_THEME;

// Constants
const ANCHOR = "Matterhorn"; // the summit the panorama is built around
const COMPASS = ["S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW", "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE"];

// Columns: set these to your data's column names
const ANGLE = "angle_deg"; // role: angle_deg
const ELEV = "elevation_m"; // role: elevation_m
const PEAK = "peak"; // role: peak

// Data: replace this block with your own records, one object per sample
const data = (() => {
  // Deterministic Park-Miller LCG
  let rngSeed = 42;
  const rand = () => { rngSeed = (rngSeed * 16807) % 2147483647; return rngSeed / 2147483647; };
  // Wallis 4000-m peaks: ls/rs = left/right slope (m/°), named = labeled summit
  const peakDefs = [
    { name: "Dom",           angle: 200, elev: 4545, ls: 120, rs: 200, named: true  },
    { name: "Täschhorn",     angle: 207, elev: 4491, ls: 180, rs: 150, named: false },
    { name: "Alphubel",      angle: 215, elev: 4206, ls: 100, rs: 120, named: true  },
    { name: "Allalinhorn",   angle: 225, elev: 4027, ls: 110, rs:  90, named: true  },
    { name: "Rimpfischhorn", angle: 232, elev: 4199, ls: 140, rs: 120, named: false },
    { name: "Strahlhorn",    angle: 238, elev: 4190, ls:  90, rs: 110, named: true  },
    { name: "Monte Rosa",    angle: 248, elev: 4634, ls: 130, rs: 160, named: true  },
    { name: "Liskamm",       angle: 257, elev: 4527, ls: 180, rs: 200, named: true  },
    { name: "Castor",        angle: 263, elev: 4223, ls: 200, rs: 200, named: false },
    { name: "Pollux",        angle: 267, elev: 4092, ls: 200, rs: 180, named: false },
    { name: "Breithorn",     angle: 273, elev: 4164, ls: 150, rs: 100, named: true  },
    { name: "Matterhorn",    angle: 283, elev: 4478, ls: 280, rs: 320, named: true  },
    { name: "Dent Blanche",  angle: 297, elev: 4358, ls: 120, rs: 140, named: true  },
    { name: "Ob. Gabelhorn", angle: 305, elev: 4063, ls: 130, rs: 110, named: true  },
    { name: "Zinalrothorn",  angle: 314, elev: 4221, ls: 120, rs: 130, named: true  },
    { name: "Weisshorn",     angle: 324, elev: 4506, ls: 100, rs:  80, named: true  },
  ];
  // Skyline: piecewise-linear tent functions with asymmetric slopes, plus rocky jitter
  const floor = 3100;
  return Array.from({ length: 1401 }, (_, i) => {
    const angle = Math.round((192 + i * 0.1) * 10) / 10;
    let elev = floor;
    for (const p of peakDefs) {
      const da = angle - p.angle;
      elev = Math.max(elev, da < 0 ? p.elev + da * p.ls : p.elev - da * p.rs);
    }
    // Rocky noise only well above the valley floor; summit samples stay exact
    const apex = peakDefs.find((p) => p.angle === angle);
    const blend = Math.max(0, Math.min(1, (elev - floor - 80) / 300));
    const noisy = elev + (rand() - 0.5) * 55 * blend;
    return {
      [ANGLE]: angle,
      [ELEV]: apex ? apex.elev : Math.round(noisy),
      [PEAK]: apex && apex.named ? apex.name : null,
    };
  });
})();

// Plot
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const defs = svg.append("defs");
defs.append("clipPath").attr("id", "clip-inner")
  .append("rect").attr("width", iw).attr("height", ih);

// Sky gradient (vertical, top → horizon)
const skyGrad = defs.append("linearGradient")
  .attr("id", "grad-sky").attr("x1", "0").attr("y1", "0").attr("x2", "0").attr("y2", "1");
const skyStops = theme === "light"
  ? [["0%", "#6FB2D2"], ["65%", "#BDD9EE"], ["100%", "#DCEEF8"]]
  : [["0%", "#030A12"], ["65%", "#0B1A28"], ["100%", "#15283A"]];
skyGrad.selectAll("stop").data(skyStops).join("stop")
  .attr("offset", (d) => d[0]).attr("stop-color", (d) => d[1]);

// Silhouette gradient (rock face: lighter at the crest, darker at the base)
const silGrad = defs.append("linearGradient")
  .attr("id", "grad-sil").attr("x1", "0").attr("y1", "0").attr("x2", "0").attr("y2", "1");
silGrad.selectAll("stop").data([["0%", "#1E3044"], ["100%", "#0C1520"]]).join("stop")
  .attr("offset", (d) => d[0]).attr("stop-color", (d) => d[1]);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
g.append("rect").attr("clip-path", "url(#clip-inner)")
  .attr("width", iw).attr("height", ih).attr("fill", "url(#grad-sky)");

// Scales
const [angleMin, angleMax] = d3.extent(data, (d) => d[ANGLE]);
const elevMax = d3.max(data, (d) => d[ELEV]);
const x = d3.scaleLinear().domain([angleMin, angleMax]).range([0, iw]);
const y = d3.scaleLinear()
  .domain([d3.min(data, (d) => d[ELEV]) - 50, elevMax * 1.165]).range([ih, 0]);
const gridTicks = y.ticks(8).filter((v) => v > y.domain()[0] + 50 && v < elevMax);

// Silhouette area and ridgeline
g.append("path").datum(data)
  .attr("clip-path", "url(#clip-inner)")
  .attr("d", d3.area().x((d) => x(d[ANGLE])).y0(ih).y1((d) => y(d[ELEV])).defined((d) => Number.isFinite(d[ELEV]) && Number.isFinite(d[ANGLE])).curve(d3.curveLinear))
  .attr("fill", "url(#grad-sil)");
g.append("path").datum(data)
  .attr("clip-path", "url(#clip-inner)")
  .attr("d", d3.line().x((d) => x(d[ANGLE])).y((d) => y(d[ELEV])).defined((d) => Number.isFinite(d[ELEV]) && Number.isFinite(d[ANGLE])).curve(d3.curveLinear))
  .attr("fill", "none")
  .attr("stroke", theme === "light" ? "#2C3E52" : "#476278")
  .attr("stroke-width", 1.2);

// Gridlines and y axis (elevation in metres)
g.selectAll(".grid").data(gridTicks).join("line").attr("class", "grid")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => y(d)).attr("y2", (d) => y(d))
  .attr("stroke", t.grid).attr("stroke-width", 0.7);
const yAxisG = g.append("g").call(
  d3.axisLeft(y).tickValues(gridTicks).tickFormat((d) => `${d} m`).tickSize(5)
);
yAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
yAxisG.selectAll(".tick line").attr("stroke", t.inkSoft);
yAxisG.select(".domain").attr("stroke", t.inkSoft);
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -80)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "17px")
  .text("Elevation (m)");

// Compass bearings along the bottom, every 22.5°
const bearings = d3.range(Math.ceil(angleMin / 22.5), Math.floor(angleMax / 22.5) + 1)
  .map((k) => ({ angle: k * 22.5, label: COMPASS[(((k - 8) % 16) + 16) % 16] }));
g.selectAll(".bearing").data(bearings).join("text").attr("class", "bearing")
  .attr("x", (d) => x(d.angle)).attr("y", ih + 30)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "15px")
  .text((d) => d.label);
g.append("text").attr("x", iw / 2).attr("y", ih + 58).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").text("Compass bearing");

// Peak annotations: stagger each label to the lowest level that clears the labels placed so far
const summits = data.filter((d) => d[PEAK] != null && Number.isFinite(d[ELEV])).map((d) => ({
  name: d[PEAK], elev: d[ELEV], px: x(d[ANGLE]), py: y(d[ELEV]), anchor: d[PEAK] === ANCHOR,
}));
const LEVEL_STEP = 50;
const labelHalf = (s) => s.name.length * (s.anchor ? 5.6 : 5.0) + 12;
summits.forEach((s, i) => {
  const labelY = (level) => s.py - 34 - level * LEVEL_STEP;
  s.level = d3.range(40).find((l) => summits.slice(0, i).every((o) =>
    Math.abs(o.px - s.px) >= labelHalf(o) + labelHalf(s) + 4 || Math.abs(o.labelY - labelY(l)) >= 46)) ?? 0;
  s.labelY = labelY(s.level);
});

const lineColor = theme === "light" ? "#8AABBF" : "#6F8CA0";
const dotColor = theme === "light" ? "#B0CCDA" : "#8AA4B6";
const peaks = g.selectAll(".peak").data(summits).join("g").attr("class", "peak");
peaks.append("line")
  .attr("x1", (s) => s.px).attr("x2", (s) => s.px)
  .attr("y1", (s) => s.py - (s.anchor ? 7 : 5)).attr("y2", (s) => s.labelY + (s.anchor ? 30 : 26))
  .attr("stroke", (s) => (s.anchor ? t.palette[0] : lineColor))
  .attr("stroke-width", (s) => (s.anchor ? 2 : 1))
  .attr("stroke-dasharray", (s) => (s.anchor ? null : "3,2"));
peaks.append("circle")
  .attr("cx", (s) => s.px).attr("cy", (s) => s.py).attr("r", (s) => (s.anchor ? 5 : 3))
  .attr("fill", (s) => (s.anchor ? t.palette[0] : dotColor));
peaks.append("text")
  .attr("x", (s) => s.px).attr("y", (s) => s.labelY).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-weight", (s) => (s.anchor ? "700" : "600"))
  .style("font-size", (s) => (s.anchor ? "19px" : "15px"))
  .text((s) => s.name);
peaks.append("text")
  .attr("x", (s) => s.px).attr("y", (s) => s.labelY + (s.anchor ? 22 : 18)).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", (s) => (s.anchor ? "16px" : "14px"))
  .text((s) => `${s.elev} m`);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("area-mountain-panorama · javascript · d3 · anyplot.ai");
