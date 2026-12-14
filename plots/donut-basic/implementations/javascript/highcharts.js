// anyplot.ai
// donut-basic: Basic Donut Chart
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-25
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department";  // role: category
const BUDGET = "Budget (thousand USD)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [DEPARTMENT]: "R&D", [BUDGET]: 420 },
  { [DEPARTMENT]: "Sales", [BUDGET]: 310 },
  { [DEPARTMENT]: "Operations", [BUDGET]: 260 },
  { [DEPARTMENT]: "Marketing", [BUDGET]: 180 },
  { [DEPARTMENT]: "IT", [BUDGET]: 145 },
  { [DEPARTMENT]: "HR", [BUDGET]: 85 },
];

// Plot: reads only data and the constants above
const total = data.reduce((sum, d) => sum + d[BUDGET], 0);
const totalText = total >= 1000 ? `$${(total / 1000).toFixed(1)}M` : `$${total}K`;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "pie",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      render() {
        const s = this.series[0];
        if (!s || !s.center) return;
        const cx = this.plotLeft + s.center[0];
        const cy = this.plotTop + s.center[1];

        if (this._cv) this._cv.destroy();
        if (this._ct) this._ct.destroy();

        this._cv = this.renderer
          .text(totalText, cx, cy - 6)
          .attr({ align: "center", zIndex: 5 })
          .css({ color: t.ink, fontSize: "38px", fontWeight: "700" })
          .add();

        this._ct = this.renderer
          .text("Total Budget", cx, cy + 26)
          .attr({ align: "center", zIndex: 5 })
          .css({ color: t.inkSoft, fontSize: "15px" })
          .add();
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "donut-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "FY 2024 Annual Budget Allocation by Department",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  plotOptions: {
    series: { animation: false },
    pie: {
      innerSize: "55%",
      center: ["50%", "53%"],
      dataLabels: {
        enabled: true,
        format: "<b>{point.name}</b><br>{point.percentage:.1f}%",
        style: {
          color: t.ink,
          fontSize: "15px",
          fontWeight: "normal",
          textOutline: "none",
        },
        connectorColor: t.inkSoft,
        connectorWidth: 1.5,
        distance: 32,
      },
      borderWidth: 0,
    },
  },
  legend: { enabled: false },
  responsive: {
    rules: [{
      condition: { maxWidth: 500 },
      chartOptions: {
        plotOptions: {
          pie: {
            dataLabels: { enabled: false },
            center: ["50%", "50%"],
          },
        },
        legend: {
          enabled: true,
          itemStyle: { color: t.inkSoft, fontSize: "12px" },
          itemHoverStyle: { color: t.ink },
        },
      },
    }],
  },
  series: [
    {
      name: BUDGET,
      colorByPoint: true,
      data: data.map((d) => ({ name: d[DEPARTMENT], y: d[BUDGET] })),
    },
  ],
});
