// anyplot.ai
// fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 84, right: 40, bottom: 28, left: 36 };

// Constants
const PROBLEM = "Checkout API timeouts after the weekly release";
const SLANT = 0.5; // horizontal run of a bone per pixel of rise: bones lean away from the head
const RIB = 40; // length of a cause rib in px

// Columns: set these to your data's column names
const CATEGORY = "Category"; // role: category
const CAUSE = "Cause"; // role: cause
const SUB_CAUSE = "Sub-cause"; // role: sub_cause

// Data: replace this block with your own records, one object per row
const data = [
  { [CATEGORY]: "Code", [CAUSE]: "Unbounded retry loop", [SUB_CAUSE]: "No backoff on HTTP 503" },
  { [CATEGORY]: "Code", [CAUSE]: "N+1 query in cart service", [SUB_CAUSE]: null },
  { [CATEGORY]: "Code", [CAUSE]: "Leak in session cache", [SUB_CAUSE]: "Entries never expire" },
  { [CATEGORY]: "Infrastructure", [CAUSE]: "Pod CPU limits too low", [SUB_CAUSE]: "Copied from staging" },
  { [CATEGORY]: "Infrastructure", [CAUSE]: "Autoscaler reacts slowly", [SUB_CAUSE]: null },
  { [CATEGORY]: "Infrastructure", [CAUSE]: "Noisy neighbour on node", [SUB_CAUSE]: null },
  { [CATEGORY]: "Database", [CAUSE]: "Missing index on orders", [SUB_CAUSE]: null },
  { [CATEGORY]: "Database", [CAUSE]: "Connection pool exhausted", [SUB_CAUSE]: "Pool size left at default" },
  { [CATEGORY]: "Database", [CAUSE]: "Row locks on inventory", [SUB_CAUSE]: null },
  { [CATEGORY]: "Database", [CAUSE]: "Replica lag on reads", [SUB_CAUSE]: null },
  { [CATEGORY]: "Network", [CAUSE]: "DNS lookups time out", [SUB_CAUSE]: null },
  { [CATEGORY]: "Network", [CAUSE]: "TLS handshake per call", [SUB_CAUSE]: "Keep-alive disabled" },
  { [CATEGORY]: "Process", [CAUSE]: "Load test skipped", [SUB_CAUSE]: "Test cluster was down" },
  { [CATEGORY]: "Process", [CAUSE]: "Friday afternoon deploy", [SUB_CAUSE]: null },
  { [CATEGORY]: "Process", [CAUSE]: "No canary stage", [SUB_CAUSE]: null },
  { [CATEGORY]: "Monitoring", [CAUSE]: "Alert thresholds too loose", [SUB_CAUSE]: null },
  { [CATEGORY]: "Monitoring", [CAUSE]: "p99 latency not tracked", [SUB_CAUSE]: "Dashboard shows averages" },
  { [CATEGORY]: "Monitoring", [CAUSE]: "Logs sampled at 1 %", [SUB_CAUSE]: null },
];

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Bones: category → cause → its sub-causes, in the order of the records
const rows = data.filter((d) => d[CATEGORY] != null && d[CAUSE] != null);
const bones = Array.from(d3.group(rows, (d) => d[CATEGORY]), ([category, records]) => ({
  category,
  causes: Array.from(d3.group(records, (d) => d[CAUSE]), ([cause, recs]) => ({
    cause,
    subs: recs.map((d) => d[SUB_CAUSE]).filter((s) => s != null && s !== ""),
  })),
}));
const color = d3.scaleOrdinal().domain(bones.map((b) => b.category)).range(t.palette);

// Text widths are measured in the browser so ribs and spacing fit the labels
const probe = svg.append("text").attr("visibility", "hidden");
const textWidth = (str, size, weight = 400) =>
  probe.style("font-size", `${size}px`).style("font-weight", weight).text(str).node().getComputedTextLength();

// Head: the problem statement, wrapped into a box at the right end of the spine
const headW = 220;
const headLines = [];
for (const word of PROBLEM.split(" ")) {
  const last = headLines.length ? headLines[headLines.length - 1] : null;
  if (last !== null && textWidth(`${last} ${word}`, 19, 700) <= headW - 32) headLines[headLines.length - 1] = `${last} ${word}`;
  else headLines.push(word);
}
const headH = headLines.length * 25 + 30;
const spineY = margin.top + (height - margin.top - margin.bottom) / 2;
const headX = width - margin.right - headW;

// Rows of a bone, counted outward from the spine: each cause, then its sub-causes
const rowsPerBone = bones.map((b) => d3.sum(b.causes, (c) => 1 + c.subs.length));
const side = (i) => (i % 2 === 0 ? -1 : 1); // bones alternate above (-1) and below (+1)
const firstRow = Math.max(44, headH / 2 + 10);
const labelSpace = 44;
const maxRows = d3.max(rowsPerBone);
const rowH = Math.min(48,(spineY - margin.top - firstRow - labelSpace) / maxRows);

// Even spacing along the spine: each bone needs room for its widest rib on its own side
const ribExtent = d3.max(bones, (b) =>
  d3.max(b.causes, (c) => Math.max(RIB + 8 + textWidth(c.cause, 16), d3.max(c.subs, (s) => RIB + 14 + textWidth(s, 14)) ?? 0))
);
const boneRun = (n) => SLANT * (firstRow + (n - 1) * rowH + rowH * 0.9);
const leftNeed = boneRun(rowsPerBone[0]) + ribExtent;
const lastJoint = headX - 40;
const step = bones.length > 1 ? (lastJoint - margin.left - leftNeed) / (bones.length - 1) : 0;
const jointX = (i) => lastJoint - (bones.length - 1 - i) * step;

// Spine
svg.append("line")
  .attr("x1", margin.left).attr("x2", headX).attr("y1", spineY).attr("y2", spineY)
  .attr("stroke", t.inkSoft).attr("stroke-width", 6).attr("stroke-linecap", "round");

// Head box
svg.append("rect")
  .attr("x", headX).attr("y", spineY - headH / 2).attr("width", headW).attr("height", headH).attr("rx", 10)
  .attr("fill", t.elevatedBg).attr("stroke", t.ink).attr("stroke-width", 2.5);
svg.append("text")
  .attr("x", headX + headW / 2).attr("y", spineY - ((headLines.length - 1) * 25) / 2 + 7)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "19px").style("font-weight", 700)
  .selectAll("tspan").data(headLines).join("tspan")
  .attr("x", headX + headW / 2).attr("dy", (d, i) => (i === 0 ? 0 : 25)).text((d) => d);

// Bones, ribs and labels
const boneG = svg.selectAll("g.bone").data(bones).join("g").attr("class", "bone");
boneG.each(function (b, i) {
  const g = d3.select(this);
  const s = side(i);
  const c0 = color(b.category);
  const x0 = jointX(i);
  const at = (dist) => [x0 - SLANT * dist, spineY + s * dist]; // point on the bone at a distance from the spine
  const endDist = firstRow + (rowsPerBone[i] - 1) * rowH + rowH * 0.9;
  const [ex, ey] = at(endDist);

  g.append("line").attr("x1", x0).attr("y1", spineY).attr("x2", ex).attr("y2", ey)
    .attr("stroke", c0).attr("stroke-width", 4).attr("stroke-linecap", "round");

  let row = 0;
  for (const c of b.causes) {
    const dist = firstRow + row * rowH;
    const [bx, by] = at(dist);
    g.append("line").attr("x1", bx).attr("y1", by).attr("x2", bx - RIB).attr("y2", by)
      .attr("stroke", c0).attr("stroke-width", 2.5).attr("stroke-linecap", "round");
    g.append("text").attr("x", bx - RIB - 8).attr("y", by).attr("dy", "0.35em")
      .attr("text-anchor", "end").attr("fill", t.ink).style("font-size", "16px").text(c.cause);
    c.subs.forEach((sub, k) => {
      const lift = (k + 1) * rowH;
      const sx = bx - RIB / 2 - SLANT * lift;
      const sy = by + s * lift;
      g.append("line").attr("x1", bx - RIB / 2).attr("y1", by).attr("x2", sx).attr("y2", sy)
        .attr("stroke", c0).attr("stroke-width", 1.5);
      g.append("line").attr("x1", sx).attr("y1", sy).attr("x2", sx - 8).attr("y2", sy)
        .attr("stroke", c0).attr("stroke-width", 1.5);
      g.append("text").attr("x", sx - 14).attr("y", sy).attr("dy", "0.35em")
        .attr("text-anchor", "end").attr("fill", t.inkSoft).style("font-size", "14px").style("font-style", "italic")
        .text(sub);
    });
    row += 1 + c.subs.length;
  }

  // Category name at the outer end of the bone
  const labelW = textWidth(b.category, 17, 700) + 24;
  const ly = ey + s * 22;
  g.append("rect").attr("x", ex - labelW / 2).attr("y", ly - 15).attr("width", labelW).attr("height", 30).attr("rx", 15)
    .attr("fill", t.elevatedBg).attr("stroke", c0).attr("stroke-width", 2.5);
  g.append("text").attr("x", ex).attr("y", ly).attr("dy", "0.35em").attr("text-anchor", "middle")
    .attr("fill", t.ink).style("font-size", "17px").style("font-weight", 700).text(b.category);
});
probe.remove();

// Title
svg.append("text").attr("x", width / 2).attr("y", 44).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", 600)
  .text("fishbone-basic · javascript · d3 · anyplot.ai");
