// anyplot.ai
// radar-basic: Basic Radar Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

// Only the core `highcharts` bundle is loaded (no highcharts-more), so there is
// no polar series. The radar is projected to Cartesian coordinates (one unit =
// one pixel) and drawn by core line series: grid rings, spokes with their axis
// labels, and one closed polygon per review. Highcharts draws every mark,
// label, legend entry and tooltip.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COMPETENCY = "Competency"; // role: category
const REVIEWS = ["Q3 Review", "Q4 Review"]; // role: value

// Data: employee performance review, two review cycles (one column per review)
const data = [
  { [COMPETENCY]: "Communication", "Q3 Review": 78, "Q4 Review": 88 },
  { [COMPETENCY]: "Technical Skills", "Q3 Review": 85, "Q4 Review": 82 },
  { [COMPETENCY]: "Teamwork", "Q3 Review": 90, "Q4 Review": 92 },
  { [COMPETENCY]: "Leadership", "Q3 Review": 65, "Q4 Review": 75 },
  { [COMPETENCY]: "Problem Solving", "Q3 Review": 72, "Q4 Review": 85 },
  { [COMPETENCY]: "Adaptability", "Q3 Review": 80, "Q4 Review": 78 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => d[COMPETENCY]);
const reviews = REVIEWS.map((name, k) => ({
  name,
  color: t.palette[k % t.palette.length],
  values: data.map((d) => d[name]),
}));
// About five rings at a round step (1, 2 or 5 times a power of ten): 20 for scores up to 100
const dataMax = Math.max(...reviews.flatMap((s) => s.values).filter((v) => v != null));
const rawStep = dataMax / 5;
const magnitude = 10 ** Math.floor(Math.log10(rawStep));
const ringStep = magnitude * ([1, 2, 5, 10].find((m) => m * magnitude >= rawStep) ?? 10);
const maxValue = Math.ceil(dataMax / ringStep) * ringStep;
const ringLevels = Array.from({ length: Math.round(maxValue / ringStep) }, (_, k) => (k + 1) * ringStep);
const n = categories.length;

const TITLE = "radar-basic · javascript · highcharts · anyplot.ai";
const titleFs = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length))) + "px";

// Plot area in pixels: the chart margins are fixed so the axes can map 1 unit to 1 px
const MARGIN = [110, 80, 130, 80];
const plotW = window.ANYPLOT_SIZE.width - MARGIN[1] - MARGIN[3];
const plotH = window.ANYPLOT_SIZE.height - MARGIN[0] - MARGIN[2];
const cx = plotW / 2;
const cy = plotH / 2;
const outerR = Math.min(plotW, plotH) / 2 - 70;

// Spoke i points straight up for i = 0 and proceeds clockwise
const angleOf = (i) => Math.PI / 2 - i * ((2 * Math.PI) / n);
const at = (i, radiusFrac) => ({
  x: cx + outerR * radiusFrac * Math.cos(angleOf(i)),
  y: cy + outerR * radiusFrac * Math.sin(angleOf(i)),
});
const closedRing = (frac) => [...Array(n + 1).keys()].map((i) => at(i % n, frac(i % n)));

// Outer-end label of each spoke, pushed away from the centre
const spokeLabel = (i) => {
  const cos = Math.cos(angleOf(i));
  const sin = Math.sin(angleOf(i));
  return {
    align: cos > 0.3 ? "left" : cos < -0.3 ? "right" : "center",
    verticalAlign: sin > 0.8 ? "bottom" : sin < -0.8 ? "top" : "middle",
    x: cos > 0.3 ? 14 : cos < -0.3 ? -14 : 0,
    y: sin > 0.8 ? -10 : sin < -0.8 ? 10 : 0,
  };
};

const hidden = { enableMouseTracking: false, showInLegend: false, marker: { enabled: false }, clip: false };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    margin: MARGIN,
    style: { fontFamily: "inherit" },
    events: {
      // Translucent polygon fill: the closed line path of each review gets its colour as fill
      render() {
        this.series.forEach((s) => {
          if (s.options.custom && s.options.custom.review) s.graph.attr({ fill: s.color, "fill-opacity": 0.22 });
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: TITLE, style: { color: t.ink, fontSize: titleFs, fontWeight: "600" } },
  xAxis: { visible: false, min: 0, max: plotW, startOnTick: false, endOnTick: false, gridLineWidth: 0 },
  yAxis: { visible: false, min: 0, max: plotH, startOnTick: false, endOnTick: false, gridLineWidth: 0 },
  legend: {
    itemStyle: { color: t.ink, fontSize: "16px", fontWeight: "400" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 3,
    itemDistance: 32,
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink },
    formatter() {
      return `<b>${this.series.name}</b><br/>${this.point.name}: ${this.point.custom.value}`;
    },
  },
  plotOptions: { series: { animation: false, states: { inactive: { enabled: false } } } },
  series: [
    // Grid rings, each labelled with its value at the top spoke
    ...ringLevels.map((level) => ({
      ...hidden,
      type: "line",
      color: t.grid,
      lineWidth: 1,
      zIndex: 1,
      data: closedRing(() => level / maxValue).map((p, i) =>
        i === 0
          ? {
              ...p,
              dataLabels: {
                enabled: true,
                format: String(level),
                align: "left",
                verticalAlign: "middle",
                x: 8,
                y: 0,
                crop: false,
                allowOverlap: true,
                style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
              },
            }
          : p
      ),
    })),
    // Spokes with the category label at each outer end
    {
      ...hidden,
      type: "line",
      color: t.inkSoft,
      lineWidth: 1,
      zIndex: 2,
      data: categories.flatMap((label, i) => [
        { ...at(i, 0) },
        {
          ...at(i, 1),
          dataLabels: {
            enabled: true,
            format: label,
            ...spokeLabel(i),
            crop: false,
            allowOverlap: true,
            style: { color: t.ink, fontSize: "16px", fontWeight: "600", textOutline: "none" },
          },
        },
        null,
      ]),
    },
    // One closed polygon per review, vertices on the spokes at their values
    ...reviews.map((s) => ({
      type: "line",
      name: s.name,
      color: s.color,
      lineWidth: 2.5,
      zIndex: 3,
      clip: false,
      legendSymbol: "rectangle",
      custom: { review: true },
      marker: { enabled: true, radius: 6, fillColor: s.color, lineColor: t.pageBg, lineWidth: 1.5 },
      stickyTracking: false,
      data: closedRing((i) => s.values[i] / maxValue).map((p, i) => ({
        ...p,
        name: categories[i % n],
        custom: { value: s.values[i % n] },
      })),
    })),
  ],
});
