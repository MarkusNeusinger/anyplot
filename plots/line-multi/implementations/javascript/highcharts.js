// anyplot.ai
// line-multi: Multi-Line Comparison Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: x
const CITIES = ["New York", "Los Angeles", "Chicago", "Miami"];  // role: y
const TEMPERATURE_LABEL = "Average Temperature (°C)";

// Data: replace this block with your own records, one object per row
const data = [
  { [MONTH]: "Jan", "New York": -1, "Los Angeles": 14, "Chicago": -4, "Miami": 20 },
  { [MONTH]: "Feb", "New York": 0, "Los Angeles": 15, "Chicago": -2, "Miami": 21 },
  { [MONTH]: "Mar", "New York": 5, "Los Angeles": 15, "Chicago": 4, "Miami": 23 },
  { [MONTH]: "Apr", "New York": 11, "Los Angeles": 16, "Chicago": 10, "Miami": 25 },
  { [MONTH]: "May", "New York": 17, "Los Angeles": 18, "Chicago": 16, "Miami": 27 },
  { [MONTH]: "Jun", "New York": 22, "Los Angeles": 20, "Chicago": 22, "Miami": 29 },
  { [MONTH]: "Jul", "New York": 25, "Los Angeles": 23, "Chicago": 24, "Miami": 30 },
  { [MONTH]: "Aug", "New York": 24, "Los Angeles": 24, "Chicago": 23, "Miami": 30 },
  { [MONTH]: "Sep", "New York": 20, "Los Angeles": 23, "Chicago": 19, "Miami": 29 },
  { [MONTH]: "Oct", "New York": 14, "Los Angeles": 20, "Chicago": 12, "Miami": 27 },
  { [MONTH]: "Nov", "New York": 8, "Los Angeles": 17, "Chicago": 4, "Miami": 24 },
  { [MONTH]: "Dec", "New York": 2, "Los Angeles": 14, "Chicago": -2, "Miami": 21 },
];

// Plot: reads only data and the constants above
const months = data.map((d) => d[MONTH]);
const dashStyles = ["Solid", "ShortDash", "Dot", "LongDash"];
const symbols = ["circle", "diamond", "square", "triangle"];
const values = data.flatMap((d) => CITIES.map((c) => d[c])).filter((v) => v != null);
const peakValue = Math.max(...values);
const peakRow = data.find((d) => CITIES.some((c) => d[c] === peakValue));
const peakCity = CITIES.find((c) => peakRow[c] === peakValue);
const peakIndex = data.indexOf(peakRow);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "line-multi · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  xAxis: { categories: months,
           lineColor: t.inkSoft, tickColor: t.inkSoft,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } },
           title:  { text: MONTH, style: { color: t.inkSoft, fontSize: "16px" } },
           // Subtle band calling out the season around the peak month as a focal region.
           plotBands: [{ from: peakIndex - 1.5, to: peakIndex + 1.5, color: t.grid,
                          label: { text: "Summer", verticalAlign: "top", y: 14,
                                   style: { color: t.inkSoft, fontSize: "12px" } } }] },
  yAxis: { title: { text: TEMPERATURE_LABEL,
                     style: { color: t.inkSoft, fontSize: "16px" } },
           gridLineColor: t.grid,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
  legend: { itemStyle: { color: t.inkSoft, fontSize: "14px" },
            itemHoverStyle: { color: t.ink } },
  tooltip: { shared: true, valueSuffix: "°C",
             backgroundColor: t.elevatedBg, borderColor: t.inkSoft,
             style: { color: t.ink, fontSize: "13px" } },
  plotOptions: { series: { animation: false, lineWidth: 3,
                            marker: { enabled: true, radius: 5,
                                      states: { hover: { radiusPlus: 2 } } },
                            states: { hover: { lineWidthPlus: 1 } } } },
  series: CITIES.map((city, i) => ({
    name: city,
    dashStyle: dashStyles[i % dashStyles.length],
    marker: { symbol: symbols[i % symbols.length] },
    // The series holding the overall peak gets a heavier stroke and a callout label.
    lineWidth: city === peakCity ? 4 : 3,
    data: data.map((d, j) => {
      const y = d[city] ?? null;
      return city === peakCity && j === peakIndex
        ? { y, dataLabels: { enabled: true, format: `${city} peak: {y}°C`,
                              style: { color: t.ink, fontSize: "13px", fontWeight: "600",
                                       textOutline: "none" }, y: -14 } }
        : y;
    }),
  })),
});
