// anyplot.ai
// line-multi: Multi-Line Comparison Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Constants
const SUMMER = ["Jun", "Jul", "Aug"];  // season shaded as a band behind the lines
const DASH_STYLES = ["Solid", "ShortDash", "Dot", "LongDash"];
const MARKER_SYMBOLS = ["circle", "diamond", "square", "triangle"];

// Columns: set these to your data's column names
const MONTH = "Month";  // role: x
const CITIES = ["New York", "Los Angeles", "Chicago", "Miami"];  // role: y
const Y_TITLE = "Average Temperature (°C)";  // role: extra

// Data: replace this block with your own records, one object per row
const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const temperatures = {
  "New York":    [-1, 0, 5, 11, 17, 22, 25, 24, 20, 14, 8, 2],
  "Los Angeles": [14, 15, 15, 16, 18, 20, 23, 24, 23, 20, 17, 14],
  "Chicago":     [-4, -2, 4, 10, 16, 22, 24, 23, 19, 12, 4, -2],
  "Miami":       [20, 21, 23, 25, 27, 29, 30, 30, 29, 27, 24, 21],
};
const data = months.map((month, i) => ({
  [MONTH]: month,
  ...Object.fromEntries(CITIES.map((city) => [city, temperatures[city][i]])),
}));

// Plot: reads only data and the constants above
const monthList = data.map((d) => d[MONTH]);
const values = (city) => data.map((d) => d[city] ?? null);

// Focal point: the highest series gets a callout on its first peak and a heavier stroke.
const peakValue = Math.max(...CITIES.flatMap(values).filter((v) => v != null));
const peakCity = CITIES.find((city) => values(city).includes(peakValue));
const peakIndex = values(peakCity).indexOf(peakValue);
const summerIdx = SUMMER.map((m) => monthList.indexOf(m)).filter((i) => i >= 0);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "line-multi · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  xAxis: { categories: monthList,
           lineColor: t.inkSoft, tickColor: t.inkSoft,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } },
           title:  { text: MONTH, style: { color: t.inkSoft, fontSize: "16px" } },
           plotBands: summerIdx.length ? [{ from: Math.min(...summerIdx) - 0.5,
                                            to: Math.max(...summerIdx) + 0.5, color: t.grid,
                                            label: { text: "Summer", verticalAlign: "top", y: 14,
                                                     style: { color: t.inkSoft, fontSize: "12px" } } }] : [] },
  yAxis: { title: { text: Y_TITLE,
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
    dashStyle: DASH_STYLES[i % DASH_STYLES.length],
    marker: { symbol: MARKER_SYMBOLS[i % MARKER_SYMBOLS.length] },
    lineWidth: city === peakCity ? 4 : 3,
    data: values(city).map((y, j) => (city === peakCity && j === peakIndex
      ? { y, dataLabels: { enabled: true, format: `${city} peak: {y}°C`,
                           style: { color: t.ink, fontSize: "13px", fontWeight: "600",
                                    textOutline: "none" }, y: -14 } }
      : y)),
  })),
});
