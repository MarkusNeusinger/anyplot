// anyplot.ai
// scatter-connected-temporal: Connected Scatter Plot with Temporal Path
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-09
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year";  // role: time
const UNEMPLOYMENT = "Unemployment Rate (%)";  // role: x
const INFLATION = "Inflation Rate (%)";  // role: y

// Data: US Phillips curve 1960-1995, one row per year in chronological order
const data = [
  [1960, 5.5, 1.7], [1961, 6.7, 1.0], [1962, 5.5, 1.0], [1963, 5.7, 1.3],
  [1964, 5.2, 1.3], [1965, 4.5, 1.6], [1966, 3.8, 2.9], [1967, 3.8, 3.1],
  [1968, 3.6, 4.2], [1969, 3.5, 5.5], [1970, 4.9, 5.7], [1971, 5.9, 4.4],
  [1972, 5.6, 3.2], [1973, 4.9, 6.2], [1974, 5.6, 11.0], [1975, 8.5, 9.1],
  [1976, 7.7, 5.8], [1977, 7.1, 6.5], [1978, 6.1, 7.6], [1979, 5.8, 11.3],
  [1980, 7.1, 13.5], [1981, 7.6, 10.4], [1982, 9.7, 6.2], [1983, 9.6, 3.2],
  [1984, 7.5, 4.3], [1985, 7.2, 3.6], [1986, 7.0, 1.9], [1987, 6.2, 3.6],
  [1988, 5.5, 4.1], [1989, 5.3, 4.8], [1990, 5.6, 5.4], [1991, 6.8, 4.2],
  [1992, 7.5, 3.0], [1993, 6.9, 3.0], [1994, 6.1, 2.6], [1995, 5.6, 2.8]
].map(([year, unemp, infl]) => ({ [YEAR]: year, [UNEMPLOYMENT]: unemp, [INFLATION]: infl }));

// Plot: reads only data and the constants above
const startYear = data[0][YEAR];
const endYear = data[data.length - 1][YEAR];
const peakYear = data.reduce((best, d) => (d[INFLATION] > best[INFLATION] ? d : best))[YEAR];
// Every fifth year plus the end points get a label; the peak has its own callout
const isLabelled = (year) => year !== peakYear && (year % 5 === 0 || year === startYear || year === endYear);
// Label offsets chosen so no label sits on a marker or a path segment
const labelPlacement = { 1970: { align: "right", x: -12, y: 24 }, 1995: { align: "right", x: -14, y: 6 } };

// Scatter series with lineWidth connects points in DATA ARRAY ORDER (temporal order),
// unlike line series which sorts by x, which is what a connected scatter needs.
const seriesData = data.map((d) => {
  const year = d[YEAR];
  const isStart = year === startYear;
  const isEnd = year === endYear;
  const isPeak = year === peakYear;
  const point = {
    x: d[UNEMPLOYMENT],
    y: d[INFLATION],
    name: String(year),
    marker: {
      radius: (isStart || isEnd) ? 9 : isPeak ? 13 : 7,
      symbol: isStart ? 'triangle' : (isEnd ? 'diamond' : 'circle'),
      fillColor: isPeak ? t.amber : t.palette[0],
      lineWidth: isPeak ? 2.5 : 1.5,
      lineColor: t.pageBg
    }
  };
  if (isPeak) {
    point.dataLabels = {
      enabled: true,
      formatter: function () { return '★ Stagflation Peak'; },
      y: -22,
      style: {
        color: t.ink,
        fontSize: '14px',
        fontWeight: '700',
        textOutline: '2px ' + t.pageBg
      }
    };
  } else if (labelPlacement[year]) {
    point.dataLabels = Object.assign({ enabled: true, formatter: function () { return this.point.name; } }, labelPlacement[year]);
  }
  return point;
});

Highcharts.chart('container', {
  chart: {
    type: 'scatter',
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    spacingTop: 20,
    spacingRight: 30,
    spacingBottom: 20,
    spacingLeft: 15
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: 'scatter-connected-temporal · javascript · highcharts · anyplot.ai',
    style: { color: t.ink, fontSize: '22px', fontWeight: '600' }
  },
  subtitle: {
    text: 'US Phillips Curve, 1960 → 1995 · path traces chronological order',
    style: { color: t.inkSoft, fontSize: '14px' }
  },
  xAxis: {
    title: {
      text: UNEMPLOYMENT,
      style: { color: t.inkSoft, fontSize: '16px' }
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0.5,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: '14px' },
      format: '{value}%'
    }
  },
  yAxis: {
    title: {
      text: INFLATION,
      style: { color: t.inkSoft, fontSize: '16px' }
    },
    gridLineWidth: 0.5,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: '14px' },
      format: '{value}%'
    }
  },
  legend: { enabled: false },
  tooltip: {
    formatter: function () {
      return '<b>' + this.point.name + '</b><br/>' +
             'Unemployment: ' + this.x.toFixed(1) + '%<br/>' +
             'Inflation: ' + this.y.toFixed(1) + '%';
    },
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: '14px' }
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      lineWidth: 2,
      color: t.palette[0],
      marker: {
        enabled: true,
        radius: 7,
        symbol: 'circle',
        fillColor: t.palette[0],
        lineWidth: 1.5,
        lineColor: t.pageBg
      },
      dataLabels: {
        enabled: true,
        formatter: function () {
          return isLabelled(parseInt(this.point.name, 10)) ? this.point.name : null;
        },
        y: -16,
        style: {
          color: t.inkSoft,
          fontSize: '15px',
          fontWeight: 'normal',
          textOutline: '2px ' + t.pageBg
        }
      }
    }
  },
  series: [{
    name: 'Phillips Curve (1960–1995)',
    data: seriesData
  }]
});
