// anyplot.ai
// donut-nested: Nested Donut Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-18

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const BUSINESS_UNIT = "Business unit"; // role: level_1
const PRODUCT_LINE = "Product line"; // role: level_2
const REVENUE = "Revenue ($M)"; // role: value

// Data: annual revenue by business unit (inner ring) and product line (outer ring)
const data = [
  { [BUSINESS_UNIT]: "Cloud Services", [PRODUCT_LINE]: "Compute", [REVENUE]: 42 },
  { [BUSINESS_UNIT]: "Cloud Services", [PRODUCT_LINE]: "Storage", [REVENUE]: 27 },
  { [BUSINESS_UNIT]: "Cloud Services", [PRODUCT_LINE]: "Networking", [REVENUE]: 15 },
  { [BUSINESS_UNIT]: "Hardware", [PRODUCT_LINE]: "Servers", [REVENUE]: 24 },
  { [BUSINESS_UNIT]: "Hardware", [PRODUCT_LINE]: "Laptops", [REVENUE]: 19 },
  { [BUSINESS_UNIT]: "Hardware", [PRODUCT_LINE]: "Peripherals", [REVENUE]: 8 },
  { [BUSINESS_UNIT]: "Software Licensing", [PRODUCT_LINE]: "Enterprise", [REVENUE]: 33 },
  { [BUSINESS_UNIT]: "Software Licensing", [PRODUCT_LINE]: "SMB", [REVENUE]: 12 },
  { [BUSINESS_UNIT]: "Consulting", [PRODUCT_LINE]: "Implementation", [REVENUE]: 14 },
  { [BUSINESS_UNIT]: "Consulting", [PRODUCT_LINE]: "Training", [REVENUE]: 9 },
  { [BUSINESS_UNIT]: "Consulting", [PRODUCT_LINE]: "Support", [REVENUE]: 7 },
];

// Plot: reads only data and the constants above
const units = [...new Set(data.map((d) => d[BUSINESS_UNIT]))];

// Inner ring: one slice per business unit, sized by the sum of its products.
const innerData = units.map((unit, u) => ({
  name: unit,
  y: data.filter((d) => d[BUSINESS_UNIT] === unit).reduce((sum, d) => sum + d[REVENUE], 0),
  color: t.palette[u % t.palette.length],
}));

// Outer ring: one slice per product, tinted around its parent's hue so the
// color family (same hue, varying lightness) reads as belonging to that unit.
// Both rings share the same order and total, so slice boundaries line up.
const outerData = units.flatMap((unit, u) => {
  const rows = data.filter((d) => d[BUSINESS_UNIT] === unit);
  return rows.map((d, i) => ({
    name: d[PRODUCT_LINE],
    y: d[REVENUE],
    color: Highcharts.color(innerData[u].color)
      .brighten((i - (rows.length - 1) / 2) * 0.18)
      .get(),
  }));
});

// Only the largest product-line slices earn a direct inline label; the rest
// fall back to the legend, per the spec's "labels on larger segments" guidance.
const outerLabelThreshold = 15; // percent of the outer ring's total

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "pie",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "donut-nested · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${REVENUE} by ${BUSINESS_UNIT.toLowerCase()} and ${PRODUCT_LINE.toLowerCase()}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    align: "center",
    verticalAlign: "bottom",
    layout: "horizontal",
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    pointFormat: "<b>{point.name}</b>: ${point.y}M ({point.percentage:.1f}%)",
  },
  plotOptions: {
    series: { animation: false },
    pie: {
      borderWidth: 2,
      borderColor: t.pageBg,
      borderRadius: 3,
    },
  },
  series: [
    {
      name: BUSINESS_UNIT,
      innerSize: "38%",
      size: "64%",
      showInLegend: false,
      data: innerData,
      dataLabels: {
        enabled: true,
        distance: -55,
        format: "{point.name}",
        style: {
          color: t.ink,
          fontSize: "14px",
          fontWeight: "600",
          textOutline: `3px ${t.pageBg}`,
        },
      },
    },
    {
      name: PRODUCT_LINE,
      innerSize: "68%",
      size: "96%",
      showInLegend: true,
      data: outerData,
      dataLabels: {
        enabled: true,
        distance: -55,
        formatter() {
          return this.percentage > outerLabelThreshold ? this.point.name : null;
        },
        style: {
          color: t.ink,
          fontSize: "11px",
          fontWeight: "600",
          textOutline: `2px ${t.pageBg}`,
        },
      },
    },
  ],
});
