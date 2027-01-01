// anyplot.ai
// chord-basic: Basic Chord Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

// Highcharts' dependency-wheel / sankey chord series lives in an add-on module
// that is not vendored — only the core bundle (with its SVGRenderer) is loaded.
// So we build a genuine chord diagram natively with `chart.renderer`: annular
// arcs for each plan and quadratic-bezier ribbons (width ∝ flow) for the
// plan-change links. No other charting library is used.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Origin"; // role: source
const TARGET = "Destination"; // role: target
const VALUE = "Customers (thousands/year)"; // role: value

// Data: annual plan changes between 6 phone plans, one record per directed
// flow. Replace this block with your own records.
const data = [
  { [SOURCE]: "Basic", [TARGET]: "Family", [VALUE]: 120 },
  { [SOURCE]: "Basic", [TARGET]: "Student", [VALUE]: 380 },
  { [SOURCE]: "Basic", [TARGET]: "Travel", [VALUE]: 90 },
  { [SOURCE]: "Basic", [TARGET]: "Business", [VALUE]: 20 },
  { [SOURCE]: "Basic", [TARGET]: "Unlimited", [VALUE]: 15 },
  { [SOURCE]: "Family", [TARGET]: "Basic", [VALUE]: 60 },
  { [SOURCE]: "Family", [TARGET]: "Student", [VALUE]: 450 },
  { [SOURCE]: "Family", [TARGET]: "Travel", [VALUE]: 520 },
  { [SOURCE]: "Family", [TARGET]: "Business", [VALUE]: 40 },
  { [SOURCE]: "Family", [TARGET]: "Unlimited", [VALUE]: 180 },
  { [SOURCE]: "Student", [TARGET]: "Basic", [VALUE]: 110 },
  { [SOURCE]: "Student", [TARGET]: "Family", [VALUE]: 90 },
  { [SOURCE]: "Student", [TARGET]: "Travel", [VALUE]: 320 },
  { [SOURCE]: "Student", [TARGET]: "Business", [VALUE]: 70 },
  { [SOURCE]: "Student", [TARGET]: "Unlimited", [VALUE]: 95 },
  { [SOURCE]: "Travel", [TARGET]: "Basic", [VALUE]: 40 },
  { [SOURCE]: "Travel", [TARGET]: "Family", [VALUE]: 70 },
  { [SOURCE]: "Travel", [TARGET]: "Student", [VALUE]: 150 },
  { [SOURCE]: "Travel", [TARGET]: "Business", [VALUE]: 110 },
  { [SOURCE]: "Travel", [TARGET]: "Unlimited", [VALUE]: 30 },
  { [SOURCE]: "Business", [TARGET]: "Basic", [VALUE]: 15 },
  { [SOURCE]: "Business", [TARGET]: "Family", [VALUE]: 25 },
  { [SOURCE]: "Business", [TARGET]: "Student", [VALUE]: 90 },
  { [SOURCE]: "Business", [TARGET]: "Travel", [VALUE]: 280 },
  { [SOURCE]: "Business", [TARGET]: "Unlimited", [VALUE]: 10 },
  { [SOURCE]: "Unlimited", [TARGET]: "Basic", [VALUE]: 10 },
  { [SOURCE]: "Unlimited", [TARGET]: "Family", [VALUE]: 60 },
  { [SOURCE]: "Unlimited", [TARGET]: "Student", [VALUE]: 70 },
  { [SOURCE]: "Unlimited", [TARGET]: "Travel", [VALUE]: 50 },
  { [SOURCE]: "Unlimited", [TARGET]: "Business", [VALUE]: 15 },
];

// Plot: reads only data and the constants above
const labels = [
  ...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]])),
];
const n = labels.length;
// matrix[i][j] = flow FROM labels[i] TO labels[j]; absent pairs are 0.
const matrix = labels.map((a) =>
  labels.map((b) =>
    data
      .filter((d) => d[SOURCE] === a && d[TARGET] === b && d[VALUE] != null)
      .reduce((sum, d) => sum + d[VALUE], 0),
  ),
);

// Each plan is an abstract category, so the Imprint palette is used in
// canonical order — Basic = brand green (palette[0]).
const groupColor = (i) => t.palette[i % t.palette.length];

// --- Angular layout (d3-chord convention) -----------------------------------
// Group i's arc length is proportional to its total outgoing flow (row sum).
// Within that arc, a sub-arc of width matrix[i][j] is reserved for the link to
// j; the ribbon for pair (i,j) joins sub[i][j] on arc i with sub[j][i] on arc j.
const GAP = 0.045; // radians of padding between adjacent group arcs
const rowSum = matrix.map((row) => row.reduce((a, b) => a + b, 0));
const totalFlow = rowSum.reduce((a, b) => a + b, 0);
const scale = (2 * Math.PI - n * GAP) / totalFlow;

const groups = []; // [startAngle, endAngle] per plan
const sub = []; // sub[i][j] = [startAngle, endAngle] of the i→j slice on arc i
let angle = -Math.PI / 2; // start at the top, sweep clockwise
for (let i = 0; i < n; i++) {
  sub[i] = [];
  const gStart = angle;
  for (let j = 0; j < n; j++) {
    const w = matrix[i][j] * scale;
    sub[i][j] = [angle, angle + w];
    angle += w;
  }
  groups.push([gStart, angle]);
  angle += GAP;
}

// --- Build the chart shell, then draw with the SVG renderer ------------------
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 96,
    marginBottom: 60,
    marginLeft: 60,
    marginRight: 60,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "chord-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Annual changes between phone plans — ribbon width at each end ∝ ${VALUE.toLowerCase()} leaving that plan, coloured by the one that sends more`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Geometry helpers in pixel space (independent of any axis).
const cx = chart.plotLeft + chart.plotWidth / 2;
const cy = chart.plotTop + chart.plotHeight / 2;
const radiusMax = Math.min(chart.plotWidth, chart.plotHeight) / 2;
const ro = radiusMax - 75; // outer edge of the arc band
const ri = ro - 30; // inner edge of the arc band == ribbon anchor radius

const pt = (a, r) => [cx + r * Math.cos(a), cy + r * Math.sin(a)];
const f = (v) => v.toFixed(2);
const large = (a0, a1) => (Math.abs(a1 - a0) > Math.PI ? 1 : 0);

// Annular sector (a group's arc band) as an SVG path string.
function arcBand(a0, a1, rIn, rOut) {
  const [x0o, y0o] = pt(a0, rOut);
  const [x1o, y1o] = pt(a1, rOut);
  const [x1i, y1i] = pt(a1, rIn);
  const [x0i, y0i] = pt(a0, rIn);
  const la = large(a0, a1);
  return (
    `M ${f(x0o)} ${f(y0o)} A ${f(rOut)} ${f(rOut)} 0 ${la} 1 ${f(x1o)} ${f(y1o)} ` +
    `L ${f(x1i)} ${f(y1i)} A ${f(rIn)} ${f(rIn)} 0 ${la} 0 ${f(x0i)} ${f(y0i)} Z`
  );
}

// Ribbon between two sub-arcs (each [a0,a1]) at radius r, curving through centre.
function ribbon([si0, si1], [sj0, sj1], r) {
  const [ax, ay] = pt(si0, r);
  const [bx, by] = pt(si1, r);
  const [cxp, cyp] = pt(sj0, r);
  const [dx, dy] = pt(sj1, r);
  return (
    `M ${f(ax)} ${f(ay)} A ${f(r)} ${f(r)} 0 ${large(si0, si1)} 1 ${f(bx)} ${f(by)} ` +
    `Q ${f(cx)} ${f(cy)} ${f(cxp)} ${f(cyp)} ` +
    `A ${f(r)} ${f(r)} 0 ${large(sj0, sj1)} 1 ${f(dx)} ${f(dy)} ` +
    `Q ${f(cx)} ${f(cy)} ${f(ax)} ${f(ay)} Z`
  );
}

const g = chart.renderer.g("chord").add();

// Ribbons first (one per unordered pair) so the solid arcs sit on top.
for (let i = 0; i < n; i++) {
  for (let j = i + 1; j < n; j++) {
    if (matrix[i][j] === 0 && matrix[j][i] === 0) continue;
    // Colour the ribbon by the dominant direction's origin.
    const src = matrix[i][j] >= matrix[j][i] ? i : j;
    const color = groupColor(src);
    const path = chart.renderer
      .path()
      .attr({
        fill: color,
        "fill-opacity": 0.6,
        stroke: t.pageBg,
        "stroke-width": 0.75,
      })
      .add(g);
    path.element.setAttribute("d", ribbon(sub[i][j], sub[j][i], ri));
    // Honest hover detail for the interactive HTML view (absent from the PNG).
    const title = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "title",
    );
    title.textContent =
      `${labels[i]} → ${labels[j]}: ${matrix[i][j]}k · ` +
      `${labels[j]} → ${labels[i]}: ${matrix[j][i]}k`;
    path.element.appendChild(title);
  }
}

// Group arcs + radial labels on top.
for (let i = 0; i < n; i++) {
  const [a0, a1] = groups[i];
  const arc = chart.renderer
    .path()
    .attr({ fill: groupColor(i), stroke: t.pageBg, "stroke-width": 1.5 })
    .add(g);
  arc.element.setAttribute("d", arcBand(a0, a1, ri, ro));

  const mid = (a0 + a1) / 2;
  const [lx, ly] = pt(mid, ro + 16);
  const cosM = Math.cos(mid);
  const align = Math.abs(cosM) < 0.25 ? "center" : cosM > 0 ? "left" : "right";
  chart.renderer
    .text(labels[i], lx, ly + 6)
    .attr({ align })
    .css({ color: t.ink, fontSize: "16px", fontWeight: "600" })
    .add(g);
}

// Static-frame timing signal for the harness.
window.__anyplotReady = true;
