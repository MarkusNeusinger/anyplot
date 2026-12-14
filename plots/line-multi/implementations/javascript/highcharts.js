// anyplot.ai
// line-multi: Multi-Line Comparison Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Constants
const DASH_STYLES = ["Solid", "ShortDash", "Dot", "LongDash"]; // one per line, cycled beyond four
const Y_TITLE = "Average Temperature (°C)";

// Columns: set these to your data's column names
const MONTH = "Month";  // role: x
const CITIES = ["New York", "Los Angeles", "Chicago", "Miami"];  // role: y

// Data: replace this block with your own records, one object per row
const temperatures = [
  [-1, 20, 14, -4], [0, 21, 15, -2], [5, 23, 15, 4], [11, 25, 16, 10], [17, 27, 18, 16], [22, 29, 20, 22],
  [25, 30, 23, 24], [24, 30, 24, 23], [20, 29, 23, 19], [14, 27, 20, 12], [8, 24, 17, 4], [2, 21, 14, -2],
];
const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const data = temperatures.map(([newYork, miami, losAngeles, chicago], i) => ({
  [MONTH]: monthNames[i], "New York": newYork, "Los Angeles": losAngeles, "Chicago": chicago, "Miami": miami,
}));

// Plot: reads only data and the constants above
const xLabels = data.map((d) => d[MONTH]);

// Focal point: the highest value in the table (first occurrence) and the month on each side of it.
let peak = { city: CITIES[0], index: 0, value: -Infinity };
CITIES.forEach((city) => data.forEach((d, i) => {
  if (d[city] != null && d[city] > peak.value) peak = { city, index: i, value: d[city] };
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "line-multi · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  xAxis: { categories: xLabels,
           lineColor: t.inkSoft, tickColor: t.inkSoft,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } },
           title:  { text: MONTH, style: { color: t.inkSoft, fontSize: "16px" } },
           plotBands: [{ from: peak.index - 1.5, to: peak.index + 1.5, color: t.grid,
                          label: { text: "Peak season", verticalAlign: "top", y: 14,
                                   style: { color: t.inkSoft, fontSize: "12px" } } }] },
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
    lineWidth: city === peak.city ? 4 : 3,
    data: data.map((d, j) => {
      const y = d[city] ?? null;
      if (city === peak.city && j === peak.index) {
        return { y, dataLabels: { enabled: true, format: `${city} peak: {y}°C`,
                                  style: { color: t.ink, fontSize: "13px", fontWeight: "600",
                                           textOutline: "none" }, y: -14 } };
      }
      return y;
    }),
  })),
});
