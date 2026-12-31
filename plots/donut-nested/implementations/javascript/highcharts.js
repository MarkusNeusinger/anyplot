// anyplot.ai
// donut-nested: Nested Donut Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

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

// Ring geometry in percent of the pie diameter. A pie label's distance is
// measured from its series' outer radius, so the middle of a ring band sits at
// -(1 - (outer + inner) / 2 / outer) of that radius.
const innerRing = { inner: 38, outer: 64 };
const outerRing = { inner: 68, outer: 96 };
const bandMiddle = (ring) => `${-(1 - (ring.outer + ring.inner) / 2 / ring.outer) * 100}%`;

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
      // Clicking a legend entry must not hide a slice: all 15 stay in place.
      point: { events: { legendItemClick: () => false } },
      borderWidth: 2,
      borderColor: t.pageBg,
      borderRadius: 3,
    },
  },
  series: [
    {
      name: BUSINESS_UNIT,
      innerSize: `${innerRing.inner}%`,
      size: `${innerRing.outer}%`,
      showInLegend: false,
      data: innerData,
      dataLabels: {
        enabled: true,
        distance: bandMiddle(innerRing),
        // Break multi-word names so they stay within their ring band.
        formatter() {
          return this.point.name.replace(" ", "<br>");
        },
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
      innerSize: `${outerRing.inner}%`,
      size: `${outerRing.outer}%`,
      showInLegend: true,
      data: outerData,
      dataLabels: {
        enabled: true,
        distance: bandMiddle(outerRing),
        format: "{point.name}",
        style: {
          color: t.ink,
          fontSize: "14px",
          fontWeight: "600",
          textOutline: `2px ${t.pageBg}`,
        },
      },
    },
  ],
});
