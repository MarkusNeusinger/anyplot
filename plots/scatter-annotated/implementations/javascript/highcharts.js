// anyplot.ai
// scatter-annotated: Annotated Scatter Plot with Text Labels
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REVENUE = "Annual Revenue (USD billions)"; // role: x
const MARKET_CAP = "Market Cap (USD billions)"; // role: y
const COMPANY = "Company"; // role: label

// Data: revenue vs. market cap for well-known tech companies (illustrative
// figures, not live market data), one object per row
const data = [
  { [COMPANY]: "Apple", [REVENUE]: 383, [MARKET_CAP]: 2950 },
  { [COMPANY]: "Microsoft", [REVENUE]: 212, [MARKET_CAP]: 3100 },
  { [COMPANY]: "Alphabet", [REVENUE]: 307, [MARKET_CAP]: 1850 },
  { [COMPANY]: "Amazon", [REVENUE]: 575, [MARKET_CAP]: 1900 },
  { [COMPANY]: "Nvidia", [REVENUE]: 61, [MARKET_CAP]: 2200 },
  { [COMPANY]: "Meta", [REVENUE]: 135, [MARKET_CAP]: 1250 },
  { [COMPANY]: "Tesla", [REVENUE]: 97, [MARKET_CAP]: 780 },
  { [COMPANY]: "Broadcom", [REVENUE]: 35, [MARKET_CAP]: 610 },
  { [COMPANY]: "Oracle", [REVENUE]: 50, [MARKET_CAP]: 330 },
  { [COMPANY]: "Adobe", [REVENUE]: 19, [MARKET_CAP]: 230 },
  { [COMPANY]: "Salesforce", [REVENUE]: 34, [MARKET_CAP]: 260 },
  { [COMPANY]: "IBM", [REVENUE]: 61, [MARKET_CAP]: 175 },
  { [COMPANY]: "Intel", [REVENUE]: 54, [MARKET_CAP]: 105 },
  { [COMPANY]: "Cisco", [REVENUE]: 57, [MARKET_CAP]: 200 },
  { [COMPANY]: "Uber", [REVENUE]: 37, [MARKET_CAP]: 145 },
];

// Plot: two focal points are called out — the richest market-cap-to-revenue
// multiple and the revenue leader
const multiple = (d) => d[MARKET_CAP] / d[REVENUE];
const topMultiple = data.reduce((a, b) => (multiple(b) > multiple(a) ? b : a));
const topRevenue = data.reduce((a, b) => (b[REVENUE] > a[REVENUE] ? b : a));

// Data-label offset from each point (CSS px), shared between the dataLabels
// config and the connector-line renderer so the two stay in sync.
const LABEL_DX = 14;
const LABEL_DY = 0;

const points = data.map((d) => {
  const focal = d === topMultiple || d === topRevenue;
  // The rightmost point has no room on its right: its label goes to the left.
  const dir = d === topRevenue ? -1 : 1;
  return {
    x: d[REVENUE],
    y: d[MARKET_CAP],
    name: d[COMPANY],
    custom: { dir },
    marker: focal ? { radius: 9, fillColor: t.palette[0], lineWidth: 1.5 } : undefined,
    dataLabels: {
      align: dir < 0 ? "right" : "left",
      x: dir * LABEL_DX,
      ...(focal ? { style: { fontWeight: "700" } } : {}),
    },
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      // Highcharts has no built-in scatter dataLabel connector (pie only), so
      // draw a subtle leader from each marker's edge to its offset label.
      render: function () {
        const chart = this;
        if (chart.connectorGroup) {
          chart.connectorGroup.destroy();
        }
        const group = chart.renderer.g("data-connectors").add();
        chart.series[0].points.forEach((point) => {
          if (!point.graphic || !point.dataLabel) return;
          const r = point.graphic.attr("r") || 7;
          const dir = point.options.custom.dir;
          const x1 = chart.plotLeft + point.plotX + dir * r;
          const y1 = chart.plotTop + point.plotY;
          const x2 = chart.plotLeft + point.plotX + dir * (LABEL_DX - 2);
          const y2 = chart.plotTop + point.plotY + LABEL_DY;
          chart.renderer
            .path(["M", x1, y1, "L", x2, y2])
            .attr({ "stroke-width": 1, stroke: t.inkSoft, opacity: 0.5, zIndex: 3 })
            .add(group);
        });
        chart.connectorGroup = group;
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "scatter-annotated · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "logarithmic",
    title: {
      text: REVENUE + ", log scale",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    type: "logarithmic",
    title: {
      text: MARKET_CAP + ", log scale",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: {
    pointFormat: "Revenue: {point.x}B · Market Cap: {point.y}B",
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: {
        radius: 7,
        fillColor: Highcharts.color(t.palette[0]).setOpacity(0.7).get(),
        lineWidth: 1,
        lineColor: t.pageBg,
      },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        align: "left",
        verticalAlign: "middle",
        x: LABEL_DX,
        y: LABEL_DY,
        allowOverlap: false,
        style: {
          color: t.ink,
          fontSize: "13px",
          fontWeight: "normal",
          textOutline: "none",
        },
      },
    },
  },
  series: [
    {
      name: "Companies",
      data: points,
      color: t.palette[0],
    },
  ],
});
