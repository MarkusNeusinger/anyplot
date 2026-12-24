// anyplot.ai
// bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const BRAND = t.palette[0];

// Constants
const GAP_PCT = 6; // share of the plot height left empty between the two axis parts
const SLASH = 6; // half the rise of a break slash, in CSS px

// Columns: set these to your data's column names
const VIDEO = "Concert video";  // role: category
const VIEWS = "Video views (thousands)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [VIDEO]: "Brahms Symphony No. 4", [VIEWS]: 18 },
  { [VIDEO]: "Dvořák Cello Concerto", [VIEWS]: 34 },
  { [VIDEO]: "Bach Cantata BWV 140", [VIEWS]: 7 },
  { [VIDEO]: "Mahler Symphony No. 1", [VIEWS]: 46 },
  { [VIDEO]: "Ravel Boléro flash mob", [VIEWS]: 1310 },
  { [VIDEO]: "Holst The Planets", [VIEWS]: 29 },
  { [VIDEO]: "Sibelius Violin Concerto", [VIEWS]: 22 },
  { [VIDEO]: "Copland Appalachian Spring", [VIEWS]: 12 },
];

// Plot: reads only data and the constants above
const fmt = (v) => Highcharts.numberFormat(v, -1);
const round = (v) => +v.toPrecision(12);
const values = data.map((d) => d[VIEWS]).filter(Number.isFinite).sort((a, b) => a - b);

// The skipped range: the widest gap between neighbouring sorted values
let gapAt = 0;
for (let i = 1; i < values.length; i++) {
  if (values[i] - values[i - 1] > values[gapAt + 1] - values[gapAt]) gapAt = i - 1;
}
const below = values[gapAt] ?? 0;
const above = values[gapAt + 1] ?? below;
const largest = values[values.length - 1] ?? 1;

// One 1-2-5 tick step for both parts, sized to the lower part's values
const rawStep = (below || largest) / 5;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const step = round(mag * ([1, 2, 2.5, 5, 10].find((m) => m * mag >= rawStep) ?? 10));

const lowerLimit = round(Math.ceil((below + step) / step) * step);
const upperLimit = round(Math.floor((above - 2 * step) / step) * step);
const hasBreak = upperLimit > lowerLimit;
const upperTop = round(Math.ceil((largest + 1.5 * step) / step) * step);
const lowerTop = hasBreak ? lowerLimit : upperTop;

// Equal length per unit on both sides: pane heights follow their spans
const lowerSpan = lowerTop;
const upperSpan = hasBreak ? upperTop - upperLimit : 0;
const usable = hasBreak ? 100 - GAP_PCT : 100;
const lowerPct = (usable * lowerSpan) / (lowerSpan + upperSpan);
const upperPct = usable - lowerPct;

const axisStyle = {
  lineColor: t.inkSoft, lineWidth: 1.5, gridLineColor: t.grid, gridLineWidth: 1,
  tickInterval: step, startOnTick: false, endOnTick: false,
  labels: { formatter() { return fmt(this.value); }, style: { color: t.inkSoft, fontSize: "15px" } },
};

Highcharts.setOptions({ lang: { thousandsSep: "," } });

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "column", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" }, spacing: [24, 40, 24, 24] },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "Concert Video Views · bar-broken-axis · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: hasBreak ? `Axis skips ${fmt(lowerLimit)} to ${fmt(upperLimit)} thousand views` : "",
              style: { color: t.inkSoft, fontSize: "16px", fontStyle: "italic" } },
  xAxis: { categories: data.map((d) => d[VIDEO]),
           title: { text: VIDEO, margin: 16, style: { color: t.ink, fontSize: "17px" } },
           lineColor: t.inkSoft, lineWidth: 1.5, tickLength: 0,
           labels: { style: { color: t.inkSoft, fontSize: "15px", textOverflow: "none" } } },
  yAxis: [
    { ...axisStyle, min: 0, max: lowerTop, top: `${upperPct + (hasBreak ? GAP_PCT : 0)}%`, height: `${lowerPct}%`,
      title: { text: VIEWS, margin: 18, style: { color: t.ink, fontSize: "17px" } } },
    { ...axisStyle, min: hasBreak ? upperLimit : 0, max: upperTop, top: "0%", height: `${upperPct}%`,
      visible: hasBreak, title: { text: null }, offset: 0 },
  ],
  legend: { enabled: false },
  tooltip: { headerFormat: "{point.key}<br>", pointFormat: `${VIEWS}: <b>{point.real:,.0f}</b>` },
  plotOptions: {
    series: { animation: false },
    column: { grouping: false, borderWidth: 0, pointPadding: 0.12, groupPadding: 0.08, color: BRAND,
              dataLabels: { formatter() { return fmt(this.point.real); }, distance: 6,
                            style: { color: t.ink, fontSize: "16px", fontWeight: "600", textOutline: "none" } } },
  },
  series: [
    { name: VIEWS, yAxis: 0,
      data: data.map((d) => {
        const v = d[VIEWS];
        const cut = hasBreak && v != null && v > lowerLimit;
        return { y: v == null ? null : Math.min(v, lowerTop), real: v, cut, dataLabels: { enabled: !cut } };
      }) },
    { name: VIEWS, yAxis: 1, threshold: hasBreak ? upperLimit : 0,
      data: data.map((d) => (hasBreak && d[VIEWS] != null && d[VIEWS] > lowerLimit
        ? { y: d[VIEWS], real: d[VIEWS], dataLabels: { enabled: true } } : null)) },
  ],
});

// Break marks: two parallel slashes on the axis and on every cut bar, in the neutral ink
if (hasBreak) {
  const yLow = chart.yAxis[0].toPixels(lowerLimit);
  const yHigh = chart.yAxis[1].toPixels(upperLimit);
  const slash = (x0, x1, y) => chart.renderer
    .path(["M", x0, y + SLASH, "L", x1, y - SLASH])
    .attr({ stroke: t.ink, "stroke-width": 2.5, "stroke-linecap": "round", zIndex: 6 })
    .add();
  for (const y of [yLow, yHigh]) slash(chart.plotLeft - 9, chart.plotLeft + 9, y);
  for (const p of chart.series[0].points.filter((pt) => pt.cut)) {
    const x0 = chart.plotLeft + p.shapeArgs.x - 5;
    const x1 = x0 + p.shapeArgs.width + 10;
    for (const y of [yLow, yHigh]) slash(x0, x1, y);
  }
}
