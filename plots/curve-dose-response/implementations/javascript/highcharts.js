// anyplot.ai
// curve-dose-response: Pharmacological Dose-Response Curve
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COMPOUND = "Compound"; // role: compound
const CONCENTRATION = "Concentration (M)"; // role: concentration
const RESPONSE = "Response (%)"; // role: response
const SEM = "SEM (%)"; // role: response_sem
const BOTTOM = "Bottom (%)"; // fit parameter (lower plateau of the compound's 4PL fit)
const TOP = "Top (%)"; // fit parameter (upper plateau)
const EC50 = "EC50 (M)"; // fit parameter (half-maximal concentration)
const HILL = "Hill slope"; // fit parameter (steepness)

// Data: replace this block with your own records, one object per row
const data = [
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 1e-9, [RESPONSE]: 2.93, [SEM]: 4.62, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 3e-9, [RESPONSE]: 6.76, [SEM]: 4.57, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 1e-8, [RESPONSE]: 3.1, [SEM]: 3.28, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 3e-8, [RESPONSE]: 18.47, [SEM]: 3.41, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 1e-7, [RESPONSE]: 51.62, [SEM]: 5.33, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 3e-7, [RESPONSE]: 82.31, [SEM]: 3.19, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 1e-6, [RESPONSE]: 97.57, [SEM]: 2.72, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 3e-6, [RESPONSE]: 86.11, [SEM]: 4.22, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 1e-5, [RESPONSE]: 95.97, [SEM]: 3.02, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2041", [CONCENTRATION]: 1e-4, [RESPONSE]: 97.51, [SEM]: 3.01, [BOTTOM]: 2, [TOP]: 98, [EC50]: 1e-7, [HILL]: 1.5 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 1e-9, [RESPONSE]: 5.34, [SEM]: 3.16, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 3e-9, [RESPONSE]: 9.2, [SEM]: 3.71, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 1e-8, [RESPONSE]: 6.95, [SEM]: 5.06, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 3e-8, [RESPONSE]: 9.49, [SEM]: 2.91, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 1e-7, [RESPONSE]: 26, [SEM]: 3.52, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 3e-7, [RESPONSE]: 43.32, [SEM]: 4.08, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 1e-6, [RESPONSE]: 53.6, [SEM]: 3.38, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 3e-6, [RESPONSE]: 69.33, [SEM]: 3.06, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 1e-5, [RESPONSE]: 84.08, [SEM]: 4.59, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
  { [COMPOUND]: "TX-2057", [CONCENTRATION]: 1e-4, [RESPONSE]: 79.91, [SEM]: 2.6, [BOTTOM]: 5, [TOP]: 85, [EC50]: 5e-7, [HILL]: 0.8 },
];

// Plot: reads only data and the constants above

// 4-parameter logistic (4PL) sigmoid
function fourPL(c, bottom, top, ec50, hill) {
  return bottom + (top - bottom) / (1 + Math.pow(ec50 / c, hill));
}

const compounds = [...new Set(data.map((d) => d[COMPOUND]))];
const rowsOf = (name) => data.filter((d) => d[COMPOUND] === name);
const fits = compounds.map((name) => {
  const first = rowsOf(name)[0];
  return { name, bottom: first[BOTTOM], top: first[TOP], ec50: first[EC50], hill: first[HILL] };
});

// Fitted curves: 201 log-spaced points across the measured concentration range
const concs = data.map((d) => d[CONCENTRATION]);
const logMin = Math.log10(Math.min(...concs));
const logMax = Math.log10(Math.max(...concs));
const curves = fits.map((f) =>
  Array.from({ length: 201 }, (_, i) => {
    const c = Math.pow(10, logMin + ((logMax - logMin) * i) / 200);
    return [c, fourPL(c, f.bottom, f.top, f.ec50, f.hill)];
  })
);

// 95% CI band for the first compound: ±1.96 × SEM, with the SEM interpolated
// along log concentration between the measured doses. Drawn as a transparent
// base area plus a stacked band of the CI width, clipped to the 0-100 % range.
const semPts = rowsOf(compounds[0])
  .map((d) => [Math.log10(d[CONCENTRATION]), d[SEM]])
  .sort((a, b) => a[0] - b[0]);
const semAt = (c) => {
  const lx = Math.log10(c);
  let k = 0;
  while (k < semPts.length - 2 && semPts[k + 1][0] < lx) k++;
  const [x0, s0] = semPts[k];
  const [x1, s1] = semPts[k + 1];
  return s0 + ((s1 - s0) * (lx - x0)) / (x1 - x0);
};
const ciHalf = curves[0].map(([x]) => 1.96 * semAt(x));
const ciLower = curves[0].map(([x, y], i) => [x, Math.max(0, y - ciHalf[i])]);
const ciWidth = curves[0].map(([x, y], i) => [x, Math.min(100, y + ciHalf[i]) - Math.max(0, y - ciHalf[i])]);

const yTop = Math.max(...fits.map((f) => f.top));
const half = (f) => (f.bottom + f.top) / 2;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 90,
    marginRight: 50,
    marginBottom: 150,
    marginLeft: 80,
    events: {
      // Error bars (SEM) with caps, drawn through the SVG renderer on every render
      render: function () {
        const c = this;
        if (c._errorBars) c._errorBars.forEach((el) => el.destroy());
        c._errorBars = [];
        c.series
          .filter((s) => s.options.custom && s.options.custom.errorBars)
          .forEach((s) => {
            s.points.forEach((pt) => {
              if (pt.plotX === undefined || pt.plotY === undefined) return;
              const px = pt.plotX + c.plotLeft;
              const topY = c.yAxis[0].toPixels(pt.y + pt.options.sem, false);
              const botY = c.yAxis[0].toPixels(pt.y - pt.options.sem, false);
              const cap = 5;
              const path = c.renderer
                .path(["M", px, topY, "L", px, botY, "M", px - cap, topY, "L", px + cap, topY, "M", px - cap, botY, "L", px + cap, botY])
                .attr({ stroke: s.color, "stroke-width": 2, zIndex: 10, "stroke-linecap": "round" })
                .add();
              c._errorBars.push(path);
            });
          });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,

  title: {
    text: "curve-dose-response · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Shaded band: 95% CI (±1.96 SEM) for " + compounds[0] + "  |Dashed lines: EC₅₀ and asymptote references",
    style: { color: t.inkSoft, fontSize: "14px" },
  },

  xAxis: {
    type: "logarithmic",
    title: { text: CONCENTRATION, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    tickInterval: 1,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      useHTML: true,
      formatter: function () {
        return "10<sup>" + Math.round(Math.log10(this.value)) + "</sup>";
      },
    },
    plotLines: fits.map((f, i) => ({
      value: f.ec50,
      color: t.palette[i],
      dashStyle: "ShortDash",
      width: 1.5,
      zIndex: 5,
      label: {
        text: "EC₅₀ " + String(f.name).split(" ").pop(),
        style: { color: t.palette[i], fontSize: "13px", fontWeight: "600" },
        align: i === 0 ? "right" : "left",
        x: i === 0 ? -6 : 6,
        y: 16,
        rotation: 0,
      },
    })),
  },

  yAxis: {
    title: { text: RESPONSE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value}%" },
    min: -yTop * 0.05,
    max: yTop * 1.12,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 10,
    reversedStacks: false,
    plotLines: fits.flatMap((f, i) => [
      // EC50 half-maximal response, meeting the vertical EC50 line on the curve
      { value: half(f), color: t.palette[i], dashStyle: "ShortDash", width: 1.5, zIndex: 5 },
      // Top and bottom asymptotes of this compound's fit
      { value: f.top, color: t.palette[i], dashStyle: "LongDash", width: 1, zIndex: 4 },
      { value: f.bottom, color: t.palette[i], dashStyle: "LongDash", width: 1, zIndex: 4 },
    ]),
  },

  legend: {
    enabled: true,
    align: "center",
    verticalAlign: "bottom",
    layout: "horizontal",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    borderWidth: 1,
    borderRadius: 4,
    padding: 12,
    symbolWidth: 24,
  },

  plotOptions: {
    series: { animation: false },
    spline: { lineWidth: 3, marker: { enabled: false } },
    area: { stacking: "normal", lineWidth: 0, marker: { enabled: false }, enableMouseTracking: false },
  },

  series: [
    ...fits.flatMap((f, i) => {
      const fitSeries = {
        type: "spline",
        id: "fit" + i,
        name: f.name + " (fit)",
        data: curves[i],
        color: t.palette[i],
        zIndex: 5,
      };
      const points = {
        type: "scatter",
        name: f.name + " (data)",
        data: rowsOf(f.name).map((d) => ({ x: d[CONCENTRATION], y: d[RESPONSE], sem: d[SEM] })),
        color: t.palette[i],
        marker: { radius: 6, symbol: i % 2 === 0 ? "circle" : "square", lineWidth: 1.5, lineColor: t.pageBg },
        custom: { errorBars: true },
        zIndex: 8,
        linkedTo: "fit" + i,
        enableMouseTracking: false,
      };
      const band =
        i === 0
          ? [
              // Transparent base up to the lower bound, then the band of CI width on top of it
              { type: "area", name: f.name + " lower bound", data: ciLower, color: "transparent", fillColor: "transparent", showInLegend: false, zIndex: 1 },
              { type: "area", name: f.name + " 95% CI", data: ciWidth, color: t.palette[0], fillColor: "rgba(0,158,115,0.18)", zIndex: 1 },
            ]
          : [];
      return [fitSeries, ...band, points];
    }),
  ],
});
