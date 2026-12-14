// anyplot.ai
// heatmap-basic: Basic Heatmap
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = 'Hour of day'; // role: x
const DAY = 'Day of week'; // role: y
const VIEWS = 'Page views'; // role: value

// Data: replace this block with your own records, one object per row
// (hourly page views of a B2B analytics dashboard across one week)
const data = (() => {
  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  // Deterministic LCG — the browser has no seeded RNG.
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  // Two-Gaussian daily curve: a morning peak and a late-afternoon peak,
  // shifted and damped on weekends.
  const gaussian = (x, center, width) => Math.exp(-((x - center) ** 2) / (2 * width * width));
  const rows = [];
  days.forEach((day, i) => {
    const isWeekend = i >= 5;
    for (let hour = 0; hour < 24; hour++) {
      const morning = gaussian(hour, isWeekend ? 11 : 10, 2.2);
      const afternoon = gaussian(hour, isWeekend ? 14 : 16, 3);
      const base = (0.04 + 0.75 * morning + (isWeekend ? 0.3 : 0.65) * afternoon) * (isWeekend ? 0.4 : 1.0);
      rows.push({ [HOUR]: hour, [DAY]: day, [VIEWS]: Math.round(base * 3200 * (0.85 + rand() * 0.3)) });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const days = [...new Set(data.map((d) => d[DAY]))];
const hours = [...new Set(data.map((d) => d[HOUR]))];
const N_ROWS = days.length;
const N_COLS = hours.length;
const hourLabels = hours.map((h) => `${h % 12 || 12}${h % 24 < 12 ? 'am' : 'pm'}`);

const values = data.map((d) => d[VIEWS]).filter((v) => v != null);
const minViews = Math.min(...values);
const maxViews = Math.max(...values);

// Title (fontsize scaled off the 67-char baseline)
const TITLE_TEXT = 'Dashboard Page Views · heatmap-basic · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// imprint_seq (fields): the theme's [position, hex] stops, interpolated per cell.
function hexToRgb(hex) {
  return [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)];
}
function viewsRgb(value) {
  const f = maxViews > minViews ? (value - minViews) / (maxViews - minViews) : 0;
  const hi = Math.max(t.seqFields.findIndex(([pos]) => pos >= f), 1);
  const [p0, c0] = t.seqFields[hi - 1];
  const [p1, c1] = t.seqFields[hi];
  const k = (f - p0) / (p1 - p0);
  const b = hexToRgb(c1);
  return hexToRgb(c0).map((v, i) => Math.round(v + (b[i] - v) * k));
}
// In-cell number ink: the light page color on dark cells, the dark one on light cells (both themes).
const INK_ON_DARK = '#FAF8F1';
const INK_ON_LIGHT = '#1A1A17';
function cellInk([r, g, b]) {
  return 0.2126 * r + 0.7152 * g + 0.0722 * b < 140 ? INK_ON_DARK : INK_ON_LIGHT;
}

// Fixed plot margins (CSS px) leave room for the color bar on the right.
const CHART_MARGIN = [100, 190, 90, 100]; // [top, right, bottom, left]
const BAR_STEP = 500;
const barTicks = [];
for (let v = Math.ceil(minViews / BAR_STEP) * BAR_STEP; v <= maxViews; v += BAR_STEP) barTicks.push(v);

// The core bundle has no color axis: draw the vertical color bar in the right margin.
function drawColorBar() {
  const r = this.renderer;
  const left = this.plotLeft + this.plotWidth + 40;
  const top = this.plotTop + 24;
  const height = this.plotHeight - 24;
  r.rect(left, top, 26, height)
    .attr({
      fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqFields },
      stroke: t.inkSoft,
      'stroke-width': 1,
      zIndex: 3,
    })
    .add();
  barTicks.forEach((v) => {
    const y = top + height * (1 - (v - minViews) / (maxViews - minViews));
    r.path(['M', left + 26, y, 'L', left + 32, y]).attr({ stroke: t.inkSoft, 'stroke-width': 1, zIndex: 3 }).add();
    r.text(v.toLocaleString('en-US'), left + 38, y + 4)
      .css({ color: t.inkSoft, fontSize: '13px' })
      .attr({ zIndex: 3 })
      .add();
  });
  r.text(VIEWS, left, top - 12).css({ color: t.inkSoft, fontSize: '14px', fontWeight: '500' }).attr({ zIndex: 3 }).add();
}

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: CHART_MARGIN,
    events: { load: drawColorBar },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' },
  },
  subtitle: {
    text: 'Simulated hourly page views of a B2B analytics dashboard across one week',
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: {
    min: -0.5,
    max: N_COLS - 0.5,
    tickPositions: hours.map((_, i) => i).filter((i) => i % 3 === 0),
    lineWidth: 0,
    tickLength: 0,
    labels: { formatter: function () { return hourLabels[this.value]; }, style: { color: t.inkSoft, fontSize: '14px' } },
    title: { text: HOUR, margin: 12, style: { color: t.inkSoft, fontSize: '16px' } },
  },
  // One stacked column series per day, each cell one unit tall; the first day on top.
  yAxis: {
    min: 0,
    max: N_ROWS,
    reversed: true,
    reversedStacks: false,
    startOnTick: false,
    endOnTick: false,
    tickPositions: days.map((_, i) => i + 0.5),
    gridLineWidth: 0,
    lineWidth: 0,
    labels: { formatter: function () { return days[Math.floor(this.value)]; }, style: { color: t.inkSoft, fontSize: '15px' } },
    title: { text: DAY, margin: 12, style: { color: t.inkSoft, fontSize: '16px' } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '13px' },
    formatter: function () {
      const p = this.point;
      return `<b>${this.series.name} ${hourLabels[p.x]}</b><br/>${p.views.toLocaleString('en-US')} ${VIEWS.toLowerCase()}`;
    },
  },
  plotOptions: {
    series: { animation: false, stacking: 'normal', states: { inactive: { opacity: 1 } } },
    column: {
      pointPadding: 0,
      groupPadding: 0,
      borderWidth: 1.5,
      borderColor: t.pageBg,
      dataLabels: {
        enabled: true,
        inside: true,
        style: { fontSize: '13px', fontWeight: '500', textOutline: 'none' },
        formatter: function () { return this.point.views.toLocaleString('en-US'); },
      },
    },
  },
  series: days.map((day) => ({
    type: 'column',
    name: day,
    data: hours.map((hour) => {
      const row = data.find((d) => d[DAY] === day && d[HOUR] === hour);
      if (row == null || row[VIEWS] == null) return null;
      const rgb = viewsRgb(row[VIEWS]);
      return {
        x: hours.indexOf(hour),
        y: 1,
        views: row[VIEWS],
        color: `rgb(${rgb.join(',')})`,
        dataLabels: { color: cellInk(rgb) },
      };
    }),
  })),
});
