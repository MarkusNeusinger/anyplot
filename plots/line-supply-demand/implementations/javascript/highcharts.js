// anyplot.ai
// line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const MONEY_UNIT = "thousand dollars per month"; // quantity unit × price unit
// the unit in parentheses of a column name, "Price (dollars per tonne)" → "dollars per tonne"
const unitOf = (name) => (name.match(/\(([^)]*)\)\s*$/) || [, ""])[1];
const fmt = (v, digits) => Number(v.toPrecision(digits)).toLocaleString("en-US");

// Columns: set these to your data's column names
const CURVE = "Curve"; // role: curve
const QUANTITY = "Quantity (thousand tonnes per month)"; // role: quantity
const PRICE = "Price (dollars per tonne)"; // role: price

// Data: replace this block with your own records, one object per row
// Recycled aluminium scrap: buyers are remelt plants, sellers are scrap processors
const quantities = Array.from({ length: 141 }, (_, i) => i / 2);
const curveFormulas = [
  ["Demand", (q) => 2400 - 30 * q],
  ["Supply", (q) => 600 + 10 * q + 0.125 * q * q],
  ["Supply after energy price rise", (q) => 900 + 10 * q + 0.125 * q * q],
];
const data = curveFormulas.flatMap(([name, price]) =>
  quantities.map((q) => ({ [CURVE]: name, [QUANTITY]: q, [PRICE]: price(q) })));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[QUANTITY] != null && d[PRICE] != null);
const names = [...new Set(rows.map((d) => d[CURVE]))];
const priceSpan = Math.max(...rows.map((d) => d[PRICE]));
const curves = names.map((name) => {
  const pts = rows
    .filter((d) => d[CURVE] === name)
    .map((d) => [d[QUANTITY], d[PRICE]])
    .sort((a, b) => a[0] - b[0]);
  return { name, pts, falling: pts.length > 1 && pts[pts.length - 1][1] < pts[0][1] };
});
// the first falling curve is demand, the first rising one supply; any further curve is a shift of its own kind
const demand = curves.find((c) => c.falling);
const supply = curves.find((c) => !c.falling);
const priceAt = (pts, q) => {
  const j = pts.findIndex(([x]) => x >= q);
  if (j <= 0) return j === 0 ? pts[0][1] : NaN;
  const [[x0, y0], [x1, y1]] = [pts[j - 1], pts[j]];
  return y0 + ((y1 - y0) * (q - x0)) / (x1 - x0);
};
// first crossing of two curves on the quantities of the first, interpolated between rows
const crossing = (a, b) => {
  let prev = null;
  for (const [q, p] of a.pts) {
    const gap = p - priceAt(b.pts, q);
    if (!Number.isFinite(gap)) continue;
    if (prev && Math.sign(gap) !== Math.sign(prev.gap)) {
      const f = prev.gap / (prev.gap - gap);
      const qx = prev.q + f * (q - prev.q);
      return [qx, priceAt(a.pts, qx)];
    }
    if (gap === 0) return [q, p];
    prev = { q, gap };
  }
  return null;
};
const eq = demand && supply ? crossing(demand, supply) : null;
const qUnit = unitOf(QUANTITY);
const pUnit = unitOf(PRICE);

const labelStyle = { color: t.ink, fontSize: "15px", fontWeight: "normal", textOutline: "none" };
const endLabel = (pts, text, color) =>
  pts.map(([x, y], i) =>
    i === pts.length - 1
      ? { x, y, dataLabels: { enabled: true, format: text, align: "left", verticalAlign: "middle", x: 10,
                              style: { ...labelStyle, color, fontWeight: "600", fontSize: "16px" } } }
      : [x, y]);
const series = curves.map((c) => {
  const original = c === demand || c === supply;
  const color = c.falling ? t.palette[0] : t.palette[1];
  return { type: "line", name: c.name, color, lineWidth: original ? 3.5 : 3, dashStyle: original ? "Solid" : "Dash",
           opacity: original ? 1 : 0.8, data: endLabel(c.pts, c.name, color), zIndex: 3 };
});

if (eq) {
  const [qe, pe] = eq;
  // surplus areas: each curve's points up to the equilibrium quantity, filled to the equilibrium price
  const upTo = (pts) => [...pts.filter(([q]) => q < qe), [qe, pe]];
  const area = (pts) => pts.slice(1).reduce((s, [q, p], i) => s + ((q - pts[i][0]) * (Math.abs(p - pe) + Math.abs(pts[i][1] - pe))) / 2, 0);
  // the label sits at the area's centroid quantity, a share `w` of the way from the price guide to the curve
  const labelAt = (pts, w) => {
    const cx = pts.slice(1).reduce((s, [q, p], i) => s + ((q + pts[i][0]) / 2) * ((q - pts[i][0]) * (Math.abs(p - pe) + Math.abs(pts[i][1] - pe))) / 2, 0) / area(pts);
    return [cx, pe + w * (priceAt(pts, cx) - pe)];
  };
  // the producer label sits nearer the supply curve, so a shifted supply above it runs clear of the text
  [[demand, "Consumer surplus", t.palette[0], 0.5], [supply, "Producer surplus", t.palette[1], 0.6]].forEach(([c, label, color, w]) => {
    const pts = upTo(c.pts);
    const [cx, cy] = labelAt(pts, w);
    series.push(
      { type: "area", name: label, data: pts, threshold: pe, color, fillOpacity: 0.28, lineWidth: 0,
        marker: { enabled: false }, enableMouseTracking: false, zIndex: 1 },
      { type: "scatter", name: label, data: [{ x: cx, y: cy }], marker: { enabled: false }, enableMouseTracking: false,
        dataLabels: { enabled: true, align: "center", verticalAlign: "middle", useHTML: false,
                      format: `<b>${label}</b><br/>${fmt(area(pts), 3)} ${MONEY_UNIT}`, style: labelStyle },
        zIndex: 4 },
    );
  });
  series.push(
    { type: "line", name: "Equilibrium guides", color: t.ink, lineWidth: 1.8, dashStyle: "Dash", marker: { enabled: false },
      enableMouseTracking: false, zIndex: 2,
      data: [
        { x: 0, y: pe, dataLabels: { enabled: true, align: "left", verticalAlign: "bottom", x: 8, y: -4,
                                    format: `Price ${fmt(pe, 3)} ${pUnit}`, style: { ...labelStyle, fontWeight: "600" } } },
        [qe, pe],
        { x: qe, y: 0, dataLabels: { enabled: true, align: "left", verticalAlign: "bottom", x: 10, y: -6,
                                    format: `Quantity ${fmt(qe, 3)} ${qUnit}`, style: { ...labelStyle, fontWeight: "600" } } },
      ] },
    { type: "scatter", name: "Equilibrium", color: t.ink, zIndex: 5,
      marker: { enabled: true, symbol: "circle", radius: 8, fillColor: t.ink, lineColor: t.pageBg, lineWidth: 2 },
      data: [{ x: qe, y: pe, dataLabels: { enabled: true, format: "Equilibrium", align: "left", x: 14, y: 22,
                                           style: { ...labelStyle, fontWeight: "600" } } }] },
  );
  // a shifted curve gets its own marker on its crossing with the other original curve, without shading
  curves.filter((c) => c !== demand && c !== supply).forEach((c) => {
    const other = c.falling ? supply : demand;
    const shifted = other ? crossing(c, other) : null;
    if (!shifted) return;
    // the label stands above the crossing, clear of both curves, joined to the marker by a short leader
    const lift = 0.07 * priceSpan;
    series.push(
      { type: "line", name: `${c.name} leader`, color: t.inkSoft, lineWidth: 1.2, marker: { enabled: false },
        enableMouseTracking: false, zIndex: 4, data: [shifted, [shifted[0], shifted[1] + lift]] },
      { type: "scatter", name: `${c.name} equilibrium`, zIndex: 5,
      marker: { enabled: true, symbol: "circle", radius: 7, fillColor: t.pageBg, lineColor: t.ink, lineWidth: 2.5 },
      data: [{ x: shifted[0], y: shifted[1],
               dataLabels: { enabled: true, align: "center", verticalAlign: "bottom", y: -58,
                             format: `${fmt(shifted[0], 3)} ${qUnit}<br/>${fmt(shifted[1], 3)} ${pUnit}`, style: labelStyle } }] });
  });
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, marginRight: 290, spacingTop: 20,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "line-supply-demand · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: "Recycled aluminium scrap: remelt plants buy, scrap processors sell",
              style: { color: t.inkSoft, fontSize: "15px" } },
  xAxis: { min: 0, title: { text: QUANTITY, style: { color: t.inkSoft, fontSize: "16px" } },
           lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineWidth: 0,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
  yAxis: { min: 0, title: { text: PRICE, style: { color: t.inkSoft, fontSize: "16px" } },
           lineWidth: 1, lineColor: t.inkSoft, gridLineColor: t.grid,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
  legend: { enabled: false },
  tooltip: { valueDecimals: 0 },
  plotOptions: { series: { animation: false, cropThreshold: Infinity,
                           marker: { enabled: false }, states: { inactive: { enabled: false } },
                           dataLabels: { crop: false, overflow: "allow" } } },
  series,
});
