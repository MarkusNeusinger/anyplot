// anyplot.ai
// map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "State";  // role: region
const NAME = "State name";  // role: extra
const ROW = "Grid row";  // role: row
const COL = "Grid column";  // role: col
const VALUE = "Per-capita income ($k/yr)";  // role: value

// Data: replace this block with your own records, one object per row.
// Grid positions approximate real geography (row 0 = north, col 0 = west);
// AK and HI sit in their conventional detached slots. Values are synthetic.
const data = [
  { [REGION]: "WA", [NAME]: "Washington", [ROW]: 0, [COL]: 0, [VALUE]: 69.8 },
  { [REGION]: "AK", [NAME]: "Alaska", [ROW]: 0, [COL]: 1, [VALUE]: 48.0 },
  { [REGION]: "MT", [NAME]: "Montana", [ROW]: 0, [COL]: 2, [VALUE]: 56.4 },
  { [REGION]: "ND", [NAME]: "North Dakota", [ROW]: 0, [COL]: 3, [VALUE]: 55.3 },
  { [REGION]: "NH", [NAME]: "New Hampshire", [ROW]: 0, [COL]: 7, [VALUE]: 68.4 },
  { [REGION]: "OR", [NAME]: "Oregon", [ROW]: 1, [COL]: 0, [VALUE]: 74.1 },
  { [REGION]: "ID", [NAME]: "Idaho", [ROW]: 1, [COL]: 1, [VALUE]: 54.3 },
  { [REGION]: "SD", [NAME]: "South Dakota", [ROW]: 1, [COL]: 3, [VALUE]: 45.7 },
  { [REGION]: "MN", [NAME]: "Minnesota", [ROW]: 1, [COL]: 4, [VALUE]: 54.2 },
  { [REGION]: "WI", [NAME]: "Wisconsin", [ROW]: 1, [COL]: 5, [VALUE]: 62.8 },
  { [REGION]: "MI", [NAME]: "Michigan", [ROW]: 1, [COL]: 6, [VALUE]: 58.5 },
  { [REGION]: "VT", [NAME]: "Vermont", [ROW]: 1, [COL]: 7, [VALUE]: 60.7 },
  { [REGION]: "ME", [NAME]: "Maine", [ROW]: 1, [COL]: 8, [VALUE]: 49.0 },
  { [REGION]: "MA", [NAME]: "Massachusetts", [ROW]: 1, [COL]: 9, [VALUE]: 61.1 },
  { [REGION]: "UT", [NAME]: "Utah", [ROW]: 2, [COL]: 0, [VALUE]: 47.9 },
  { [REGION]: "WY", [NAME]: "Wyoming", [ROW]: 2, [COL]: 2, [VALUE]: 57.4 },
  { [REGION]: "NE", [NAME]: "Nebraska", [ROW]: 2, [COL]: 3, [VALUE]: 50.5 },
  { [REGION]: "IA", [NAME]: "Iowa", [ROW]: 2, [COL]: 4, [VALUE]: 65.2 },
  { [REGION]: "IN", [NAME]: "Indiana", [ROW]: 2, [COL]: 5, [VALUE]: 57.5 },
  { [REGION]: "NY", [NAME]: "New York", [ROW]: 2, [COL]: 6, [VALUE]: 71.5 },
  { [REGION]: "CT", [NAME]: "Connecticut", [ROW]: 2, [COL]: 7, [VALUE]: 59.4 },
  { [REGION]: "PA", [NAME]: "Pennsylvania", [ROW]: 2, [COL]: 8, [VALUE]: 52.2 },
  { [REGION]: "RI", [NAME]: "Rhode Island", [ROW]: 2, [COL]: 9, [VALUE]: 71.8 },
  { [REGION]: "NV", [NAME]: "Nevada", [ROW]: 3, [COL]: 1, [VALUE]: 65.2 },
  { [REGION]: "CO", [NAME]: "Colorado", [ROW]: 3, [COL]: 2, [VALUE]: 54.0 },
  { [REGION]: "KS", [NAME]: "Kansas", [ROW]: 3, [COL]: 3, [VALUE]: 63.7 },
  { [REGION]: "MO", [NAME]: "Missouri", [ROW]: 3, [COL]: 4, [VALUE]: 54.0 },
  { [REGION]: "IL", [NAME]: "Illinois", [ROW]: 3, [COL]: 5, [VALUE]: 45.7 },
  { [REGION]: "OH", [NAME]: "Ohio", [ROW]: 3, [COL]: 6, [VALUE]: 62.7 },
  { [REGION]: "WV", [NAME]: "West Virginia", [ROW]: 3, [COL]: 7, [VALUE]: 48.3 },
  { [REGION]: "DE", [NAME]: "Delaware", [ROW]: 3, [COL]: 8, [VALUE]: 64.9 },
  { [REGION]: "CA", [NAME]: "California", [ROW]: 4, [COL]: 0, [VALUE]: 75.4 },
  { [REGION]: "OK", [NAME]: "Oklahoma", [ROW]: 4, [COL]: 4, [VALUE]: 62.1 },
  { [REGION]: "TN", [NAME]: "Tennessee", [ROW]: 4, [COL]: 5, [VALUE]: 58.7 },
  { [REGION]: "MD", [NAME]: "Maryland", [ROW]: 4, [COL]: 6, [VALUE]: 67.6 },
  { [REGION]: "NJ", [NAME]: "New Jersey", [ROW]: 4, [COL]: 7, [VALUE]: 66.9 },
  { [REGION]: "DC", [NAME]: "District of Columbia", [ROW]: 4, [COL]: 8, [VALUE]: 72.5 },
  { [REGION]: "AZ", [NAME]: "Arizona", [ROW]: 5, [COL]: 1, [VALUE]: 50.4 },
  { [REGION]: "NM", [NAME]: "New Mexico", [ROW]: 5, [COL]: 2, [VALUE]: 47.0 },
  { [REGION]: "LA", [NAME]: "Louisiana", [ROW]: 5, [COL]: 3, [VALUE]: 50.8 },
  { [REGION]: "AR", [NAME]: "Arkansas", [ROW]: 5, [COL]: 4, [VALUE]: 66.2 },
  { [REGION]: "KY", [NAME]: "Kentucky", [ROW]: 5, [COL]: 5, [VALUE]: 49.9 },
  { [REGION]: "NC", [NAME]: "North Carolina", [ROW]: 5, [COL]: 6, [VALUE]: 59.1 },
  { [REGION]: "VA", [NAME]: "Virginia", [ROW]: 5, [COL]: 7, [VALUE]: 77.3 },
  { [REGION]: "TX", [NAME]: "Texas", [ROW]: 6, [COL]: 3, [VALUE]: 63.2 },
  { [REGION]: "AL", [NAME]: "Alabama", [ROW]: 6, [COL]: 4, [VALUE]: 51.5 },
  { [REGION]: "MS", [NAME]: "Mississippi", [ROW]: 6, [COL]: 5, [VALUE]: 47.1 },
  { [REGION]: "GA", [NAME]: "Georgia", [ROW]: 6, [COL]: 6, [VALUE]: 65.6 },
  { [REGION]: "SC", [NAME]: "South Carolina", [ROW]: 6, [COL]: 7, [VALUE]: 52.8 },
  { [REGION]: "HI", [NAME]: "Hawaii", [ROW]: 7, [COL]: 0, [VALUE]: 47.7 },
  { [REGION]: "FL", [NAME]: "Florida", [ROW]: 7, [COL]: 6, [VALUE]: 50.6 },
];

// Plot: reads only data and the constants above
const lastCol = Math.max(...data.map((d) => d[COL]));
const lastRow = Math.max(...data.map((d) => d[ROW]));
const known = data.map((d) => d[VALUE]).filter(Number.isFinite);
const [lo, hi] = [Math.min(...known), Math.max(...known)];

const title = "Per-Capita Income by State · map-tilegrid · javascript · highcharts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

// The core bundle has no colorAxis module: color each tile from the Imprint fields ramp.
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const colorFor = (v) => rampAt(t.seqFields, Number.isFinite(v) ? (v - lo) / (hi - lo || 1) : NaN);

// Label ink: the page's dark ink or white, whichever contrasts more with the tile
const luminance = (hex) => {
  const lin = (k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
};
const labelInk = (hex) => (luminance(hex) > 0.18 ? "#1A1A17" : "#FFFFFF");

// Discrete legend bins (5 buckets across the observed range, $5k-aligned edges)
const binStart = Math.floor(lo / 5) * 5;
const binEnd = Math.ceil(hi / 5) * 5;
const binWidth = (binEnd - binStart) / 5;
const legendBins = Array.from({ length: 5 }, (_, i) => {
  const from = binStart + i * binWidth;
  const to = from + binWidth;
  return { label: `$${Math.round(from)}–${Math.round(to)}k`, color: colorFor((from + to) / 2) };
});

// Extremes called out in the subtitle
const maxRow = data.reduce((a, b) => (b[VALUE] > a[VALUE] ? b : a));
const minRow = data.reduce((a, b) => (b[VALUE] < a[VALUE] ? b : a));
const subtitle = `Highest: ${maxRow[NAME]} ($${maxRow[VALUE].toFixed(1)}k) · Lowest: ${minRow[NAME]} ($${minRow[VALUE].toFixed(1)}k)`;

// Tile half-size from the mount width and the number of columns
const tileRadius = Math.floor((0.4 * (window.ANYPLOT_SIZE.width - 100)) / (lastCol + 1.4));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: title,
    margin: 28,
    style: { color: t.ink, fontSize: `${titleFontSize}px`, fontWeight: "600" },
  },
  subtitle: {
    text: subtitle,
    style: { color: t.inkSoft, fontSize: "14px", fontStyle: "italic" },
  },
  xAxis: {
    min: -0.7,
    max: lastCol + 0.7,
    gridLineWidth: 0,
    lineWidth: 0,
    tickWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    min: -0.7,
    max: lastRow + 0.7,
    reversed: true,
    gridLineWidth: 0,
    lineWidth: 0,
    tickWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  legend: {
    layout: "horizontal",
    align: "center",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolWidth: 18,
    symbolHeight: 18,
    symbolRadius: 4,
    itemMarginBottom: 4,
    title: {
      text: VALUE,
      style: { color: t.inkSoft, fontSize: "14px" },
    },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    useHTML: true,
    style: { color: t.ink, fontSize: "13px" },
    formatter() {
      const rank = data.filter((d) => d[VALUE] > this.point.value).length + 1;
      return (
        `<div style="min-width:170px">` +
        `<span style="display:inline-block;width:10px;height:10px;border-radius:2px;` +
        `background:${this.point.color};margin-right:6px"></span>` +
        `<b>${this.point.name}</b><br/>` +
        `$${this.point.value.toFixed(1)}k per capita<br/>` +
        `<span style="color:${t.inkSoft}">Rank ${rank} of ${data.length}</span>` +
        `</div>`
      );
    },
  },
  plotOptions: {
    series: {
      animation: false,
      showInLegend: false,
      marker: {
        symbol: "square",
        radius: tileRadius,
        lineWidth: 2,
        lineColor: t.pageBg,
      },
      dataLabels: {
        enabled: true,
        format: "{point.region}",
        verticalAlign: "middle",
        y: 0,
        inside: true,
        style: { fontSize: "15px", fontWeight: "600", textOutline: "none" },
      },
      states: { hover: { enabled: false } },
    },
  },
  series: [
    {
      name: "States",
      data: data.map((d) => ({
        x: d[COL],
        y: d[ROW],
        value: d[VALUE],
        name: d[NAME],
        region: d[REGION],
        color: colorFor(d[VALUE]),
        dataLabels: { style: { color: labelInk(colorFor(d[VALUE])) } },
      })),
    },
    ...legendBins.map((bin) => ({
      name: bin.label,
      color: bin.color,
      data: [],
      showInLegend: true,
      marker: { symbol: "square", radius: 9, lineWidth: 1, lineColor: t.grid },
      dataLabels: { enabled: false },
    })),
  ],
});
