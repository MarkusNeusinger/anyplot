// anyplot.ai
// map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-28

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Country code"; // role: label
const NAME = "Country"; // role: label
const VALUE = "Renewable electricity share (%)"; // role: value
const ROW = "Grid row"; // role: row
const COL = "Grid column"; // role: column

// Data: European countries on a hand-placed tile grid approximating their real
// geographic layout, colored by share of electricity from renewable sources.
const data = [
  { [REGION]: "IS", [NAME]: "Iceland", [VALUE]: 85, [COL]: 0, [ROW]: 0 },
  { [REGION]: "NO", [NAME]: "Norway", [VALUE]: 98, [COL]: 4, [ROW]: 0 },
  { [REGION]: "SE", [NAME]: "Sweden", [VALUE]: 65, [COL]: 5, [ROW]: 0 },
  { [REGION]: "FI", [NAME]: "Finland", [VALUE]: 47, [COL]: 6, [ROW]: 0 },
  { [REGION]: "GB", [NAME]: "United Kingdom", [VALUE]: 43, [COL]: 1, [ROW]: 1 },
  { [REGION]: "DK", [NAME]: "Denmark", [VALUE]: 62, [COL]: 4, [ROW]: 1 },
  { [REGION]: "IE", [NAME]: "Ireland", [VALUE]: 38, [COL]: 0, [ROW]: 2 },
  { [REGION]: "BE", [NAME]: "Belgium", [VALUE]: 24, [COL]: 1, [ROW]: 2 },
  { [REGION]: "NL", [NAME]: "Netherlands", [VALUE]: 33, [COL]: 2, [ROW]: 2 },
  { [REGION]: "DE", [NAME]: "Germany", [VALUE]: 46, [COL]: 3, [ROW]: 2 },
  { [REGION]: "CZ", [NAME]: "Czechia", [VALUE]: 19, [COL]: 4, [ROW]: 2 },
  { [REGION]: "PL", [NAME]: "Poland", [VALUE]: 17, [COL]: 5, [ROW]: 2 },
  { [REGION]: "FR", [NAME]: "France", [VALUE]: 27, [COL]: 2, [ROW]: 3 },
  { [REGION]: "CH", [NAME]: "Switzerland", [VALUE]: 78, [COL]: 3, [ROW]: 3 },
  { [REGION]: "AT", [NAME]: "Austria", [VALUE]: 80, [COL]: 4, [ROW]: 3 },
  { [REGION]: "HU", [NAME]: "Hungary", [VALUE]: 15, [COL]: 5, [ROW]: 3 },
  { [REGION]: "PT", [NAME]: "Portugal", [VALUE]: 61, [COL]: 0, [ROW]: 4 },
  { [REGION]: "ES", [NAME]: "Spain", [VALUE]: 50, [COL]: 1, [ROW]: 4 },
  { [REGION]: "IT", [NAME]: "Italy", [VALUE]: 40, [COL]: 3, [ROW]: 4 },
  { [REGION]: "GR", [NAME]: "Greece", [VALUE]: 45, [COL]: 4, [ROW]: 4 },
];

// Plot: reads only data and the constants above
const colCount = Math.max(...data.map((d) => d[COL])) + 1;
const rowCount = Math.max(...data.map((d) => d[ROW])) + 1;
const values = data.map((d) => d[VALUE]);
const maxValue = Math.max(...values);
const minValue = Math.min(...values);
const maxRegion = data.find((d) => d[VALUE] === maxValue);
const minRegion = data.find((d) => d[VALUE] === minValue);

// Imprint sequential ramp (fields stops), sampled at 256 even steps
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0"))
      .join("")
  );
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

// Relative luminance of a hex color, to pick a label color that contrasts with the tile
const luminance = (hex) => {
  const lin = (k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
};

// Square cells: one uniform cell size from the width, grid centered vertically
const size = window.ANYPLOT_SIZE;
const margin = 60;
const cell = (size.width - 2 * margin) / colCount;
const gridHeight = cell * rowCount;
const headerBottom = 80;
const legendGap = 50;
const legendHeight = 50;
const blockHeight = gridHeight + legendGap + legendHeight;
const gridTop = headerBottom + Math.max(0, (size.height - headerBottom - blockHeight) / 2);

const title = `Renewable Electricity Share, Europe · map-tilegrid · javascript · echarts · anyplot.ai`;
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / title.length)));
const subtitle = `Bold outline marks the highest (${maxRegion[NAME]}, ${maxValue}%) and lowest (${minRegion[NAME]}, ${minValue}%) performers`;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    subtext: subtitle,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  tooltip: {
    formatter: (params) => {
      const d = data[params.dataIndex];
      return `${d[NAME]} (${d[REGION]}): ${d[VALUE]}%`;
    },
  },
  grid: { left: margin, width: cell * colCount, top: gridTop, height: gridHeight },
  xAxis: {
    type: "category",
    data: Array.from({ length: colCount }, (_, i) => i),
    show: false,
  },
  yAxis: {
    type: "category",
    data: Array.from({ length: rowCount }, (_, i) => i),
    inverse: true,
    show: false,
  },
  visualMap: {
    type: "continuous",
    min: minValue,
    max: maxValue,
    orient: "horizontal",
    left: "center",
    top: gridTop + gridHeight + legendGap,
    itemWidth: 22,
    itemHeight: 320,
    text: [`High (${maxValue}%)`, `Low (${minValue}%)`],
    textGap: 16,
    textStyle: { color: t.inkSoft, fontSize: 18 },
    inRange: { color: ramp },
    formatter: (value) => `${Math.round(value)}%`,
  },
  series: [
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      encode: { x: 0, y: 1, value: 2 },
      data: data.map((d) => [d[COL], d[ROW], d[VALUE]]),
      renderItem: (params, api) => {
        const center = api.coord([api.value(0), api.value(1)]);
        const value = api.value(2);
        const side = cell * 0.92;
        const fill = api.visual("color");
        const isExtreme = value === maxValue || value === minValue;
        const darkTile =
          luminance(ramp[Math.round(((value - minValue) / (maxValue - minValue)) * 255)]) < 0.2;
        return {
          type: "rect",
          shape: { x: center[0] - side / 2, y: center[1] - side / 2, width: side, height: side, r: 10 },
          style: {
            fill,
            stroke: isExtreme ? t.ink : t.pageBg,
            lineWidth: isExtreme ? 5 : 2,
          },
          textContent: {
            type: "text",
            style: {
              text: data[params.dataIndex][REGION],
              fill: darkTile ? "#FFFFFF" : "#1A1A17",
              fontSize: 30,
              fontWeight: 600,
            },
          },
          textConfig: { position: "inside" },
          emphasis: { style: { stroke: t.ink, lineWidth: 5 } },
        };
      },
    },
  ],
});
